"""Laundry Wangi Mba Giska: baju diseret ke mesin, Molto dipilih sesuai pesanan, dituang sampai pas.

Koordinat di berkas ini piksel layar 2400x1080 apa adanya.
"""
import numpy as np

from layar import abu, cari_teks
from sampingan import Lomba


class Laundry(Lomba):
    judul = ("laundry",)
    BAJU = [(1377, 486), (1611, 474), (1848, 489), (1494, 600), (1734, 600), (1965, 600)]
    TABUNG, LACI, MULAI = (597, 636), (456, 366), (797, 366)
    MOLTO = {"mewah": (2178, 294), "manis": (2178, 564), "segar": (2178, 825)}
    TUANG = 1110                                # ms sampai isi meterannya di tengah tanda PAS

    def __init__(self, mesin):
        super().__init__(mesin)
        self.tuang, self.tempat = self.TUANG, 0
        self.mulai = -1e9
        self.ulang()

    def ulang(self):
        self.salah, self.pilih, self.sejak, self.masuk = set(), None, None, False

    # ---------- baca ----------
    def baju(self, a):
        """Titik baju yang masih tergantung di keranjang."""
        hasil = []
        for x, y in self.BAJU:
            # Di atas bibir keranjang latarnya tembok merah muda yang rata.
            r = a[y - 48:y - 8, x - 34:x + 34].astype(np.int16)
            t = a[y - 48:y - 8, 1180:1200].astype(np.int16).mean((0, 1))
            if (np.abs(r - t).max(2) > 24).mean() > 0.45:
                hasil.append((x, y - 20))
        return hasil

    def pesanan(self, a):
        """"mewah", "manis", "segar", atau None."""
        area = abu(a[242:306, 1392:2050])
        nilai = max((cari_teks(area, t), n[5:9]) for n, (_, _, t) in self.m.bawaan.judul_.items() if n.startswith("molto"))
        return {"mewa": "mewah", "mani": "manis", "sega": "segar", "sege": "segar"}[nilai[1]] if nilai[0] > 0.8 else None

    @staticmethod
    def cocok(a):
        """Bingkai gelembungnya hijau: Molto yang dipilih sudah benar."""
        r, g, b = a[176:180, 1500:1900].mean((0, 1))
        return bool(g > 150 and r < 130 and b < 150)

    def siap(self, a):
        """Lacinya sudah terisi warna pelembut dan pelanggannya belum berganti: tinggal dimulai."""
        r = a[345:385, 410:505].mean((0, 1))
        return bool(r.max() - r.min() > 40) and self.cocok(a)

    @staticmethod
    def meteran(a):
        r = a[474:762, 405:438].mean(1)
        return bool((r.max(1) < 85).mean() > 0.12 or ((r[:, 1] - r[:, 0] > 40) & (r[:, 1] - r[:, 2] > 15)).sum() > 15)

    # ---------- main ----------
    def kerja(self, a):
        m = self.m
        m.status = "kerja sampingan: laundry"
        kini = m.jam.time()
        if self.siap(a):
            m.hp.ketuk(*self.MULAI)
            self.ulang()
            self.mulai = m.jam.time()
            m.jam.sleep(0.25)
            return
        if kini - self.mulai < 4 and self.pesanan(a) is None:
            m.jam.sleep(0.03)                   # masih "Siap, ditunggu wanginya!"
            return
        baju = self.baju(a)
        if baju:
            m.hp.seret_banyak([(x, y, *self.TABUNG, 130) for x, y in baju])
            self.masuk, self.sejak = True, None
            m.jam.sleep(0.2)
            return
        if self.cocok(a):
            self.menuang()
            return
        if self.pilih:                          # sudah diketuk: tunggu bingkainya berubah
            if kini - self.pilih[1] < 0.7:
                m.jam.sleep(0.04)
                return
            self.salah.add(self.pilih[0])
            self.pilih = None
        self.sejak = self.sejak or kini
        n = self.pesanan(a)
        if n in self.salah and kini - self.sejak < 1.5:
            m.jam.sleep(0.05)
            return
        if n is None or n in self.salah:
            # Kalimatnya belum dikenal: coba satu-satu, yang salah ditandai gelembung merah.
            if not self.masuk or kini - self.sejak < 1.5:
                m.jam.sleep(0.05)
                return
            m.tangkap(a, "laundry-pesanan")
            sisa = [w for w in self.MOLTO if w not in self.salah]
            if not sisa:
                self.salah = set()
                return
            n = sisa[0]
        m.hp.ketuk(*self.MOLTO[n])
        self.pilih = (n, m.jam.time())
        m.jam.sleep(0.1)

    def menuang(self):
        m = self.m
        jari = self.LACI if self.tempat == 0 or not self.pilih else self.MOLTO[self.pilih[0]]
        proses = m.hp.tahan_latar(*jari, self.tuang)
        m.jam.sleep(0.45)
        b = m._frame()
        tampak = b is not None and self.meteran(b)
        m.hp.tunggu(proses)
        m.jam.sleep(0.15)
        b = m._frame()
        if b is None or not self.kenal(b) or self.siap(b):
            return
        if tampak:
            self.tuang = self.tuang + 90 if self.tuang < 1330 else 950
            m.catat(f"laundry: takaran belum pas, dicoba {self.tuang} ms")
        else:
            self.tempat ^= 1                    # menahan laci tidak menuang: coba tahan bungkusnya
