"""Panen Padi Abah Karta: sabet padi yang sudah kuning, lewati yang masih hijau (-1).

Tiga baris padi diam di tempatnya: tumbuh hijau, lalu menguning, dan tumbuh lagi setelah disabet.
Dibaca dari batangnya, karena daun padi yang bersebelahan saling menempel. Koordinat 2400x1080.
"""
import numpy as np

from sampingan import Lomba, iris

# (atas, bawah) pita batang tiap baris, tepat di atas sisa potongan padi, dan tinggi sabetannya.
BARIS = (((486, 512), 468), ((696, 719), 660), ((914, 940), 880))


def batang(a, pita):
    """[(x, matang)] padi di satu baris, dari kiri."""
    r = iris(a, 60, pita[0], 2340, pita[1])
    hijau = (r[..., 1] > r[..., 0] + 25) & (r[..., 1] > r[..., 2] + 50)
    kuning = (r[..., 0] > 135) & (r[..., 0] - r[..., 2] > 85) & (r[..., 1] - r[..., 2] > 50) & ~hijau
    isi = (hijau | kuning).mean(0) > 0.6
    x = np.flatnonzero(isi)
    hasil = []
    if len(x):
        for q in np.split(x, np.flatnonzero(np.diff(x) > 12) + 1):
            if 30 <= q[-1] - q[0] <= 130:
                p = slice(q[0], q[-1] + 1)
                hasil.append((60 + (int(q[0]) + int(q[-1])) // 2, bool(kuning[:, p].sum() > 2 * hijau[:, p].sum())))
    return hasil


def sabetan(padi, y):
    """Garis sabet untuk satu baris: menerus selama kuning, putus di yang hijau."""
    garis, rombongan = [], []
    for x, matang in padi + [(None, False)]:
        if matang:
            rombongan.append(x)
        elif rombongan:
            x0, x1 = rombongan[0] - 60, rombongan[-1] + 60
            garis.append((x0, y, x1, y, 90 + (x1 - x0) // 5))
            rombongan = []
    return garis


class Padi(Lomba):
    judul = ("panen padi",)

    def skor(self, a):
        r = iris(a, 1684, 40, 1912, 112)
        ada, _, minta = self.m.bawaan.angka((r[..., 0] > 200) & (r[..., 1] > 160) & (r[..., 2] < 150)).partition("/")
        return (int(ada), int(minta)) if ada.isdigit() and minta.isdigit() else None

    def kerja(self, a):
        m = self.m
        m.status = "kerja sampingan: panen padi"
        if self.cukup(a):
            return
        garis = [g for pita, y in BARIS for g in sabetan(batang(a, pita), y)]
        if not garis:
            m.jam.sleep(0.05)
            return
        # Yang paling banyak padinya dulu. Paling banyak tiga, supaya tidak menyabet yang baru tumbuh.
        garis.sort(key=lambda g: g[0] - g[2])
        m.hp.seret_banyak(garis[:3])
