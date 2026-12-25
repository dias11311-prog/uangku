"""Panen template tombol & angka font kartun dari screenshot. Dijalankan di komputer.

    python panen.py <folder berisi kem1.png bayar.png stok.png adu2.png utang.png tip.png toko1.png promo.png hasil.png>
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from PIL import Image
from baca import potongan, kotak, H

F = sys.argv[1]
G = {}
def buka(n):
    if n not in G:
        im = Image.open(f"{F}/{n}.png").convert("RGB")
        if im.width != 2400:
            im = im.resize((2400, 1080), Image.BICUBIC)
        G[n] = np.asarray(im).astype(np.int16)
    return G[n]

hasil = {}
def simpan(jenis, nama, a):
    hasil[f"{jenis}|{len(hasil)}|{nama.replace('/', '%')}"] = a

# (tulisan, berkas, kotak di tengah tombol, koordinat 2000x900)
for nama, f, (x0, y0, x1, y1) in [
        ("Kasih utang", "utang", (1055, 548, 1238, 584)), ("Tolak", "utang", (806, 548, 900, 582)),
        ("Main!", "tip", (1100, 570, 1192, 602)),
        ("Ya, bayar", "bayar", (1176, 624, 1288, 662)), ("Belanja lewat HP", "stok", (1660, 672, 1852, 706)),
        ("Checkout", "toko1", (1532, 718, 1640, 750)), ("Tutup Warung", "stok", (1360, 784, 1462, 858)),
        ("Buka Warung", "v_buka", (932, 430, 1070, 466)), ("Lanjut", "hasil", (962, 734, 1036, 768)), ("Lanjut#2", "p_selesai", (956, 684, 1042, 720))]:
    a = buka(f)[round(y0 * 1.2):round(y1 * 1.2), round(x0 * 1.2):round(x1 * 1.2)]
    simpan("teks", nama, a.mean(2).round().clip(0, 255).astype(np.uint8))

# Judul di pojok kiri panel, dipakai untuk mengenali layar mana yang terbuka.
for nama, f, (x0, y0, x1, y1) in [
        ("kembalian", "kem1", (496, 90, 886, 120)), ("bungkus", "bungkus", (496, 90, 714, 120)),
        ("mancing", "p_siap", (360, 78, 708, 106)), ("belanja", "toko1", (355, 114, 548, 140)),
        ("kurir", "bayar", (358, 134, 554, 168)), ("hp", "toko1", (1362, 798, 1475, 825)),
        # dari rekaman layar
        ("nasi kotak", "v_nasi", (494, 104, 830, 142)), ("sembako", "v_sembako", (494, 104, 794, 142)),
        ("wipol", "v_wipol", (850, 104, 1036, 142)), ("masjid", "v_masjid", (494, 104, 672, 142)),
        ("kebun", "v_kebun", (358, 88, 556, 126)), ("checkout", "v_checkout", (358, 134, 494, 168)),
        ("bayar?", "v_bayar0", (890, 190, 1110, 232)), ("energi", "v_energi", (800, 36, 1000, 76)),
        ("terima upah", "v_upah", (598, 520, 750, 556)), ("astaghfirullah", "v_maling", (888, 560, 1115, 594)),
        ("dukung", "v_jalan", (1500, 34, 1642, 66))]:
    a = buka(f)[round(y0 * 1.2):round(y1 * 1.2), round(x0 * 1.2):round(x1 * 1.2)].mean(2)
    a = (a - a.min()) * 255 / (a.max() - a.min())
    simpan("judul", f"{nama},{round(x0 * 1.2)},{round(y0 * 1.2)}", a.round().astype(np.uint8))

gelap = lambda a: a.max(2) < 125
kuning = lambda a: (a[..., 0] > 190) & (a[..., 1] > 150) & (a[..., 2] < 150)
hijau = lambda a: (a[..., 1] > 170) & (a[..., 0] < 190) & (a[..., 2] < 190)
merah = lambda a: (a[..., 0] > 150) & (a[..., 1] < 130)
putih = lambda a: a.min(2) > 200
skor = lambda a: (a[..., 0] > 200) & (a[..., 1] > 160) & (a[..., 2] < 150)
for f, (x0, y0, x1, y1), w, s in [
        ("kem1", (650, 735, 715, 770), gelap, "5000"), ("bayar", (956, 306, 1088, 343), kuning, "125000"),
        ("kem1", (674, 623, 764, 656), merah, "15000"),
        ("stok", (1900, 410, 1930, 430), kuning, "21"), ("stok", (1900, 464, 1930, 485), kuning, "18"),
        ("stok", (1900, 492, 1930, 512), kuning, "22"), ("stok", (1900, 574, 1930, 595), kuning, "16"),
        ("adu2", (946, 508, 992, 540), gelap, "0/1"),
        ("adu2", (456, 102, 538, 132), hijau, "28890"), ("adu2", (1505, 102, 1578, 132), hijau, "21616"),
        ("adu2", (1504, 330, 1543, 349), gelap, "7000"), ("adu2", (1504, 584, 1543, 603), gelap, "4000"),
        ("adu2", (308, 457, 346, 477), gelap, "3500"), ("adu2", (1504, 457, 1543, 477), gelap, "3000"),
        *((f, (1360, 133, 1533, 193), skor, s) for f, s in [
            ("v_s13", "13/13"), ("v_s14", "14/15"), ("v_s16", "16/15"), ("v_s17", "17/13"), ("v_s19", "19/15"),
            ("v_s24", "24/18"), ("v_s3", "2/13"), ("v_s4", "3/15"), ("v_s7", "7/15")]),
        ("utang", (1684, 40, 1768, 88), hijau, None), ("tip", (1684, 40, 1768, 88), hijau, None)]:
    if s is None:
        continue
    m = w(buka(f)[round(y0 * 1.2):round(y1 * 1.2), round(x0 * 1.2):round(x1 * 1.2)])
    ks = [k for _, _, k in potongan(m) if k.sum() >= 10]
    t = max(k.shape[0] for k in ks)
    ks = [k for k in ks if k.shape[0] > t * .45]
    if len(ks) != len(s):
        print("LEWAT", f, s, len(ks)); continue
    for c, k in zip(s, ks):
        b = np.asarray(Image.fromarray((k * 255).astype(np.uint8)).resize((max(3, round(H * k.shape[1] / k.shape[0])), H), Image.BOX)) > 127
        simpan("angka", c, b)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bawaan.npz")
np.savez_compressed(out, **hasil)
print(sorted(k.split("|")[2] for k in hasil if k.startswith("angka")), os.path.getsize(out))
