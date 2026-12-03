"""Exact int64 reference of UOR-Foundation/mnist's network (src/Mnist/Network.lex.tex).

Every operation follows the LexLean definitions: requant(m, z, bias, x) = clamp(((x + bias) * m + 2^31 + z * 2^32)
quot 2^32, 0, 255); padding of 2; 2x2 and 3x3 max pooling; flatten by channel, row, column; the output
code's second requantisation; argmax keeping the first maximum.
"""
import gzip, os
import numpy as np

FILES = {'conv1-weights': ('<i1', (8, 1, 5, 5)), 'conv1-bias': ('<i4', (8,)), 'conv1-multipliers': ('<i8', (8,)),
         'conv2-weights': ('<i1', (16, 8, 5, 5)), 'conv2-bias': ('<i4', (16,)), 'conv2-multipliers': ('<i8', (16,)),
         'fc-weights': ('<i1', (256, 10)), 'fc-bias': ('<i4', (10,)), 'fc-multipliers': ('<i8', (10,)),
         'output-quantization': ('<i8', (5,))}
FRONT = ('conv1-weights', 'conv1-bias', 'conv1-multipliers', 'conv2-weights', 'conv2-bias', 'conv2-multipliers')


def load(artifact_dir, names=FILES):
    return {n: np.frombuffer(open(os.path.join(artifact_dir, n + '.bin'), 'rb').read(), FILES[n][0])
            .reshape(FILES[n][1]).astype(np.int64) for n in names}


def idx(path, header):
    return np.frombuffer(gzip.open(path).read()[header:], np.uint8)


def requant(m, z, bias, x):
    t = (x + bias) * m + 2 ** 31 + z * 2 ** 32
    q = np.where(t >= 0, t // 2 ** 32, -((-t) // 2 ** 32))     # quotient toward zero
    return np.clip(q, 0, 255)


def conv(x, w, b, m):
    """x: [N, C, H, W] int64; w: [O, C, 5, 5]; padding 2; then requantisation per output channel."""
    n, c, h, wd = x.shape
    p = np.zeros((n, c, h + 4, wd + 4), np.int64); p[:, :, 2:-2, 2:-2] = x
    acc = np.zeros((n, w.shape[0], h, wd), np.int64)
    for ky in range(5):
        for kx in range(5):
            acc += np.einsum('nchw,oc->nohw', p[:, :, ky:ky + h, kx:kx + wd], w[:, :, ky, kx])
    return requant(m[None, :, None, None], 0, b[None, :, None, None], acc)


def pool(x, k):
    n, c, h, w = x.shape; h2, w2 = h // k, w // k
    return x[:, :, :h2 * k, :w2 * k].reshape(n, c, h2, k, w2, k).max(axis=(3, 5))


def features(P, images):
    """images: [N, 784] uint8 -> [N, 256] int64 codes in 0..255 (the L2 interface)."""
    x = images.reshape(-1, 1, 28, 28).astype(np.int64)
    x = pool(conv(x, P['conv1-weights'], P['conv1-bias'], P['conv1-multipliers']), 2)
    x = pool(conv(x, P['conv2-weights'], P['conv2-bias'], P['conv2-multipliers']), 3)
    return x.reshape(x.shape[0], -1)


def codes(P, flat):
    fz, a, b_, bz, oz = (int(v) for v in P['output-quantization'])
    mm = requant(P['fc-multipliers'][None, :], fz, 0, flat @ P['fc-weights'])
    t = (mm - fz) * a + (P['fc-bias'][None, :] - bz) * b_ + 2 ** 31 + oz * 2 ** 32
    q = np.where(t >= 0, t // 2 ** 32, -((-t) // 2 ** 32))
    return np.clip(q, 0, 255)


def classify(P, flat):
    return codes(P, flat).argmax(1)            # numpy argmax keeps the first maximum, as Core.argmax does
