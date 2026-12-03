"""Train model B (A's architecture, seed 7) and quantise its front into A's integer scheme.

usage: python -I train_b.py <train-images.gz> <train-labels.gz> <test-images.gz> <test-labels.gz> <out-dir>
Writes <out-dir>/artifacts/{conv1,conv2}-{weights,bias,multipliers}.bin, B-float.pt and b.json.
"""
import json, os, sys
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import intref

tri, trl, tei, tel, out = sys.argv[1:6]
os.makedirs(f'{out}/artifacts', exist_ok=True)
torch.manual_seed(7); np.random.seed(7); torch.set_num_threads(8)


class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.c1 = nn.Conv2d(1, 8, 5, padding=2); self.c2 = nn.Conv2d(8, 16, 5, padding=2); self.fc = nn.Linear(256, 10)

    def front(self, x):
        a1 = F.max_pool2d(F.relu(self.c1(x / 255.0)), 2)
        return a1, F.max_pool2d(F.relu(self.c2(a1)), 3)

    def forward(self, x):
        return self.fc(self.front(x)[1].flatten(1))


X = torch.from_numpy(intref.idx(tri, 16).reshape(-1, 1, 28, 28).astype(np.float32)); Y = torch.from_numpy(intref.idx(trl, 8).astype(np.int64))
net = Net(); opt = torch.optim.Adam(net.parameters(), 1e-3)
for epoch in range(4):
    perm = torch.randperm(len(X))
    for i in range(0, len(X), 128):
        b = perm[i:i + 128]; loss = F.cross_entropy(net(X[b]), Y[b]); opt.zero_grad(); loss.backward(); opt.step()
torch.save(net.state_dict(), f'{out}/B-float.pt')

with torch.no_grad():
    a1max = max(float(net.front(X[i:i + 5000])[0].max()) for i in range(0, len(X), 5000))
    a2max = max(float(net.front(X[i:i + 5000])[1].max()) for i in range(0, len(X), 5000))
s_in, s1, s2 = 1 / 255, a1max / 255, a2max / 255


def quant(conv, s_x, s_y):
    W = conv.weight.detach().numpy().astype(np.float64); b = conv.bias.detach().numpy().astype(np.float64)
    sw = np.abs(W).reshape(W.shape[0], -1).max(1) / 127
    qw = np.clip(np.round(W / sw[:, None, None, None]), -127, 127).astype(np.int8)
    qb = np.round(b / (s_x * sw)).astype(np.int32)
    m = np.round(s_x * sw / s_y * 2 ** 32).astype(np.int64)
    return qw, qb, m


for name, conv, sx, sy in (('conv1', net.c1, s_in, s1), ('conv2', net.c2, s1, s2)):
    qw, qb, m = quant(conv, sx, sy)
    qw.tofile(f'{out}/artifacts/{name}-weights.bin'); qb.astype('<i4').tofile(f'{out}/artifacts/{name}-bias.bin')
    m.astype('<i8').tofile(f'{out}/artifacts/{name}-multipliers.bin')

# B's own accuracy: integer front (exactly as the LexLean network computes it), float fully connected layer on
# the dequantised codes. Reported only; the phase 0 gate uses A's back.
P = intref.load(f'{out}/artifacts', intref.FRONT)
Xt = intref.idx(tei, 16).reshape(-1, 784); Yt = intref.idx(tel, 8)
fB = np.concatenate([intref.features(P, Xt[i:i + 1000]) for i in range(0, 10000, 1000)])
with torch.no_grad():
    logits = net.fc(torch.from_numpy(fB.astype(np.float32) * s2)).numpy()
    float_acc = int((net(torch.from_numpy(Xt.reshape(-1, 1, 28, 28).astype(np.float32))).argmax(1).numpy() == Yt).sum())
info = {'seed': 7, 'epochs': 4, 'scales': {'s_in': s_in, 'a1': s1, 'a2': s2}, 'float_accuracy': float_acc,
        'integer_front_float_fc_accuracy': int((logits.argmax(1) == Yt).sum())}
json.dump(info, open(f'{out}/b.json', 'w'), indent=1); print(info)
