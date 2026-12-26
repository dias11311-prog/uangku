"""Bikin template judul kecil (tampilan akhir Desember) dari template judul panel lama.

Hurufnya sama, hanya lebih kecil. Judul yang ada rekaman barunya dipotong langsung dari rekaman.
    python dev/judul_baru.py packing.png nasi_kotak.png rengginang.png
"""
import sys

import numpy as np
from PIL import Image

SKALA, X, TENGAH, TINGGI = 0.772, 506, 54, 31
LAMA = ("sembako", "wipol", "masjid", "sunlight", "telusuri", "antar", "angkut", "kebun", "mancing", "bungkus")


def tambah(d, nama, x, y, t):
    for k in [k for k in d if k.startswith("judul|") and k.split("|")[2].split(",")[0] == nama]:
        del d[k]
    n = max(int(k.split("|")[1]) for k in d) + 1
    d[f"judul|{n}|{nama},{x},{y}"] = np.asarray(t, np.uint8)


def abu(p, x0, y0, x1, y1):
    a = np.asarray(Image.open(p).convert("RGB").resize((2400, 1080), Image.BICUBIC))
    return a[y0:y1, x0:x1].astype(float).mean(2).round()


def main(berkas, packing, nasi, reng):
    d = dict(np.load(berkas))
    judul = {k.split("|")[2].split(",")[0]: (int(k.split(",")[1]), d[k]) for k in d if k.startswith("judul|")}
    for n in LAMA:
        x, t = judul[n]
        awal = 430 if n in ("kebun", "mancing") else 593
        terang = np.flatnonzero((t > t.max() * 0.6).sum(1) > 2)
        t = t[max(0, terang[0] - 3):terang[-1] + 4]
        h, w = round(t.shape[0] * SKALA), round(t.shape[1] * SKALA)
        k = np.asarray(Image.fromarray(t).resize((w, h), Image.LANCZOS))
        tambah(d, "baru " + n, round(X + (x - awal) * SKALA), TENGAH - h // 2, k)
    for n, p, x1 in (("packing", packing, 924), ("nasi kotak", nasi, 1018), ("rengginang", reng, 951)):
        tambah(d, "baru " + n, X, 37, abu(p, X, 37, x1, 72))
    # Rengginang tidak punya panel lama; judul besarnya dipakai setelah layar dikembalikan ke letak lama.
    t = abu(reng, X, 37, 951, 72).astype(np.uint8)
    tambah(d, "rengginang", 593, 130, np.asarray(Image.fromarray(t).resize((round(t.shape[1] / SKALA), 45), Image.LANCZOS)))
    np.savez_compressed(berkas, **d)


if __name__ == "__main__":
    main("bawaan.npz", *sys.argv[1:])
