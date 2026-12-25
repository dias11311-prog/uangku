"""Di luar warung: menyapa warga yang dilewati dan menekan tombol kerja sampingan.

Pak Misran selalu kamu yang jalankan. Bot tidak punya joystick dan tidak pernah menekan "Ikuti".
Koordinat piksel layar 2400x1080.
"""
import os

import numpy as np

from baca import kotak, mirip, ubah_ukuran
from layar import abu


def menit(s):
    """'08.10' -> 490"""
    j, m = str(s).split(".")
    return int(j) * 60 + int(m)


def tulisan_tombol(a, x, y):
    """Tulisan coklat di tombol kuning, tingginya disamakan 24 piksel. None kalau kosong."""
    r = a[y - 45:y + 45, x - 215:x + 215].astype(np.int16)
    k = kotak((r[..., 0] < 190) & (r[..., 0] > 70) & (r[..., 2] < 90))
    if k is None or k.shape[0] < 20 or k.shape[1] < 60:
        return None
    return ubah_ukuran(k, 24, round(24 * k.shape[1] / k.shape[0]))


class Harian:
    nama = "harian"

    def __init__(self, mesin):
        self.m = mesin
        self.ikut = 0.0                     # sejak kapan game menjalankan Pak Misran (tombol "Ikuti")
        self.luput, self.menyapa = [], -1e9
        self.tombol_lama = None
        self.berkas = os.path.join(mesin.folder, "sapa.npz")
        self.hari, self.calon = None, [None, 0]     # gambar tulisan tanggal game
        self.disapa = []                    # gambar nama warga yang sudah disapa hari ini
        try:
            with np.load(self.berkas) as d:
                self.hari = d["hari"]
                self.disapa = [d[k] for k in d.files if k != "hari"]
        except (OSError, ValueError, KeyError):
            pass

    # ---------- baca layar ----------
    def jam(self, a):
        """Jam game dalam menit, None kalau tidak terbaca (layar redup, tertutup popup)."""
        r = a[50:112, 100:300].astype(np.int16)
        s = self.m.bawaan.angka(r.min(2) > 190)
        if len(s) != 4 or not s.isdigit() or int(s[:2]) > 23 or int(s[2:]) > 59:
            return None
        return int(s[:2]) * 60 + int(s[2:])

    def tombol_kanan(self, a):
        """Tombol kuning di pojok kanan bawah: (x, y, lebar)."""
        for x0, y0, x1, y1 in self.m.bawaan.kotak_kuning(a[840:1040, 1600:]):
            if x1 + 1600 > 2300 and x1 - x0 > 300:
                return 1600 + (x0 + x1) // 2, 840 + (y0 + y1) // 2, x1 - x0
        return None

    def sudah_tutup(self, a):
        """True kalau warung jangan dibuka lagi hari ini."""
        t = self.jam(a)
        return t is not None and t >= menit(self.m.cfg["jam_tutup"])

    # ---------- hari ----------
    @staticmethod
    def tanggal(a):
        """Gambar tulisan "SENIN, 13 JAN" di pojok kiri atas."""
        k = kotak(a[126:158, 104:330].min(2) > 165)
        if k is None or k.shape[0] < 16 or k.shape[1] < 90:
            return None
        return ubah_ukuran(k, 24, round(24 * k.shape[1] / k.shape[0]))

    @staticmethod
    def _tanggal_sama(d, k):
        return abs(d.shape[1] - k.shape[1]) <= 8 and mirip(ubah_ukuran(d, 24, k.shape[1]), k) > 0.75

    def cek_hari(self, a):
        """Hari berganti: semua warga boleh disapa lagi."""
        k = self.tanggal(a)
        if k is None or (self.hari is not None and self._tanggal_sama(self.hari, k)):
            self.calon = [None, 0]
            return
        # Tiga kali baca yang sama, supaya layar yang sedang memudar tidak dikira hari baru.
        lama, n = self.calon
        self.calon = [k, n + 1 if lama is not None and self._tanggal_sama(lama, k) else 1]
        if self.calon[1] >= 3:
            if self.hari is not None:
                self.m.catat("hari baru, semua warga boleh disapa lagi")
                self.disapa.clear()
            self.hari, self.calon = k, [None, 0]
            self._simpan()

    def _simpan(self):
        if self.hari is None:
            return
        try:
            with open(self.berkas + ".baru", "wb") as f:
                np.savez_compressed(f, hari=self.hari, **{f"w{i}": k for i, k in enumerate(self.disapa)})
            os.replace(self.berkas + ".baru", self.berkas)
        except OSError:
            pass

    # ---------- di luar ----------
    def kerja(self, a):
        m = self.m
        self.cek_hari(a)
        if self.sapa(a):
            return
        m.energi.akhir = m.energi.persen(a, True)
        if m.bawaan.cari_judul(a, "berhenti", 25, 60):
            return self.mengikuti(a, m.jam.time())
        self.tombol_lama = None
        if self.ikut and m.jam.time() - self.ikut > 180:
            self.ikut = 0.0
        m.status = "di luar warung, kamu yang jalan"
        m.jam.sleep(0.03)

    def mau_kerja(self):
        """Tawaran kerja gratis diterima selama energinya cukup."""
        e = self.m.energi.akhir
        return self.m.cfg["sampingan"] and (bool(self.ikut) or e is None or e >= self.m.cfg["energi_min_kerja"])

    def baru_menyapa(self):
        return self.m.jam.time() - self.menyapa < 25

    def _sama(self, d, k):
        return abs(d.shape[1] - k.shape[1]) <= 6 and \
            mirip(ubah_ukuran(d, 24, k.shape[1])[:, 52:], k[:, 52:]) > 0.75

    def _coret(self, k):
        self.disapa.append(k)
        self.menyapa = self.m.jam.time()
        self._simpan()
        self.m.catat(f"sapa warga (ke-{len(self.disapa)} hari ini)")

    def terbuka(self):
        """Obrolan terbuka agak telat sesudah tombol Sapa ditekan: warganya tetap dicoret."""
        if self.luput and self.m.jam.time() - self.luput[-1][1] < 8:
            self._coret(self.luput.pop()[0])

    def sapa(self, a):
        """Sapa warga di dekat Pak Misran yang belum disapa hari ini."""
        m = self.m
        p = self.tombol_kanan(a) if m.cfg["sapa_warga"] else None
        k = tulisan_tombol(a, *p[:2]) if p else None
        if k is None or k.shape[1] < 60 or mirip(k[:, :52], m.bawaan.sapa) < 0.7:
            return False
        if any(self._sama(d, k) for d in self.disapa):
            return False
        kini = m.jam.time()
        self.luput = [(d, w) for d, w in self.luput if kini - w < 40]
        if sum(self._sama(d, k) for d, _ in self.luput) >= 4:
            return False
        m.hp.ketuk(*p[:2])
        # Baru dicoret kalau obrolannya benar-benar terbuka.
        for _ in range(6):
            m.jam.sleep(0.2)
            b = m._frame()
            if b is not None and not m.modul[-1].lapang(b):
                self._coret(k)
                return True
        self.luput.append((k, kini))
        return True

    def mengikuti(self, a, kini):
        """Game sedang menjalankan Pak Misran sendiri. Begitu tombol kerjanya muncul, tekan."""
        m = self.m
        m.status = "jalan ke tempat kerja sampingan"
        if not self.ikut:
            self.ikut = kini
        p = self.tombol_kanan(a)
        kecil = abu(a[400:800:8, 800:1700:8])
        if p is None:
            self.tombol_lama = None
        else:
            # Tombol lebar = "Bantu ... (+Rp35.000)". Yang lain harus diam dulu: itu cuma dilewati.
            t = self.tombol_lama
            if t is None or np.median(np.abs(kecil - t[0])) > 3:
                t = self.tombol_lama = (kecil, kini)
            k = tulisan_tombol(a, *p[:2])
            kenal = k is not None and k.shape[1] >= 60 and mirip(k[:, :52], m.bawaan.sapa) >= 0.7
            if p[2] > 465 or (not kenal and kini - t[1] > 0.8):
                m.catat("sampai, mulai kerja")
                m.hp.ketuk(*p[:2])
                self.tombol_lama = None
                m.jam.sleep(0.8)
                return
        m.jam.sleep(0.15)
