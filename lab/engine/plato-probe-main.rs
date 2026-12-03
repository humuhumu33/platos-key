//! Plato's Key on prism-hologram-ai's integer engine. No floating-point type is used in this file.
//!
//! plato-probe serve <model-dir>
//!   One JSON request per line on stdin, one JSON answer per line on stdout. Requests:
//!   {"op":"run","ids":[..],"pos":k,"probe":[layers..],"steps":n}                  keys at pos, greedy continuation
//!   {"op":"run","ids":[..],"pos":k,"patch_layer":l,"row":[u32..],"steps":n}        swap a binary32 row in
//!   {"op":"run","ids":[..],"pos":k,"patch_layer":l,"map":"name","key":[u32..],"steps":n}
//!                                                                                  map a donor key, then swap it in
//!   {"op":"load_map","name":"x","path":"..."}
//!   Answers: {"gen":[ids],"keys":{"l":[u32..]}} or {"error":"..."}.
//! plato-probe fit <keysA.bin> <keysB.bin> <rows> <dA> <dB> <out.map> [shuffle-seed]
//!   Keys files hold `rows` binary32 bit patterns per row (u32 little-endian). Fits the map from B's keys to A's.
//! Map file (little-endian i64 header then data): dIn, dOut, F, S, then muIn[dIn], muOut[dOut], s (Q16.16),
//!   then R as i64 Q2.30, dOut rows of dIn.
use std::{collections::BTreeMap, fs, io::{self, BufRead, Write}, thread};
use hologram_ai_cpu_decode as cd;
use hologram_ai_onnx_preflight::stream::{Data, Event, Stream};
use serde_json::{json, Value};

const F: u32 = 8; // fixed point of keys: units of 2^-8
const Q: u32 = 30; // fixed point of the rotation: Q2.30

// ---------- exact conversions between binary32 bits and fixed point ----------

/// round_half_even(x * 2^F) for the binary32 value with bits `b`, exactly.
fn to_fixed(b: u32) -> i64 {
    let (neg, e, m) = (b >> 31 == 1, ((b >> 23) & 0xff) as i64, (b & 0x7f_ffff) as i64);
    if e == 0xff { return 0; }
    let (m, e) = if e == 0 { (m, 1) } else { (m | 0x80_0000, e) };
    let shift = e - 150 + F as i64; // value = m * 2^(e-150)
    let v = if shift >= 0 { m << shift.min(40) } else { rshift_even(m as i128, (-shift) as u32) as i64 };
    if neg { -v } else { v }
}

/// round_half_even(x / 2^k) for integer x.
fn rshift_even(x: i128, k: u32) -> i128 {
    if k == 0 { return x; }
    if k > 120 { return 0; }
    let q = x >> k; // floor
    let r = x - (q << k);
    let half = 1i128 << (k - 1);
    if r > half || (r == half && q & 1 == 1) { q + 1 } else { q }
}

/// The binary32 bits nearest v * 2^-F, ties to even.
fn to_bits(v: i64) -> u32 {
    if v == 0 { return 0; }
    let sign = if v < 0 { 1u32 << 31 } else { 0 };
    let a = v.unsigned_abs() as u128;
    let n = 128 - a.leading_zeros() as i64; // bit length
    let mut exp = n - 1 - F as i64 + 127;
    let mut m = if n > 24 { rshift_even(a as i128, (n - 24) as u32) as u128 } else { a << (24 - n) };
    if m == 1 << 24 { m >>= 1; exp += 1; }
    if exp <= 0 || exp >= 255 { return sign; }
    sign | ((exp as u32) << 23) | (m as u32 & 0x7f_ffff)
}

/// The binary32 bits nearest a decimal literal such as "1e-06" or "9.999999747378752e-06", ties to even,
/// by exact integer arithmetic (configuration text only).
fn decimal_bits(t: &str) -> u32 {
    let t = t.trim().trim_matches('"');
    let (neg, t) = t.strip_prefix('-').map_or((false, t), |r| (true, r));
    let (mant, exp10) = match t.find(['e', 'E']) { Some(i) => (&t[..i], t[i + 1..].parse::<i64>().unwrap_or(0)), None => (t, 0) };
    let (ip, fp) = mant.split_once('.').unwrap_or((mant, ""));
    let digits: String = format!("{ip}{fp}");
    let Ok(d) = digits.trim_start_matches('0').parse::<u128>().or_else(|_| if digits.chars().all(|c| c == '0') { Ok(0) } else { Err(()) }) else { return 0 };
    if d == 0 { return 0; }
    let e = exp10 - fp.len() as i64; // value = d * 10^e
    let (mut num, mut den) = (d, 1u128);
    if e >= 0 { num *= 10u128.pow(e as u32); } else { den = 10u128.pow((-e) as u32); }
    // find k with 2^23 <= num * 2^k / den < 2^24
    let mut k: i64 = 0;
    let ge = |n: u128, d: u128, k: i64, c: u128| -> bool { if k >= 0 { (n << k) >= c * d } else { n >= (c * d) << (-k) } };
    while ge(num, den, k, 1 << 24) { k -= 1; }
    while !ge(num, den, k, 1 << 23) { k += 1; }
    let (n2, d2) = if k >= 0 { (num << k, den) } else { (num, den << (-k)) };
    let (mut m, r) = (n2 / d2, n2 % d2);
    if 2 * r > d2 || (2 * r == d2 && m & 1 == 1) { m += 1; }
    let mut exp = 150 - k; // value = m * 2^(-k) = 1.x * 2^(23-k)
    if m == 1 << 24 { m >>= 1; exp += 1; }
    if exp <= 0 || exp >= 255 { return 0; }
    (u32::from(neg) << 31) | ((exp as u32) << 23) | (m as u32 & 0x7f_ffff)
}

/// Integer square root, floor.
fn isqrt(n: u128) -> u128 {
    if n < 2 { return n; }
    let mut x = 1u128 << ((128 - n.leading_zeros()).div_ceil(2));
    loop { let y = (x + n / x) / 2; if y >= x { return x; } x = y; }
}

// ---------- the map ----------

struct Map { din: usize, dout: usize, mu_in: Vec<i64>, mu_out: Vec<i64>, s: i64, r: Vec<i64> }

impl Map {
    fn read(path: &str) -> Option<Map> {
        let b = fs::read(path).ok()?;
        let w: Vec<i64> = b.chunks_exact(8).map(|c| i64::from_le_bytes(c.try_into().unwrap_or([0; 8]))).collect();
        let (din, dout) = (usize::try_from(w[0]).ok()?, usize::try_from(w[1]).ok()?);
        let mut at = 4;
        let mu_in = w.get(at..at + din)?.to_vec(); at += din;
        let mu_out = w.get(at..at + dout)?.to_vec(); at += dout;
        let s = *w.get(at)?; at += 1;
        let r = w.get(at..at + din * dout)?.to_vec();
        Some(Map { din, dout, mu_in, mu_out, s, r })
    }
    fn write(&self, path: &str) -> io::Result<()> {
        let mut w = vec![self.din as i64, self.dout as i64, F as i64, 16];
        w.extend(&self.mu_in); w.extend(&self.mu_out); w.push(self.s); w.extend(&self.r);
        fs::write(path, w.iter().flat_map(|v| v.to_le_bytes()).collect::<Vec<u8>>())
    }
    /// muOut + s * R (z - muIn), every product exact in i128, one rounding: Q2.30 x Q16.16 -> shift 46.
    fn apply(&self, key: &[u32]) -> Vec<u32> {
        let d: Vec<i128> = key.iter().zip(&self.mu_in).map(|(&b, &m)| (to_fixed(b) - m) as i128).collect();
        (0..self.dout).map(|j| {
            let row = &self.r[j * self.din..(j + 1) * self.din];
            let acc: i128 = row.iter().zip(&d).map(|(&r, &x)| r as i128 * x).sum();
            let v = rshift_even(acc * self.s as i128, Q + 16) as i64 + self.mu_out[j];
            to_bits(v)
        }).collect()
    }
}

// ---------- exact integer matrix products, multithreaded ----------

/// c[i][j] = round_half_even(sum_k a[i][k] * b[k][j] / 2^shift), a: n x k, b: k x m, row-major, i128 accumulation.
fn matmul(a: &[i64], b: &[i64], n: usize, k: usize, m: usize, shift: u32) -> Vec<i64> {
    let mut bt = vec![0i64; k * m];
    for p in 0..k { for j in 0..m { bt[j * k + p] = b[p * m + j]; } }
    let threads = thread::available_parallelism().map_or(8, |t| t.get());
    let chunk = n.div_ceil(threads).max(1);
    let mut out = vec![0i64; n * m];
    thread::scope(|sc| {
        for (ci, slice) in out.chunks_mut(chunk * m).enumerate() {
            let (a, bt) = (&a, &bt);
            sc.spawn(move || {
                for (ri, row) in slice.chunks_mut(m).enumerate() {
                    let i = ci * chunk + ri;
                    let ar = &a[i * k..(i + 1) * k];
                    for (j, c) in row.iter_mut().enumerate() {
                        let br = &bt[j * k..(j + 1) * k];
                        let acc: i128 = ar.iter().zip(br).map(|(&x, &y)| x as i128 * y as i128).sum();
                        *c = rshift_even(acc, shift) as i64;
                    }
                }
            });
        }
    });
    out
}

fn transpose(a: &[i64], n: usize, m: usize) -> Vec<i64> {
    let mut t = vec![0i64; n * m];
    for i in 0..n { for j in 0..m { t[j * n + i] = a[i * m + j]; } }
    t
}

/// A fixed seeded integer stream (splitmix64), for the shuffled control.
fn splitmix(state: &mut u64) -> u64 {
    *state = state.wrapping_add(0x9e37_79b9_7f4a_7c15);
    let mut z = *state;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
    z ^ (z >> 31)
}

fn read_keys(path: &str, rows: usize, d: usize) -> Option<Vec<i64>> {
    let b = fs::read(path).ok()?;
    if b.len() != rows * d * 4 { return None; }
    Some(b.chunks_exact(4).map(|c| to_fixed(u32::from_le_bytes([c[0], c[1], c[2], c[3]]))).collect())
}

/// Fit muOut + s R (z - muIn) from input keys (B) to output keys (A): the polar factor of the cross-covariance by
/// 40 Newton-Schulz iterations in Q2.30, s by integer square roots.
fn fit(za: &[i64], zb: &[i64], rows: usize, da: usize, db: usize) -> Map {
    let mean = |z: &[i64], d: usize| -> Vec<i64> {
        (0..d).map(|c| { let s: i128 = (0..rows).map(|r| z[r * d + c] as i128).sum(); rshift_div(s, rows as i128) }).collect()
    };
    let (mu_a, mu_b) = (mean(za, da), mean(zb, db));
    let ca: Vec<i64> = za.iter().enumerate().map(|(i, &v)| v - mu_a[i % da]).collect();
    let cb: Vec<i64> = zb.iter().enumerate().map(|(i, &v)| v - mu_b[i % db]).collect();
    // C = A^T B : da x db, exact (no shift), then scaled to Q2.30 by its Frobenius norm.
    let c = matmul(&transpose(&ca, rows, da), &cb, da, rows, db, 0);
    let norm = isqrt(c.iter().map(|&v| (v as i128 * v as i128) as u128).sum::<u128>()).max(1) as i128;
    let mut x: Vec<i64> = c.iter().map(|&v| rshift_div((v as i128) << Q, norm)).collect();
    let three = 3i128 << Q;
    for _ in 0..40 {
        // X <- X (3I - X^T X) / 2, with X: da x db
        let xtx = matmul(&transpose(&x, da, db), &x, db, da, db, Q); // db x db, Q2.30
        let mut m = xtx.iter().map(|&v| -(v as i128)).collect::<Vec<i128>>();
        for i in 0..db { m[i * db + i] += three; }
        let m: Vec<i64> = m.iter().map(|&v| v as i64).collect();
        x = matmul(&x, &m, da, db, db, Q + 1);
    }
    let ss = |z: &[i64]| isqrt(z.iter().map(|&v| (v as i128 * v as i128) as u128).sum::<u128>()) as i128;
    let s = rshift_div(ss(&ca) << 16, ss(&cb).max(1));
    Map { din: db, dout: da, mu_in: mu_b, mu_out: mu_a, s, r: x }
}

/// The polar factor of `c` (dout x din) by 40 Newton-Schulz iterations in Q2.30, from c / ||c||_F.
fn polar(c: &[i64], da: usize, db: usize) -> Vec<i64> {
    let norm = isqrt(c.iter().map(|&v| (v as i128 * v as i128) as u128).sum::<u128>()).max(1) as i128;
    let mut x: Vec<i64> = c.iter().map(|&v| rshift_div((v as i128) << Q, norm)).collect();
    let three = 3i128 << Q;
    for _ in 0..40 {
        let xtx = matmul(&transpose(&x, da, db), &x, db, da, db, Q);
        let mut m = xtx.iter().map(|&v| -(v as i128)).collect::<Vec<i128>>();
        for i in 0..db { m[i * db + i] += three; }
        let m: Vec<i64> = m.iter().map(|&v| v as i64).collect();
        x = matmul(&x, &m, da, db, db, Q + 1);
    }
    x
}

/// round_half_even(n / d) for d > 0.
fn rshift_div(n: i128, d: i128) -> i64 {
    let q = n.div_euclid(d); let r = n.rem_euclid(d);
    (if 2 * r > d || (2 * r == d && q & 1 == 1) { q + 1 } else { q }) as i64
}

// ---------- the model ----------

fn load(dir: &str) -> Option<(Vec<u8>, Value)> {
    let graph = fs::read(format!("{dir}/onnx/model_q4f16.onnx")).ok()?;
    let c: Value = serde_json::from_str(&fs::read_to_string(format!("{dir}/config.json")).ok()?).ok()?;
    Some((graph, c))
}

fn serve(dir: &str) {
    let Some((graph, c)) = load(dir) else { println!("{}", json!({"error": "cannot read the model"})); return };
    let mut stream = Stream::new();
    let (mut nodes, mut inits) = (Vec::new(), BTreeMap::new());
    while (stream.position() as usize) < graph.len() {
        let at = stream.position() as usize;
        let Ok(events) = stream.feed(&graph[at..]) else { println!("{}", json!({"error": "graph"})); return };
        for event in events {
            match event {
                Event::Node(node) => nodes.push(node),
                Event::Tensor(t) => if let Data::Inline { offset, length } = t.data {
                    inits.insert(t.name, cd::Initializer { data_type: t.data_type, bytes: &graph[offset as usize..(offset + length) as usize] });
                },
                _ => {}
            }
        }
    }
    let n = |k: &str| c[k].as_u64().unwrap_or(0);
    // rms_norm_eps: the config's decimal text to binary32 bits by exact integer arithmetic. rope_theta is whole.
    let eps = decimal_bits(&c["rms_norm_eps"].to_string());
    let theta = c["rope_theta"].as_u64().or_else(|| c["rope_theta"].to_string().split('.').next()?.parse().ok()).unwrap_or(0);
    let scaling = if c["rope_scaling"]["rope_type"] == "llama3" {
        let s = &c["rope_scaling"];
        let w = |k: &str| s[k].as_u64().or_else(|| s[k].to_string().split('.').next()?.parse().ok()).unwrap_or(0) as u32;
        hologram_ai_exact::RopeScaling::Llama3 { factor: w("factor"), low: w("low_freq_factor"), high: w("high_freq_factor"), original: w("original_max_position_embeddings") }
    } else { hologram_ai_exact::RopeScaling::None };
    let config = cd::Config { heads: n("num_attention_heads") as usize, kv_heads: n("num_key_value_heads") as usize, rope_theta: theta, rms_norm_eps: eps, scaling };
    let model = match cd::read(&nodes, &inits, config) { Ok(m) => m, Err(e) => { println!("{}", json!({"error": format!("{e:?}")})); return } };
    let screen = cd::head_screen(&model);
    let mut maps: BTreeMap<String, Map> = BTreeMap::new();
    let mut keep: Option<(cd::Session, u32)> = None;
    println!("{}", json!({"ready": true, "layers": model.dims.layers, "hidden": model.dims.hidden, "vocab": model.dims.vocab}));
    let _ = io::stdout().flush();
    for line in io::stdin().lock().lines() {
        let Ok(line) = line else { break };
        let Ok(q) = serde_json::from_str::<Value>(&line) else { println!("{}", json!({"error": "json"})); continue };
        let answer = match q["op"].as_str() {
            Some("load_map") => match Map::read(q["path"].as_str().unwrap_or("")) {
                Some(m) => { maps.insert(q["name"].as_str().unwrap_or("").to_string(), m); json!({"ok": true}) }
                None => json!({"error": "map"}),
            },
            Some("run") => run(&model, screen.as_ref(), &maps, &q, &mut keep),
            // One more greedy token for the session the last "run" left.
            Some("more") => match keep.as_mut() {
                Some((s, last)) => match cd::pick_with(&model, s, *last, screen.as_ref(), &mut cd::Whole) {
                    Ok(t) => { *last = t; json!({"gen": [t]}) }
                    Err(e) => json!({"error": format!("{e:?}")}),
                },
                None => json!({"error": "no session"}),
            },
            _ => json!({"error": "op"}),
        };
        println!("{answer}");
        let _ = io::stdout().flush();
    }
}

fn run<'m>(model: &'m cd::Model<'m>, screen: Option<&hologram_ai_exact::HeadScreen>, maps: &BTreeMap<String, Map>, q: &Value, keep: &mut Option<(cd::Session, u32)>) -> Value {
    let u = |v: &Value| v.as_array().map(|a| a.iter().filter_map(|x| x.as_u64().map(|y| y as u32)).collect::<Vec<u32>>()).unwrap_or_default();
    let ids = u(&q["ids"]); let pos = q["pos"].as_u64().unwrap_or(0) as usize; let steps = q["steps"].as_u64().unwrap_or(1) as usize;
    if ids.is_empty() || pos >= ids.len() { return json!({"error": "ids"}); }
    let probe: Vec<usize> = u(&q["probe"]).into_iter().map(|l| l as usize).collect();
    let patch: Option<(usize, Vec<u32>)> = match q["patch_layer"].as_u64() {
        None => None,
        Some(l) => match q["map"].as_str() {
            Some(name) => match maps.get(name) { Some(m) => Some((l as usize, m.apply(&u(&q["key"])))), None => return json!({"error": "no such map"}) },
            None => Some((l as usize, u(&q["row"]))),
        },
    };
    let mut s = cd::Session::new(model);
    let mut keys = serde_json::Map::new();
    let last = ids.len() - 1;
    let mut gen = Vec::new();
    for (i, &tok) in ids.iter().enumerate() {
        if i == pos {
            if !probe.is_empty() { s.probe_residuals(probe.clone()); }
            if let Some((l, row)) = &patch { s.patch(*l, row.clone()); }
        }
        let r = if i < last { cd::advance(model, &mut s, tok).map(|()| 0) } else { cd::pick_with(model, &mut s, tok, screen, &mut cd::Whole) };
        match r { Ok(t) => if i == last { gen.push(t) }, Err(e) => return json!({"error": format!("{e:?}")}) }
        if i == pos { for (l, row) in s.residuals() { keys.insert(l.to_string(), json!(row)); } }
    }
    while gen.len() < steps {
        let prev = *gen.last().unwrap_or(&0);
        match cd::pick_with(model, &mut s, prev, screen, &mut cd::Whole) { Ok(t) => gen.push(t), Err(e) => return json!({"error": format!("{e:?}")}) }
    }
    *keep = Some((s, *gen.last().unwrap_or(&0)));
    json!({"gen": gen, "keys": keys})
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    match a.get(1).map(String::as_str) {
        Some("serve") => serve(a.get(2).map_or("", String::as_str)),
        Some("fit") => {
            let rows: usize = a[4].parse().unwrap_or(0); let (da, db): (usize, usize) = (a[5].parse().unwrap_or(0), a[6].parse().unwrap_or(0));
            let (Some(za), Some(mut zb)) = (read_keys(&a[2], rows, da), read_keys(&a[3], rows, db)) else { eprintln!("keys"); return };
            if let Some(seed) = a.get(8).and_then(|s| s.parse::<u64>().ok()) {
                // Shuffled control: pair A's rows with a seeded permutation of B's rows.
                let mut st = seed; let mut idx: Vec<usize> = (0..rows).collect();
                for i in (1..rows).rev() { let j = (splitmix(&mut st) % (i as u64 + 1)) as usize; idx.swap(i, j); }
                zb = idx.iter().flat_map(|&r| zb[r * db..(r + 1) * db].to_vec()).collect();
            }
            let m = fit(&za, &zb, rows, da, db);
            if m.write(&a[7]).is_err() { eprintln!("write"); }
        }
        Some("random") => {
            // A random semi-orthogonal map with the mu and s of a fitted one: the polar factor of a seeded integer matrix.
            let (Some(real), Ok(seed)) = (Map::read(&a[2]), a[3].parse::<u64>()) else { eprintln!("random"); return };
            let mut st = seed;
            let c: Vec<i64> = (0..real.dout * real.din).map(|_| (splitmix(&mut st) >> 44) as i64 - (1 << 19)).collect();
            let r = polar(&c, real.dout, real.din);
            let m = Map { din: real.din, dout: real.dout, mu_in: real.mu_in, mu_out: real.mu_out, s: real.s, r };
            if m.write(&a[4]).is_err() { eprintln!("write"); }
        }
        Some("bits") => println!("{:08x}", decimal_bits(a.get(2).map_or("", String::as_str))),
        _ => eprintln!("usage: plato-probe serve <model-dir> | fit <keysA> <keysB> <rows> <dA> <dB> <out.map> [shuffle-seed]"),
    }
}
