//! Times prism-hologram-ai's integer engine natively: prompt ids, then greedy steps, probing one layer's residual.
//! usage: plato-probe <model-dir with config.json and onnx/model_q4f16.onnx> <steps> <probe-layer>
use std::{collections::BTreeMap, fs, time::Instant};
use hologram_ai_cpu_decode as cd;
use hologram_ai_onnx_preflight::stream::{Data, Event, Stream};

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let dir = &a[1];
    let steps: usize = a[2].parse().unwrap_or(8);
    let layer: usize = a[3].parse().unwrap_or(7);
    let graph = fs::read(format!("{dir}/onnx/model_q4f16.onnx")).unwrap_or_default();
    let c: serde_json::Value = serde_json::from_str(&fs::read_to_string(format!("{dir}/config.json")).unwrap_or_default()).unwrap_or_default();
    let t0 = Instant::now();
    let mut stream = Stream::new();
    let (mut nodes, mut inits) = (Vec::new(), BTreeMap::new());
    while (stream.position() as usize) < graph.len() {
        let at = stream.position() as usize;
        let Ok(events) = stream.feed(&graph[at..]) else { eprintln!("graph does not read"); return };
        for event in events {
            match event {
                Event::Node(node) => nodes.push(node),
                Event::Tensor(t) => {
                    if let Data::Inline { offset, length } = t.data {
                        inits.insert(t.name, cd::Initializer { data_type: t.data_type, bytes: &graph[offset as usize..(offset + length) as usize] });
                    }
                }
                _ => {}
            }
        }
    }
    let n = |k: &str| c[k].as_u64().unwrap_or(0);
    // rms_norm_eps is configuration, read once as the binary32 bits the export states; no arithmetic on it.
    let eps_bits = c["rms_norm_eps"].as_str().map_or_else(|| c["rms_norm_eps"].to_string(), str::to_string).parse::<f32>().map_or(0, f32::to_bits);
    let config = cd::Config { heads: n("num_attention_heads") as usize, kv_heads: n("num_key_value_heads") as usize,
        rope_theta: c["rope_theta"].as_u64().unwrap_or_else(|| c["rope_theta"].to_string().split('.').next().and_then(|s| s.parse().ok()).unwrap_or(0)),
        rms_norm_eps: eps_bits, scaling: hologram_ai_exact::RopeScaling::None };
    let model = match cd::read(&nodes, &inits, config) { Ok(m) => m, Err(e) => { eprintln!("read: {e:?}"); return } };
    eprintln!("loaded {} nodes, {} initializers in {:.1} s", nodes.len(), inits.len(), t0.elapsed().as_secs_f64());
    let screen = cd::head_screen(&model);
    let prompt: [u32; 8] = [785, 6722, 315, 9625, 374, 12095, 13, 576];
    let run = |patch: Option<Vec<u32>>| -> (Vec<u32>, Vec<u32>, f64, f64) {
        let mut s = cd::Session::new(&model); let mut key = Vec::new();
        let t1 = Instant::now();
        for (i, &tok) in prompt.iter().enumerate() {
            if i == 3 { s.probe(layer, cd::Component::Residual); if let Some(p) = &patch { s.patch(layer, p.clone()); } }
            if cd::advance(&model, &mut s, tok).is_err() { return (vec![], vec![], 0.0, 0.0); }
            if i == 3 { key = s.probed().unwrap_or_default(); }
        }
        let pre = t1.elapsed().as_secs_f64();
        let mut tok = *prompt.last().unwrap_or(&0); let mut out = Vec::new(); let t2 = Instant::now();
        for _ in 0..steps { tok = cd::pick_with(&model, &mut s, tok, screen.as_ref(), &mut cd::Whole).unwrap_or(0); out.push(tok); }
        (key, out, pre, t2.elapsed().as_secs_f64())
    };
    let (key, out, pre, gen) = run(None);
    eprintln!("plain: prefill {:.3} s/id, screened greedy {:.3} s/step, tokens {:?}", pre / 8.0, gen / steps as f64, out);
    let (_, out_self, _, _) = run(Some(key.clone()));
    eprintln!("patched with its own key: tokens equal = {}", out_self == out);
    let (_, out_zero, _, _) = run(Some(vec![0u32; key.len()]));
    eprintln!("patched with zeros: tokens {:?}", out_zero);
}
