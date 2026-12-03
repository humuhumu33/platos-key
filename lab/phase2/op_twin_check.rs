//! Bit-exact check of the LexLean map operator against an independent Rust twin. Integer only.
use map_operator::{run, Bytes};
const P30: i128 = 1 << 30;
fn rhe(x: i128, k: i128) -> i128 { if k <= 0 { return x; } let d = 1i128 << k; let q = x.div_euclid(d); let r = x - q * d; let h = d / 2; if r > h || (r == h && q.rem_euclid(2) == 1) { q + 1 } else { q } }
fn clamp30(x: i128) -> i128 { x.clamp(-P30, P30) }
fn to_fixed(bits: u32) -> i128 {
    let (b3, e, m0) = ((bits >> 24) as i128, ((bits >> 23) & 0xff) as i128, (bits & 0x7f_ffff) as i128);
    if e == 255 { return 0; }
    let (m, ee) = if e == 0 { (m0, 1) } else { (m0 + (1 << 23), e) };
    let k = ee - 142;
    let mag = if k > 7 { P30 } else if k >= 0 { clamp30(m << k) } else if -k > 25 { 0 } else { rhe(m, -k) };
    if b3 > 127 { -mag } else { mag }
}
fn to_bits(y: i128) -> i64 {
    if y == 0 { return 0; }
    let a = y.abs(); let n = 128 - a.leading_zeros() as i128;
    let m1 = if n > 24 { rhe(a, n - 24) } else { a << (24 - n) };
    let carry = m1 == 1 << 24; let m = if carry { 1 << 23 } else { m1 }; let ex = n + 118 + i128::from(carry);
    ((if y < 0 { 1i128 << 31 } else { 0 }) + ex * (1 << 23) + (m - (1 << 23))) as i64
}
fn twin(din: usize, dout: usize, s: i32, mu_in: &[i32], mu_out: &[i32], r: &[i16], key: &[u32]) -> Vec<i64> {
    (0..dout).map(|j| {
        let acc: i128 = (0..din).map(|i| r[j * din + i] as i128 * (to_fixed(key[i]) - mu_in[i] as i128)).sum();
        to_bits(clamp30(rhe(clamp30(rhe(acc, 14)) * s as i128, 16) + mu_out[j] as i128))
    }).collect()
}
fn rng(s: &mut u64) -> u64 { *s = s.wrapping_add(0x9e37_79b9_7f4a_7c15); let mut z = *s; z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9); z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb); z ^ (z >> 31) }
fn main() {
    let mut st = 7u64; let (mut cases, mut equal, mut values) = (0, 0, 0usize);
    let special = [0u32, 0x8000_0000, 1, 0x8000_0001, 0x007f_ffff, 0x0080_0000, 0x7f80_0000, 0xff80_0000, 0x7fc0_0000, 0x3f80_0000, 0xbf80_0000, 0x4b00_0000, 0x4e80_0000, 0xcf00_0000, 0x3b80_0000, 0x3b7f_ffff];
    for &(din, dout, reps) in &[(1usize, 1usize, 200usize), (7, 5, 100), (64, 64, 30), (256, 256, 5), (2048, 1536, 1)] {
        for _ in 0..reps {
            let s = (rng(&mut st) % (1 << 19)) as i32 - (1 << 18);
            let mu_in: Vec<i32> = (0..din).map(|_| (rng(&mut st) % (1 << 21)) as i32 - (1 << 20)).collect();
            let mu_out: Vec<i32> = (0..dout).map(|_| (rng(&mut st) % (1 << 21)) as i32 - (1 << 20)).collect();
            let r: Vec<i16> = (0..din * dout).map(|_| rng(&mut st) as i16).collect();
            let key: Vec<u32> = (0..din).map(|i| if rng(&mut st) % 4 == 0 { special[i % special.len()] } else { let e = 100 + rng(&mut st) % 60; ((rng(&mut st) & 1) as u32) << 31 | (e as u32) << 23 | (rng(&mut st) as u32 & 0x7f_ffff) }).collect();
            let mut b = Vec::new();
            b.extend((din as u32).to_le_bytes()); b.extend((dout as u32).to_le_bytes()); b.extend(s.to_le_bytes());
            for v in &mu_in { b.extend(v.to_le_bytes()); } for v in &mu_out { b.extend(v.to_le_bytes()); }
            for v in &r { b.extend(v.to_le_bytes()); } for v in &key { b.extend(v.to_le_bytes()); }
            let want = twin(din, dout, s, &mu_in, &mu_out, &r, &key);
            let got = match run(Bytes::lit(&b)) { Ok(mut l) => { let mut v = Vec::new(); while let Some((h, t)) = l.uncons() { v.push(h); l = t; } v } Err(_) => vec![] };
            cases += 1; values += want.len(); if got == want { equal += 1; } else if cases < 5 || equal + 3 > cases { eprintln!("differs: din {din} dout {dout}: got {:?} want {:?}", &got[..got.len().min(4)], &want[..want.len().min(4)]); }
        }
    }
    println!("{equal} of {cases} cases bit-identical ({values} output values)");
}
