"""Lawan Preman dan Tebak Pesanan Langganan. Dua-duanya baru ada di tampilan akhir Desember.

Koordinat di berkas ini piksel layar 2400x1080 apa adanya, tidak diterjemahkan dari panel lama.
"""
import numpy as np

from sampingan import Lomba


def warna(a, x0, y0, x1, y1):
    return a[y0:y1, x0:x1].mean((0, 1))


class Preman(Lomba):
    """TANGKIS begitu tombolnya menyala, lalu PUKUL dua kali."""
    judul = ("lawan preman",)
    TANGKIS, PUKUL = (372, 945), (2109, 945)

    def __init__(self, mesin):
        super().__init__(mesin)
        self.pukul = False

    def kenal(self, a):
        return self.m.cfg["lawan_preman"] and self.m.bawaan.ada_judul(a, "lawan preman")

    @staticmethod
    def menyala(a):
        """(tangkis, pukul): tombol yang sedang boleh ditekan."""
        t, p = warna(a, 300, 985, 480, 997), warna(a, 2060, 985, 2220, 997)
        return bool(t[2] > 200), bool(p[0] > 200)

    def kerja(self, a):
        m = self.m
        m.status = "melawan preman"
        tangkis, pukul = self.menyala(a)
        if tangkis and not pukul:               # dua-duanya menyala cuma di hitungan mundur
            m.hp.ketuk(*self.TANGKIS)
            self.pukul = False
            m.jam.sleep(0.1)
        elif pukul and not tangkis:
            # Sudah memukul dua kali tapi tombolnya masih menyala: ada yang tidak masuk, tambah satu.
            m.hp.ketuk_banyak([self.PUKUL] * (1 if self.pukul else 2), 0.12)
            self.pukul = True
            m.jam.sleep(0.25)
        else:
            self.pukul = False
            m.jam.sleep(0.02)


class Tebak(Lomba):
    """Tebak Pesanan Langganan: hafalkan barang di gelembung, lalu klik di rak."""
    judul = ("tebak",)
    KARTU = [(1242 + 185 * i, 312) for i in range(5)]
    RAK = [(x, y) for y in (624, 870) for x in (435, 810, 1179, 1542, 1914)]
    HAFAL = (957, 411)

    def __init__(self, mesin):
        super().__init__(mesin)
        self.urutan, self.sejak, self.kapan = [], None, -1e9

    def isi_kartu(self, a):
        """Tiap kartu: "lihat" (barangnya tampak), "tutup" (tanda tanya), atau "benar" (sudah diklik)."""
        hasil = []
        for x, y in self.KARTU:
            r, g, b = warna(a, x - 40, y - 76, x + 40, y - 70)
            if min(r, g, b) > 247:              # putih gelembung: kartunya memang cuma segini
                break
            hasil.append("benar" if g > r + 6 else "lihat" if r > 232 else "tutup")
        return hasil

    def cari(self, a, n):
        """[(beda, rak ke-)] barang kartu ke-n, paling mirip dulu."""
        x, y = self.KARTU[n]
        k = a[y - 66:y + 66, x - 74:x + 74].astype(np.float32)
        beda = np.abs(k - warna(a, x - 40, y - 76, x + 40, y - 70)).max(2) > 38
        ys, xs = np.flatnonzero(beda.sum(1) > 3), np.flatnonzero(beda.sum(0) > 3)
        if len(ys) < 20 or len(xs) < 12:
            return []
        k, beda = k[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1], beda[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]
        nilai = sorted((self._beda(a, k, beda, i, 8, (1.26,)), i) for i in range(len(self.RAK)))
        if nilai[1][0] - nilai[0][0] < 14:      # mirip-mirip: periksa calon teratas lebih teliti
            nilai = sorted((self._beda(a, k, beda, i, 4, (1.23, 1.29)), i) for _, i in nilai[:4])
        return nilai

    def _beda(self, a, k, beda, i, p, skala):
        """Beda warna terkecil barang `k` dengan isi rak ke-i. p: pengecilan gambarnya."""
        x, y = self.RAK[i]
        r = a[y - 118:y + 118:p, x - 122:x + 122:p].astype(np.float32)
        terbaik = 999.0
        for s in skala:                         # gambar di rak lebih besar daripada di kartu
            iy = (np.arange(int(k.shape[0] * s / p)) * p / s).astype(int)
            ix = (np.arange(int(k.shape[1] * s / p)) * p / s).astype(int)
            q, t = k[iy][:, ix], beda[iy][:, ix]
            h, w = t.shape
            if h <= r.shape[0] and w <= r.shape[1]:
                v = np.lib.stride_tricks.sliding_window_view(r, (h, w), axis=(0, 1))[:, :, :, t]
                terbaik = min(terbaik, float(np.minimum(np.abs(v - q[t].T).mean(2), 90).mean(2).min()))
        return terbaik

    def kerja(self, a):
        m = self.m
        m.status = "minigame tebak pesanan"
        kartu, kini = self.isi_kartu(a), m.jam.time()
        if not kartu:
            m.jam.sleep(0.05)
        elif all(k == "lihat" for k in kartu):
            self.sejak = self.sejak or kini
            hasil = [self.cari(a, n) for n in range(len(kartu))]
            yakin = all(h and h[0][0] < 50 and h[1][0] - h[0][0] > 6 for h in hasil) and \
                len({h[0][1] for h in hasil}) == len(hasil)
            if not yakin and kini - self.sejak < 2:     # "Betul semua!" atau koinnya masih menutupi rak
                if all(hasil):
                    self.urutan = [h[0][1] for h in hasil]
                m.jam.sleep(0.05)
                return
            if not all(hasil):
                m.jam.sleep(0.05)
                return
            if not yakin:
                m.tangkap(a, "tebak-ragu")
            self.urutan = [h[0][1] for h in hasil]
            m.hp.ketuk(*self.HAFAL)
            self.kapan = -1e9
            m.jam.sleep(0.12)
        elif "lihat" not in kartu:
            self.sejak = None
            sisa = [i for i, k in zip(self.urutan, kartu) if k != "benar"]
            if len(self.urutan) != len(kartu):
                m.status = "tebak pesanan: daftarnya tidak sempat dilihat bot, kamu yang klik"
                m.jam.sleep(0.2)
            elif sisa and kini - self.kapan > 0.6:
                m.hp.ketuk_banyak([self.RAK[i] for i in sisa], 0.1)
                self.kapan = m.jam.time()
            else:
                m.jam.sleep(0.04)
        else:
            m.jam.sleep(0.04)
