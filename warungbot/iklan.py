"""Menutup iklan yang dibuka pemain sendiri: tunggu habis, pencet X asli, balik dari Play Store.

Bot tidak pernah memulai iklan, dan tidak mengetuk isi iklan ("Instal" dan sejenisnya).

Ciri dari rekaman (piksel 2400x1080):
- garis biru di tepi bawah memanjang dari kiri; penuh = waktunya habis
- X asli selalu putih, lebar 33 piksel, sekitar (2227, 108), muncul saat garis penuh
  atau kira-kira 5 detik sesudahnya
- tanda skip (segitiga + garis), dengan atau tanpa tulisan "Buka toko", muncul di tengah iklan
  setinggi X asli, di kiri atau kanan; sesudah dipencet baru X-nya menyusul
- X palsu adalah gambar di dalam iklan: sudah ada dari awal, lebih kecil atau hitam
"""
import re

import numpy as np

TOKO = "com.android.vending"
KELAS_IKLAN = re.compile(r"\.ads\.|AdActivity|AdUnit|applovin|ironsource|bytedance|vungle|mbridge|chartboost", re.I)
TEMPAT = ((2200, 88, 2250, 130), (150, 88, 200, 130))   # tempat X asli dan tanda skip: kanan, kiri
MAKS_KEMBALI = 3                        # per kunjungan ke Play Store
MAKS_TOKO = 3                           # kunjungan per iklan; lebih dari itu berarti pemain sendiri yang buka

_LENGAN = [(s * d, d) for d in range(-13, 14, 2) for s in (1, -1)]
_SELA = [(dx, dy) for r in (9, 13, 16) for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r))]
_LUAR = [(sx * 21, sy * 21) for sx in (1, -1) for sy in (1, -1)]
_X = (_LENGAN, _SELA + _LUAR)
# Titik dihitung dari tengah tanda; segitiga mulai 13 piksel di kiri, garisnya 12 piksel di kanan.
_SKIP = ([(-10, y) for y in (-7, -3, 0, 3, 7)] + [(-5, y) for y in (-3, 0, 3)] + [(0, 0)] +
         [(12, y) for y in range(-11, 12, 3)],
         [(7, y) for y in (-10, -5, 0, 5, 10)] + [(-1, -9), (-1, 9), (4, -8), (4, 8), (-17, 0), (-17, -6),
                                                 (-17, 6), (17, 0), (17, -8), (17, 8), (12, -17), (12, 17)])
_TEPI = 21


def di_tempat(x, y):
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in TEMPAT)


def garis_biru(a):
    """Panjang garis waktu di tepi bawah, 0..1, atau None kalau tidak ada."""
    b = a[-5].astype(np.int16)
    biru = (b[:, 0] < 45) & (np.abs(b[:, 1] - 146) < 22) & (b[:, 2] > 205)
    if not biru[:6].all():
        return None
    putus = np.flatnonzero(~biru)
    return 1.0 if not len(putus) else putus[0] / len(biru)


def cari_x(a):
    return _cari(a, *_X)


def cari_skip(a):
    return [t for t in _cari(a, *_SKIP) if di_tempat(*t)]


def _cari(a, isi, luar):
    """Tengah semua tanda putih di pojok kiri dan kanan atas: titik `isi` terang, titik `luar` redup."""
    hasil = []
    lebar = a.shape[1]
    for x0, x1 in ((0, 420), (lebar - 420, lebar)):
        g = a[:260, x0:x1]
        g = np.pad(g.min(2), _TEPI, mode="edge").astype(np.int16)
        t, l = g.shape[0] - 2 * _TEPI, g.shape[1] - 2 * _TEPI

        def geser(dx, dy):
            return g[_TEPI + dy:_TEPI + dy + t, _TEPI + dx:_TEPI + dx + l]
        redup = np.min([geser(*p) for p in isi], 0)
        sela = np.max([geser(*p) for p in luar], 0)
        nilai = redup - sela
        nilai[redup < 190] = -1
        while True:
            y, x = np.unravel_index(nilai.argmax(), nilai.shape)
            if nilai[y, x] < 22:
                break
            hasil.append((int(x) + x0, int(y)))
            nilai[max(0, y - 20):y + 20, max(0, x - 20):x + 20] = -1
    return hasil


class Iklan:
    def __init__(self, m):
        self.m = m
        self.utama = None                   # activity game yang biasa, dipelajari saat main
        self._tutup()

    def _tutup(self):
        self.aktif = False
        self.garis_lihat = 0

    def _mulai(self):
        kini = self.m.jam.time()
        self.aktif = True
        self.awal = kini
        self.skip = {}                      # letak tanda skip -> [pertama terlihat, terakhir, dipencet]
        self.acuan = kini                   # terakhir kali iklan masih menghitung waktu
        self.sejak = {}                     # letak X -> kapan pertama terlihat
        self.pencet = {}
        self.toko = self.kembali = 0
        self.di_toko = False
        self.lapor = False
        self.sabar = 45                     # iklan tanpa garis waktu: tidak tahu kapan habisnya
        self.akhir = kini
        self.m.catat("iklan terbuka, ditunggu sampai X aslinya muncul")

    def _jenis(self, depan):
        if depan is None:
            return None
        paket, kelas = depan
        if paket == TOKO:
            return "toko"
        if paket != self.m.cfg["paket"]:
            return "lain"
        if kelas == self.utama:
            return "game"
        if KELAS_IKLAN.search(kelas):
            return "iklan"
        return "iklan" if self.utama else None

    def kenal_game(self):
        """Dipanggil saat layar game dikenali: activity yang sedang tampil adalah game."""
        if self.utama:
            return
        d = self.m.hp.depan(segar=True)     # yang lama bisa saja masih milik iklan yang baru ditutup
        if d and d[0] == self.m.cfg["paket"] and not KELAS_IKLAN.search(d[1]):
            self.utama = d[1]

    def lihat(self, a):
        """Cadangan kalau Android tidak memberi tahu jenis layarnya: dua kali ada garis biru = iklan."""
        if not self.m.cfg["iklan_tutup"] or self._jenis(self.m.hp.depan()) == "game":
            return False
        self.garis_lihat = self.garis_lihat + 1 if garis_biru(a) is not None else 0
        if self.garis_lihat >= 2:
            self._mulai()
        return self.garis_lihat > 0

    def langkah(self):
        """True kalau iklan sedang diurus, jadi modul lain tidak boleh mengetuk apa pun."""
        m = self.m
        if not m.cfg["iklan_tutup"]:
            return False
        depan = m.hp.depan(segar=self.aktif)
        jenis = self._jenis(depan)
        if not self.aktif:
            if jenis != "iklan":
                return False
            self._mulai()
        kini = m.jam.time()
        if jenis == "iklan" and kini - self.akhir > 180:
            self.utama = depan[1]           # tiga menit tanpa tanda iklan: ini layar game
            jenis = "game"
        if jenis == "game" or jenis == "lain" or kini - self.akhir > 180:
            m.catat("iklan selesai" if jenis == "game" else "iklan ditinggal")
            self._tutup()
            return False
        if jenis == "toko":
            self._dari_toko()
            return True
        if self.di_toko:
            self.di_toko, self.acuan = False, kini
        a = m.hp.layar()
        garis = garis_biru(a)
        if jenis is None and garis is None and kini - self.akhir > 40:
            self._tutup()                   # tidak ada tanda iklan lagi
            return False
        if garis is not None or jenis == "iklan" and KELAS_IKLAN.search(depan[1]):
            self.akhir = kini
        self._urus(a, garis)
        return True

    def _dari_toko(self):
        m = self.m
        if not self.di_toko:
            self.di_toko, self.kembali = True, 0
            self.toko += 1
            m.jam.sleep(1.2)                # biar halamannya selesai terbuka
            return
        if self.toko > MAKS_TOKO or self.kembali >= MAKS_KEMBALI:
            m.status = "Play Store terbuka, bot diam"
            m.jam.sleep(1.0)
            return
        self.kembali += 1
        m.status = "balik dari Play Store"
        m.catat("Play Store kebuka dari iklan, pencet kembali")
        m.hp.kembali()
        m.jam.sleep(1.2)

    def _lewati(self, a, berjalan):
        """Pencet tanda skip. True kalau dipencet."""
        m, kini = self.m, self.m.jam.time()
        for x, y in cari_skip(a):
            k = next((k for k in self.skip if abs(k[0] - x) < 12 and abs(k[1] - y) < 12), None)
            if k is None or kini - self.skip[k][1] > 4:
                k = k or (x, y)
                self.skip[k] = [kini, kini, 0]
            s = self.skip[k]
            s[1] = kini
            # Yang ada dari detik pertama bisa cuma gambar iklan, kecuali garis waktunya memang sudah habis.
            baru = s[0] - self.awal >= 4 or not berjalan and kini - self.awal > 15
            if not baru or kini - s[0] < 0.6 or s[2] >= 3:
                continue
            s[2] += 1
            self.acuan, self.lapor, self.sabar = kini, False, 12
            m.catat(f"pencet skip iklan di {x},{y}")
            m.hp.ketuk(x, y)
            m.jam.sleep(1.2)
            return True
        return False

    def _urus(self, a, garis):
        m, kini = self.m, self.m.jam.time()
        berjalan = garis is not None and garis < 0.993
        if berjalan:
            self.acuan, self.lapor, self.sabar = kini, False, 12
        if self._lewati(a, berjalan):
            return
        tanda = cari_x(a)
        self.sejak = {k: w for k, w in self.sejak.items()
                      if any(abs(k[0] - x) < 12 and abs(k[1] - y) < 12 for x, y in tanda)}
        m.status = "iklan jalan" if berjalan else "iklan: menunggu X asli"
        for x, y in tanda:
            k = next((k for k in self.sejak if abs(k[0] - x) < 12 and abs(k[1] - y) < 12), None)
            if k is None:
                k = (x, y)
                self.sejak[k] = kini
            if berjalan:
                self.sejak[k] = 0.0         # ada selagi waktu masih jalan: gambar iklan
                continue
            pasti = di_tempat(x, y)
            # Di tempat lain X harus muncul belakangan, bukan bareng gambar penutup iklan.
            if not pasti and (self.sejak[k] - self.acuan < 3 or kini - self.sejak[k] < 1):
                continue
            n = self.pencet.get(k, 0)
            if n >= 3:
                continue
            self.pencet[k] = n + 1
            m.catat(f"pencet X iklan di {x},{y}")
            m.hp.ketuk(x, y)
            m.jam.sleep(1.2)
            return
        if not berjalan and kini - self.acuan > self.sabar and not self.lapor:
            self.lapor = True
            m.catat("iklan belum ada X atau skip yang dikenal, tutup sendiri dulu", True)
            if a.shape[0] < a.shape[1]:
                m.tangkap(a, "iklan-tanpa-x")
        m.jam.sleep(0.4)
