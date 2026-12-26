"""Tampilan game sejak pembaruan akhir Desember: minigame memenuhi layar, judulnya kecil di atas.

Letak isinya sama dengan panel lama, hanya diperbesar 1,4035 kali (diukur dari Packing dan Nasi
Kotak, dua minigame yang ada rekaman lama dan barunya). Jadi gambar layar baru dikembalikan ke
letak lama sebelum dibaca, dan ketukan bot diterjemahkan ke letak baru sebelum dikirim.
"""
import numpy as np

from layar import abu, cari_teks

SKALA, GESER_X, GESER_Y = 1.4035, -486, -289
# Petunjuk yang dulu dua baris mendorong isi panel lama 22 piksel lebih ke bawah.
DUA_BARIS = {"sunlight": 22, "telusuri": 22, "angkut": 22, "kembalian": 22, "bungkus": 22, "mancing": 35, "kebun": 22}    # mancing: dari layar bidiknya
DIKENAL = ("nasi kotak", "sembako", "wipol", "masjid", "sunlight", "telusuri", "packing", "antar", "angkut",
           "rengginang", "mancing", "kembalian", "bungkus", "kebun")


def ke_baru(x, y, turun=0):
    return round(x * SKALA + GESER_X), round((y - turun) * SKALA + GESER_Y)


class Tampilan:
    def __init__(self, bawaan):
        self.b = bawaan
        self.akhir = None
        self._judul = {n: bawaan.judul_["baru " + n] for n in DIKENAL}
        x0, x1, y0, y1 = 348, 2056, 303, 996
        self._petak = slice(y0, y1), slice(x0, x1)
        self._iy = {t: np.rint((np.arange(y0, y1) - t) * SKALA + GESER_Y).astype(int).clip(0, 1079) for t in (0, 22, 35)}
        self._ix = np.rint(np.arange(x0, x1) * SKALA + GESER_X).astype(int).clip(0, 2399)

    @staticmethod
    def berkepala(a):
        """Panel judul baru terlihat terang: tombol jeda putih di atas panel biru tua."""
        garis = a[62:86, (1954, 1976)].min()
        sela = a[62:86, 1964:1967].astype(int).mean((0, 1))
        return bool(garis > 200 and sela.max() < 110 and sela[2] > sela[0])

    def _cocok(self, a, nama):
        x, y, t = self._judul[nama]
        return cari_teks(abu(a[y - 6:y + t.shape[0] + 6, x - 6:x + t.shape[1] + 6]), t)

    def nama(self, a, redup=False):
        """Nama minigame bertampilan baru, atau None. redup: juga yang tertutup kartu hasil."""
        if not redup and not self.berkepala(a):
            return None
        if self.akhir and self.akhir != "masjid" and self._cocok(a, self.akhir) > 0.8:
            return self.akhir
        # "BERSIH-BERSIH MASJID" juga awalan judul Wipol: yang judulnya lebih panjang didahulukan.
        nilai = max((self._cocok(a, n), n) for n in DIKENAL if n != "masjid")
        if nilai[0] <= 0.75:
            nilai = (self._cocok(a, "masjid"), "masjid")
        if nilai[0] <= 0.75:
            return None
        self.akhir = nilai[1]
        return nilai[1]

    def ke_lama(self, a, nama, petak=None):
        """Gambar dengan letak lama. Yang tidak dipakai modul dibiarkan hitam.

        petak: [(y0, y1, x0, x1)] kalau cuma sebagian yang perlu dibaca (menunggu ikan harus cepat).
        """
        b = np.zeros_like(a)
        iy = self._iy[DUA_BARIS.get(nama, 0)]
        if petak:
            ty, tx = self._petak[0].start, self._petak[1].start
            for y0, y1, x0, x1 in petak:
                b[y0:y1, x0:x1] = a[iy[y0 - ty:y1 - ty, None], self._ix[None, x0 - tx:x1 - tx]]
        else:
            b[self._petak] = a[iy][:, self._ix]
        x, y, t = self.b.judul_[nama]
        b[y:y + t.shape[0], x:x + t.shape[1]] = t[..., None]
        if nama == "mancing":
            b[290:299, 552:908] = a[87:96, 512:868]         # batang energi, lebarnya tidak berubah
        elif nama == "kebun":
            b[160:232, 1341:1441] = a[40:112, 1420:1520]    # angka "2/8 · Sisa Tas"
        else:
            b[160:232, 1632:1840] = a[40:112, 1689:1897]    # angka "7/14": ukurannya tidak berubah
        return b


class Jari:
    """Meneruskan semua perintah ke HP; selama `baru` berisi nama minigame, titiknya diterjemahkan dulu."""

    def __init__(self, hp):
        object.__setattr__(self, "asli", hp)
        object.__setattr__(self, "baru", None)

    def __getattr__(self, n):
        return getattr(self.asli, n)

    def __setattr__(self, n, v):
        if n == "baru":
            object.__setattr__(self, n, v)
        else:
            setattr(self.asli, n, v)

    def _t(self, x, y):
        return ke_baru(x, y, DUA_BARIS.get(self.baru, 0)) if self.baru else (x, y)

    def ketuk(self, x, y):
        return self.asli.ketuk(*self._t(x, y))

    def ketuk_banyak(self, titik, *k):
        return self.asli.ketuk_banyak([self._t(*t) for t in titik], *k)

    def tahan(self, x, y, *k):
        return self.asli.tahan(*self._t(x, y), *k)

    def tahan_latar(self, x, y, *k):
        return self.asli.tahan_latar(*self._t(x, y), *k)

    def mulai_tahan(self, x, y):
        return self.asli.mulai_tahan(*self._t(x, y))

    def geser_tahan(self, x, y):
        return self.asli.geser_tahan(*self._t(x, y))

    def lepas(self, x, y):
        return self.asli.lepas(*self._t(x, y))

    def seret(self, x0, y0, x1, y1, *k):
        return self.asli.seret(*self._t(x0, y0), *self._t(x1, y1), *k)

    def seret_banyak(self, garis, *k):
        return self.asli.seret_banyak([(*self._t(g[0], g[1]), *self._t(g[2], g[3]), *g[4:]) for g in garis], *k)

    def telusuri(self, titik, *k):
        return self.asli.telusuri([(*self._t(p[0], p[1]), *p[2:]) for p in titik], *k)
