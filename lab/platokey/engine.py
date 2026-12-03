"""Client for the integer engine server (`plato-probe serve`). Integer only: token ids, binary32 bit patterns as u32.

The tokenizer is Hugging Face `tokenizers` (Rust, no floating point). The last subject token is the last token whose
span ends at or before the subject's end.
"""
import json, os, subprocess
from tokenizers import Tokenizer


class Engine:
    def __init__(self, exe, model_dir):
        self.p = subprocess.Popen([os.path.abspath(exe), 'serve', model_dir], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.info = json.loads(self.p.stdout.readline())
        if not self.info.get('ready'):
            raise RuntimeError(self.info)
        self.tok = Tokenizer.from_file(f'{model_dir}/tokenizer.json')

    def ask(self, q):
        self.p.stdin.write(json.dumps(q) + '\n'); self.p.stdin.flush()
        a = json.loads(self.p.stdout.readline())
        if 'error' in a:
            raise RuntimeError(a['error'])
        return a

    def encode(self, prompt, subject):
        enc = self.tok.encode(prompt, add_special_tokens=True)
        end = prompt.rfind(subject) + len(subject)
        pos = max(i for i, (a, b) in enumerate(enc.offsets) if a < b <= end)
        return enc.ids, pos

    def run(self, prompt, subject, steps, probe=(), patch_layer=None, row=None, map_name=None, key=None):
        ids, pos = self.encode(prompt, subject)
        q = {'op': 'run', 'ids': ids, 'pos': pos, 'steps': steps, 'probe': list(probe)}
        if patch_layer is not None:
            q['patch_layer'] = patch_layer
            if map_name is not None:
                q['map'], q['key'] = map_name, key
            else:
                q['row'] = row
        a = self.ask(q)
        return self.tok.decode(a['gen']), a['gen'], {int(l): v for l, v in a['keys'].items()}

    def answer_len(self, answer):
        return len(self.tok.encode(' ' + answer, add_special_tokens=False).ids)

    def load_map(self, name, path):
        self.ask({'op': 'load_map', 'name': name, 'path': path})

    def close(self):
        self.p.stdin.close(); self.p.wait()
