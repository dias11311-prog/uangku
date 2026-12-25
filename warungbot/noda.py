"""Telusuri Noda Baju Ucup: cari lingkaran mulai, titik akhir, dan jejak noda di antaranya."""
import heapq

import numpy as np

X0, Y0, X1, Y1 = 800, 270, 1540, 810        # daerah baju, piksel layar 2400x1080
K = 3                                       # pengecilan untuk mencari lingkaran
SUDUT = [(np.cos(t), np.sin(t)) for t in np.arange(24) * np.pi / 12]


def _geser(m, dx, dy):
    return np.roll(m, (-int(round(dy)), -int(round(dx))), (0, 1))


def titik(a):
    """((x, y) mulai, (x, y) akhir), masing-masing bisa None."""
    r = a[Y0:Y1:K, X0:X1:K].astype(np.int16)
    putih = r.min(2)
    emas = (r[..., 0] > 200) & (r[..., 1] > 150) & (r[..., 2] < 150) & (r[..., 0] - r[..., 2] > 80)
    terbaik = (0, None)
    for j in (8, 9, 10, 11, 12, 13, 14, 15):
        n = np.zeros(putih.shape, np.int16)
        for c, s in SUDUT:
            p = np.maximum(_geser(putih, c * j, s * j), np.maximum(_geser(putih, c * (j - .7), s * (j - .7)),
                                                                   _geser(putih, c * (j + .7), s * (j + .7))))
            n += (p > 170) & (p > _geser(putih, c * (j - 4), s * (j - 4)) + 14) & \
                 (p > _geser(putih, c * (j + 4), s * (j + 4)) + 14)
        n[:14], n[-14:], n[:, :14], n[:, -14:] = 0, 0, 0, 0
        i = int(n.argmax())
        if n.flat[i] > terbaik[0]:
            terbaik = (int(n.flat[i]), divmod(i, n.shape[1]))
    n = np.zeros(putih.shape, np.int16)
    for j in (4, 5, 6, 7):
        n = np.maximum(n, sum(_geser(emas, c * j, s * j).astype(np.int16) for c, s in SUDUT[::2]))
    tengah = (putih > 215) & (_geser(putih, 1, 0) > 200) & (_geser(putih, -1, 0) > 200) & (_geser(putih, 0, 1) > 200)
    n = np.where(tengah, n, 0)
    i = int(n.argmax())
    ke = lambda p: (X0 + K * p[1], Y0 + K * p[0])
    return (ke(terbaik[1]) if terbaik[0] >= 15 else None,
            ke(divmod(i, n.shape[1])) if n.flat[i] >= 10 else None)


def jejak(a, awal, akhir):
    """Titik-titik di tengah noda dari awal ke akhir."""
    P = 12
    r = a[Y0:Y1, X0:X1].astype(np.float32)
    t, l = r.shape[0] // P, r.shape[1] // P
    r = r[:t * P, :l * P].reshape(t, P, l, P, 3).mean((1, 3))
    # Noda: coklat gelap. Baju merah punya hijau rendah, baju biru punya biru tinggi.
    gelap = r.max(2)
    coklat = (r[..., 0] >= r[..., 1] - 4) & (r[..., 1] >= r[..., 2] - 4) & (r[..., 1] > r[..., 0] * 0.42)
    nilai = np.where(coklat, np.clip((gelap - 85) / 75, 0, 1), 1.0)
    p = np.pad(nilai, 1, mode="edge")
    halus = sum(p[1 + dy:1 + dy + t, 1 + dx:1 + dx + l] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9
    biaya = 0.04 + (0.5 * nilai + 0.5 * halus) ** 1.5
    sel = lambda q: (min(t - 1, max(0, (q[1] - Y0) // P)), min(l - 1, max(0, (q[0] - X0) // P)))
    s, g = sel(awal), sel(akhir) if akhir else None
    jarak, dari, antre, langkah = {s: 0.0}, {}, [(0.0, s)], {s: 0.0}
    while antre:
        d, u = heapq.heappop(antre)
        if u == g:
            break
        if d > jarak[u]:
            continue
        for dy, dx, w in ((0, 1, 1), (0, -1, 1), (1, 0, 1), (-1, 0, 1), (1, 1, 1.42), (1, -1, 1.42), (-1, 1, 1.42), (-1, -1, 1.42)):
            v = (u[0] + dy, u[1] + dx)
            if 0 <= v[0] < t and 0 <= v[1] < l and (g or halus[v] < 0.5):
                e = d + w * biaya[v]
                if e < jarak.get(v, 1e9):
                    jarak[v], dari[v], langkah[v] = e, u, langkah[u] + w
                    heapq.heappush(antre, (e, v))
    if g is None:                           # titik akhirnya tertutup: ikuti noda sampai ujung terjauh
        g = max((v for v in langkah if halus[v] < 0.35), key=langkah.get, default=s)
        if langkah[g] < 6:
            return []
        akhir = (X0 + P * g[1] + P // 2, Y0 + P * g[0] + P // 2)
    jalur, u = [g], g
    while u != s:
        u = dari[u]
        jalur.append(u)
    if np.mean([nilai[v] for v in jalur[1:-1]] or [0]) > 0.45:
        return []                           # yang ketemu bukan noda
    q = [(X0 + P * x + P / 2, Y0 + P * y + P / 2) for y, x in reversed(jalur)]
    # Haluskan, lalu ambil titik tiap +-34 piksel.
    q = np.array([awal] + q[1:-1] + [akhir], float)
    h = np.array([q[max(0, i - 2):i + 3].mean(0) if 0 < i < len(q) - 1 else q[i] for i in range(len(q))])
    hasil = [tuple(h[0])]
    for p_ in h[1:-1]:
        if np.hypot(*(p_ - hasil[-1])) >= 34:
            hasil.append(tuple(p_))
    return [(int(x), int(y)) for x, y in hasil + [tuple(h[-1])]]


def rute(a):
    """Jejak dari lingkaran mulai sampai akhir, [] kalau lingkarannya tidak kelihatan."""
    awal, akhir = titik(a)
    if awal is None:
        return []
    return (jejak(a, awal, akhir) if akhir else []) or jejak(a, awal, None)
