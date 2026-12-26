"""Alat baca umum untuk popup dan minigame: tombol kuning, teks tombol, angka."""
import os

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from baca import Pembaca, kotak, potongan


def abu(a):
    return a.astype(np.float32).mean(2)


def cari_teks(area, t):
    """Kecocokan terbaik template abu-abu `t` di dalam `area` abu-abu."""
    th, tw = t.shape
    if area.shape[0] < th or area.shape[1] < tw:
        return 0.0
    v = t[::2, ::2]
    v = (v - v.mean()).ravel()
    j = sliding_window_view(area, (th, tw))[::2, ::2, ::2, ::2]
    j = j.reshape(-1, v.size)
    j = j - j.mean(1, keepdims=True)
    return float((j @ v / (np.sqrt((j * j).sum(1) * (v * v).sum()) + 1e-3)).max())


class Bawaan:
    def __init__(self, pembaca, berkas=None):
        berkas = berkas or os.path.join(os.path.dirname(os.path.abspath(__file__)), "bawaan.npz")
        self.pembaca = pembaca
        self.teks, self.kartun, self.judul_, self.panel, self.kecil = {}, [], {}, [], []
        with np.load(berkas) as d:
            for k in d.files:
                jenis, _, nama = k.split("|")
                a = d[k].astype(np.float32)
                if jenis == "teks":
                    self.teks[nama] = a
                elif jenis == "panel":
                    self.panel.append((nama, *a.shape, a))
                elif jenis == "kecil":      # huruf stok dan promo di Belanja Online
                    self.kecil.append(({"%": "/", "persen": "%"}.get(nama, nama), *a.shape, a))
                elif jenis == "sapa":
                    setattr(self, "sapa_" + nama if nama in ("baru", "bantu") else "sapa", a > 127)
                elif jenis == "judul":
                    n, x, y = nama.split(",")
                    self.judul_[n] = (int(x), int(y), a)
                else:
                    self.kartun.append((nama.replace("%", "/"), *a.shape, a))

    # ---------- judul layar ----------
    def ada_judul(self, layar, nama):
        x, y, t = self.judul_[nama]
        area = abu(layar[y - 6:y + t.shape[0] + 6, x - 6:x + t.shape[1] + 6])
        # Layar yang tertutup popup jadi redup: judulnya masih mirip, tapi jangan dianggap aktif.
        return area.max() > 150 and cari_teks(area, t) > 0.8

    def cari_judul(self, layar, nama, dx, dy, terang=150):
        """Titik tengah tulisan yang letaknya bisa bergeser sedikit, atau None."""
        x, y, t = self.judul_[nama]
        area = abu(layar[max(0, y - dy):y + t.shape[0] + dy, max(0, x - dx):x + t.shape[1] + dx])
        if area.max() <= terang:
            return None
        n = cari_teks(area, t)
        if 0.5 < n < 0.8:                   # pencarian melompat 2 piksel: coba juga posisi ganjil
            n = max(cari_teks(area[i:, j:], t) for i, j in ((0, 1), (1, 0), (1, 1)))
        if n < 0.8:
            return None
        return x + t.shape[1] // 2, y + t.shape[0] // 2

    def judul(self, layar):
        for nama in ("kembalian", "bungkus", "mancing", "belanja", "kurir"):
            if self.ada_judul(layar, nama):
                return nama
        return None

    # ---------- tombol ----------
    @staticmethod
    def kotak_kuning(layar):
        """Kotak tombol kuning: [(x0, y0, x1, y1)]."""
        k = 6
        a = layar[::k, ::k].astype(np.int16)
        m = (a[..., 0] > 240) & (a[..., 1] > 190) & (a[..., 1] < 232) & (a[..., 2] < 110)
        hasil = []
        for x, y, p in potongan(m):
            h, w = p.shape
            if h >= 8 and w >= 8 and p.mean() > 0.6:
                hasil.append((x * k, y * k, (x + w) * k, (y + h) * k))
        return hasil

    def belanja_hijau(self, layar):
        """Titik tengah tombol hijau "Belanja di HP" di mana pun letaknya, atau None."""
        k = 6
        a = layar[::k, ::k].astype(np.int16)
        m = (a[..., 1] > 215) & (a[..., 0] < 95) & (a[..., 2] > 90) & (a[..., 2] < 175)
        t = self.judul_["belanja di hp"][2]
        for x, y, p in potongan(m):
            h, w = p.shape
            if w * k > t.shape[1] and 8 <= h < 30:
                cx, cy = int((x + w / 2) * k), int((y + h / 2) * k)
                th, tw = t.shape
                if cari_teks(abu(layar[max(0, cy - th // 2 - 14):cy + th // 2 + 14,
                                       max(0, cx - tw // 2 - 14):cx + tw // 2 + 14]), t) > 0.75:
                    return cx, cy
        return None

    def tombol(self, layar, daftar=None):
        """Tombol kuning yang tulisannya dikenal: {nama: (x, y)}."""
        hasil = {}
        for x0, y0, x1, y1 in self.kotak_kuning(layar):
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            if x1 - x0 < 100:
                continue
            nilai = []
            for nama, t in self.teks.items():
                if daftar and nama.split("#")[0] not in daftar:
                    continue
                th, tw = t.shape
                if tw > x1 - x0 + 12:
                    continue
                area = abu(layar[max(0, cy - th // 2 - 14):cy + th // 2 + 14,
                                 max(0, cx - tw // 2 - 14):cx + tw // 2 + 14])
                nilai.append((cari_teks(area, t), nama.split("#")[0]))
            if nilai and max(nilai)[0] > 0.75:
                hasil[max(nilai)[1]] = (cx, cy)
        return hasil

    # ---------- angka ----------
    def angka(self, m, font="kartun", ambang=0.6):
        """Baca angka dari masker tulisan. Titik ribuan dilewati. '7/100' -> '7/100'."""
        m = kotak(m)
        if m is None:
            return ""
        s = ""
        bagian = [p for p in potongan(m) if p[2].sum() >= 8]
        if not bagian:
            return ""
        tinggi = max(p[2].shape[0] for p in bagian)
        for _, _, k in bagian:
            if k.shape[0] < tinggi * 0.45:
                continue
            c, skor, _ = Pembaca._paling_mirip(
                k, {"kartun": self.kartun, "panel": self.panel}.get(font) or self.pembaca.angka, 0.45)
            s += c if skor >= ambang else "?"
        return s

    def rupiah(self, m, font="kartun"):
        """'Rp12.500' -> 12500. None kalau ada yang meragukan."""
        m = kotak(m)
        if m is None:
            return None
        bagian = [p for p in potongan(m) if p[2].sum() >= 8]
        if not bagian:
            return None
        # Kaki huruf p paling rendah: angka mulai setelahnya.
        p = max(bagian, key=lambda b: b[1] + b[2].shape[0])
        x = p[0] + p[2].shape[1]
        s = self.angka(m[:, x:], font)
        return int(s) if s.isdigit() else None
