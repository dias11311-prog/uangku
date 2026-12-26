"""Kerja sampingan (nasi kotak, sembako, gosok sajadah, pel Wipol, kebun buah), upah, dan energi.

Koordinat di berkas ini piksel layar 2400x1080. Bot tidak pernah memulai iklan atau mengetuk isinya.
"""
import json
import os

import numpy as np

import noda
from baca import kotak, mirip, potongan, ubah_ukuran

iris = lambda a, x0, y0, x1, y1: a[y0:y1, x0:x1].astype(np.int16)


class Lomba:
    """Dasar minigame berbatas waktu yang judulnya di pojok kiri atas panel."""
    judul = ()

    def __init__(self, mesin):
        self.m = mesin

    @property
    def nama(self):
        return self.judul[0]

    def kenal(self, a):
        if not self.m.cfg["sampingan"]:
            return False
        return any(self.m.bawaan.ada_judul(a, j) for j in self.judul)

    def skor(self, a):
        """'7/15' -> (7, 15), None kalau angkanya sedang beranimasi."""
        r = iris(a, 1632, 160, 1840, 232)
        s = self.m.bawaan.angka((r[..., 0] > 200) & (r[..., 1] > 160) & (r[..., 2] < 150))
        ada, _, minta = s.partition("/")
        return (int(ada), int(minta)) if ada.isdigit() and minta.isdigit() else None

    def cukup(self, a):
        """Target sudah dikali sekian? Bonus tip penuh didapat di 2x."""
        s = self.skor(a)
        if s and s[1] >= 5 and s[1] * self.m.cfg["sampingan_kelipatan"] <= s[0] < 200:
            self.m.status = f"{self.nama}: {s[0]}/{s[1]}, bonus sudah didapat"
            self.m.jam.sleep(0.4)
            return True
        return False


class Pilih(Lomba):
    """Klik tulisan di kanan yang sama dengan kartu di kiri."""
    judul = ("nasi kotak", "sembako")
    BARIS = (408, 560, 712, 864)
    KANAN = 1930                            # batas kanan tulisan di tombol

    def __init__(self, mesin):
        super().__init__(mesin)
        self.akhir, self.kapan = None, 0.0
        self.ragu = None                    # (tanda soal, sejak) selagi jawabannya belum yakin

    def soal(self, a):
        """Masker tulisan di kartu kiri, None kalau kartunya belum berhenti."""
        # Kartu sembako di tampilan baru lebih tinggi.
        y0, y1 = (528, 594) if self.m.hp.baru == "sembako" else (600, 700)
        # Kartu sedang meluncur masuk: tepi kanannya belum di tempatnya.
        r = iris(a, 640, y0, 1090, y1)
        krem = (r.min(2) > 200).mean(0) > 0.5
        x = np.where(krem)[0]
        if not len(x) or min(abs(x[-1] + 640 - t) for t in (1019, 1079)) > 8:
            return None
        coklat = (r[..., 0] > 95) & (r[..., 0] < 190) & (r[..., 0] - r[..., 2] > 55) & (r[..., 1] < 130)
        coklat[:, max(0, x[-1] - 8):] = False     # di luar kartu: rumput dan pagar
        # Sembako punya foto di kiri nama.
        return kotak(coklat[:, 155:] if x[-1] + 640 > 1050 else coklat)

    def baca(self, a):
        """(baris yang paling cocok, tanda soal, yakin) atau None kalau kartunya belum berhenti."""
        k = self.soal(a)
        if k is None:
            return None
        nilai, tulisan = [], []
        for i, y in enumerate(self.BARIS):
            l = kotak(iris(a, 1480, y - 27, self.KANAN, y + 27).max(2) < 125)
            if l is None:
                return None
            w = max(6, round(24 * k.shape[1] / k.shape[0]))
            l24 = ubah_ukuran(l, 24, w)
            tulisan.append(l24)
            beda = abs(np.log(k.shape[1] * l.shape[0] / k.shape[0] / l.shape[1]))
            nilai.append((mirip(ubah_ukuran(k, 24, w), l24) - beda, i))
        nilai.sort(reverse=True)
        return nilai[0][1], np.concatenate([ubah_ukuran(k, 24, 60).ravel()] + [ubah_ukuran(t, 24, 60).ravel() for t in tulisan]), \
            nilai[0][0] >= 0.55 and nilai[0][0] - nilai[1][0] >= 0.15

    def berganti(self, a):
        """True kalau pasti sudah soal baru walaupun tulisannya sama."""
        return False

    def kerja(self, a):
        m = self.m
        m.status = "kerja sampingan: " + next((j for j in self.judul if m.bawaan.ada_judul(a, j)), "")
        if self.cukup(a):
            return
        h = self.baca(a)
        if h is None:
            m.jam.sleep(0.02)
            return
        kini = m.jam.time()
        # Soal yang sama masih terlihat sesaat setelah diketuk: jangan ketuk dua kali.
        if self.akhir is not None and kini - self.kapan < 1.0 and mirip(self.akhir, h[1]) > 0.93 and not self.berganti(a):
            m.jam.sleep(0.02)
            return
        if not h[2]:
            # Tulisannya kurang jelas: baca lagi sebentar, lalu pilih yang paling mirip daripada diam.
            if self.ragu is None or mirip(self.ragu[0], h[1]) < 0.93:
                self.ragu = (h[1], kini)
            if kini - self.ragu[1] < 1.2:
                m.jam.sleep(0.05)
                return
            m.catat("tulisannya kurang jelas, dipilih yang paling mirip")
            m.tangkap(a, "pilih-ragu")
        self.ragu, self.nilai = None, self.skor(a)
        m.hp.ketuk(1720, self.BARIS[h[0]])
        self.akhir, self.kapan = h[1], m.jam.time()


class Antar(Pilih):
    """Antar Pesanan Kang Asep: nama di label kresek, klik rumah yang namanya sama."""
    judul = ("antar",)
    KANAN = 1812                            # sesudah ini foto orangnya

    def soal(self, a):
        naik = 80 if self.m.hp.baru else 0      # di tampilan baru kresek dan labelnya lebih tinggi
        # Label kuning harus sudah berhenti di tempatnya.
        r = iris(a, 560, 432 - naik, 1100, 446 - naik)
        x = np.where(((r[..., 0] > 225) & (r[..., 1] > 180) & (r[..., 2] < 150)).mean(0) > 0.5)[0]
        if not len(x) or abs(x[0] + 560 - 639) > 10 or abs(x[-1] + 560 - 1010) > 10:
            return None
        r = iris(a, 650, 478 - naik, 1000, 524 - naik)        # di bawah tulisan "UNTUK:"
        return kotak((r[..., 0] < 195) & (r[..., 2] < 90))

    def berganti(self, a):
        s = self.skor(a)
        # Cuma kalau naik: selagi beranimasi angkanya bisa salah terbaca, dan salah klik mengurangi nilai.
        return s is not None and self.nilai is not None and 0 < s[0] - self.nilai[0] <= 2


class Gosok(Lomba):
    judul = ("masjid",)
    PARKIR = (1200, 945)

    def __init__(self, mesin):
        super().__init__(mesin)
        self.berkas = os.path.join(mesin.folder, "gosok.json")
        try:
            with open(self.berkas) as f:
                self.kali = min(6, max(2, int(json.load(f))))
        except (OSError, ValueError, TypeError):
            self.kali = 3
        self.akhir = (0, 0.0)

    def kenal(self, a):
        # "BERSIH-BERSIH MASJID" juga awalan judul minigame Wipol.
        return super().kenal(a) and not self.m.bawaan.ada_judul(a, "wipol")

    @staticmethod
    def noda(a):
        """Titik tengah tiap noda di sajadah, dari kiri ke kanan. None kalau sajadahnya belum pas."""
        r = iris(a, 700, 408, 1704, 868)[::4, ::4].astype(np.float32)
        sisi = iris(a, 640, 500, 668, 800).mean((0, 1)), iris(a, 1740, 500, 1770, 800).mean((0, 1))
        if any(s.min() < 130 for s in sisi):
            return None                     # lantai belum kelihatan di kiri-kanannya: masih meluncur
        # Warna sajadahnya macam-macam. Nodanya selalu coklat, jadi yang dicari coklat gelap yang
        # rona warnanya lain dari sajadah; bayangan dan sinar jendela tidak mengubah rona.
        rona = r / (r.sum(2, keepdims=True) + 1)
        dasar = np.median(rona.reshape(-1, 3), 0)
        beda = np.abs(rona - dasar).sum(2)
        coklat = (r[..., 0] > r[..., 1] + 6) & (r[..., 1] > r[..., 2] + 4) & (r[..., 1] > r[..., 0] * 0.5)
        m = coklat & (beda > 0.09) & (r.max(2) < 135)
        # Buang garis tipis: yang dihitung hanya bidang penuh.
        p = np.pad(m, 2).astype(np.int32).cumsum(0).cumsum(1)
        isi = p[4:, 4:] - p[:-4, 4:] - p[4:, :-4] + p[:-4, :-4]
        m = m & (np.pad(isi, ((0, 1), (0, 1)))[:m.shape[0], :m.shape[1]] >= 12)
        hasil = []
        for x, y, b in potongan(m):
            if b.sum() >= 60:
                ys, xs = np.nonzero(b)
                # Dua noda yang menempel: gosok dua titik.
                n = 2 if b.shape[1] > 40 or b.shape[0] > 40 else 1
                urut = np.argsort(xs if b.shape[1] >= b.shape[0] else ys)
                for g in np.array_split(urut, n):
                    hasil.append((int(700 + 4 * (x + xs[g].mean())), int(408 + 4 * (y + ys[g].mean()))))
        return sorted(hasil)

    def kerja(self, a):
        m = self.m
        m.status = "kerja sampingan: gosok sajadah"
        if self.cukup(a):
            return
        n = self.noda(a)
        if not n:
            m.jam.sleep(0.03)
            return
        # Banyaknya gosokan menyesuaikan: masih ada sisa = tambah.
        kini = m.jam.time()
        if kini - self.akhir[1] < 1.2 and self.akhir[0]:
            if len(n) >= self.akhir[0] and self.kali < 6:
                self.kali += 1
                with open(self.berkas, "w") as f:
                    json.dump(self.kali, f)
        garis = []
        for x, y in n[:6]:
            for i in range(self.kali):
                d = 62 if i % 2 == 0 else -62
                dy = (-18, 18, 0)[i % 3]
                garis.append((x - d, y + dy, x + d, y - dy, 90))
        garis.append((*garis[-1][2:4], *self.PARKIR, 40))   # sikat jangan menutupi noda
        m.hp.seret_banyak(garis)
        self.akhir = (len(n), m.jam.time())


class Pel(Lomba):
    judul = ("wipol",)
    LAJU = 125                       # piksel meteran per detik

    def __init__(self, mesin):
        super().__init__(mesin)
        self.putaran = 0

    @staticmethod
    def meter(a):
        """Titik tengah zona hijau meteran Wipol, None kalau meterannya sudah hilang."""
        r = iris(a, 440, 600, 466, 826).mean(1)
        gelap = r.max(1) < 75
        g = np.where((r[:, 1] - r[:, 0] > 45) & (r[:, 1] > 90))[0]
        if gelap.mean() < 0.4 or len(g) < 20:
            return None
        return 600 + (g[0] + g[-1]) / 2

    def kerja(self, a):
        m = self.m
        m.status = "kerja sampingan: pel Wipol"
        t = self.meter(a)
        if t is not None:
            self.putaran = 0
            m.hp.tahan(560, 620, round((818 - t) / self.LAJU * 1000))
            m.jam.sleep(0.25)
            return
        # Kepala pel lebar mendatar, jadi sapuan tegak lurus menutup lantai paling cepat.
        geser = (0, 75, 38, 110)[self.putaran % 4]
        garis, bawah = [], False
        for x in range(790 + geser, 1960, 150):
            garis.append((x, 940, x, 345, 200) if bawah else (x, 345, x, 940, 200))
            bawah = not bawah
        if self.putaran % 2:
            garis += [(730, y, 1950, y, 260) for y in (365, 640, 930)]
        m.hp.seret_banyak(garis[:len(garis) // 2])
        b = m._frame()
        if b is not None and self.kenal(b):
            m.hp.seret_banyak(garis[len(garis) // 2:])
        self.putaran += 1


class Cuci(Pel):
    """Cuci piring Sunlight: isi spons, lalu usap semua yang melambung di atas bak cuci."""
    judul = ("sunlight",)

    def kerja(self, a):
        m = self.m
        m.status = "kerja sampingan: cuci piring"
        t = self.meter(a)
        if t is not None:
            m.hp.tahan(560, 620, round((838 - t) / self.LAJU * 1000))
            m.jam.sleep(0.25)
            return
        if self.cukup(a):
            return
        # Piringnya terlalu cepat untuk dibidik satu-satu, jadi seluruh jalurnya disapu.
        d = (0, 45)[self.putaran % 2]
        m.hp.seret_banyak([(800, 800 - d, 1700, 590 - d, 170), (1700, 720 - d, 800, 560 - d, 170),
                           (800, 690 - d, 1700, 800 - d, 170)])
        self.putaran += 1


class Noda(Lomba):
    """Telusuri Noda Baju Ucup: tuang Rinso sekali, lalu usap jejak noda dalam satu tarikan."""
    judul = ("telusuri",)

    def __init__(self, mesin):
        super().__init__(mesin)
        self.terlihat, self.gagal = -1e9, 0

    def kerja(self, a):
        m = self.m
        m.status = "kerja sampingan: telusuri noda"
        if self.cukup(a):
            self.terlihat = m.jam.time()
            return
        kini = m.jam.time()
        s = self.skor(a)
        if kini - self.terlihat > 15 or self.gagal >= 4:
            m.hp.seret(570, 615, 1010, 620, 450)    # Rinso ke baju
            self.gagal, self.nilai = 0, None
            m.jam.sleep(0.8)
            self.terlihat = m.jam.time()
            return
        self.terlihat = kini
        r = noda.rute(a)
        if not r:
            m.jam.sleep(0.05)
            return
        if s and s == self.nilai:
            self.gagal += 1
        elif s:
            self.gagal, self.nilai = 0, s
        m.hp.telusuri(r)
        m.jam.sleep(0.15)


class Packing(Lomba):
    """Packing Pesanan Mba Giska: pilih kardus yang pas dengan ukuran barangnya.

    Bayangan di bawah barang cuma punya tiga lebar, satu untuk tiap kardus.
    """
    judul = ("packing",)
    BARIS = (432, 634, 836)                 # tombol KECIL, SEDANG, BESAR
    TENGAH, LEBAR, BAWAH = 825, (147, 228, 321), (735, 788, 828)

    def __init__(self, mesin):
        super().__init__(mesin)
        self.nilai, self.kapan, self.buntu = None, -1e9, 0.0

    @staticmethod
    def ukuran_baru(a):
        """Seperti ukuran(), untuk gambar kayu tampilan akhir Desember."""
        # Papan nama harus sudah berhenti di tempatnya.
        r = iris(a, 600, 842, 1100, 852)
        x = np.flatnonzero((np.abs(r - np.array((41, 55, 80))).max(2) < 30).mean(0) > 0.6)
        if len(x) < 200 or abs(x[0] + 600 - 671) > 8 or abs(x[-1] + 600 - 985) > 8:
            return None
        g = iris(a, 560, 798, 1090, 814).astype(np.float32).mean(2)
        n = g / ((g[:, 5:25].mean(1) + g[:, -25:-5].mean(1))[:, None] / 2 + 1)
        lebar = []
        for b in n:
            x = np.flatnonzero(b < 0.86)
            if len(x) > 10 and abs(560 + (x[0] + x[-1]) / 2 - 841) <= 15:
                lebar.append(x[-1] - x[0])
        if len(lebar) < 8:
            return None
        w = float(np.median(lebar))
        return 0 if 100 < w < 192 else 1 if 192 <= w < 290 else 2 if 290 <= w < 400 else None

    @classmethod
    def ukuran(cls, a):
        """0/1/2 = kecil/sedang/besar. None kalau barangnya belum berhenti di tengah."""
        r = iris(a, 600, 690, 1050, 836)[::2].astype(np.float32)
        g = r.mean(2)
        latar = (g[:, 12:36].mean(1) + g[:, -36:-12].mean(1))[:, None] / 2
        n, hangat = g / (latar + 1), r[..., 0] - r[..., 2]
        m = (n > 0.70) & (n < 0.81) & (hangat > 20) & (hangat < 55)
        terbaik, bawah = (0, 0), None
        for n, b in enumerate(m):
            x = np.where(b)[0]
            if len(x) >= 24:
                lebar, tengah = int(x[-1] - x[0]) + 1, 600 + int(x[0] + x[-1]) // 2
                terbaik = max(terbaik, (lebar, tengah))
                if abs(tengah - cls.TENGAH) <= 15:
                    bawah = 690 + 2 * n
        lebar, tengah = terbaik
        if abs(tengah - cls.TENGAH) > 15:
            return None
        i = min(range(3), key=lambda i: abs(cls.LEBAR[i] - lebar))
        if abs(cls.LEBAR[i] - lebar) <= 24:
            return i
        # Barang lebar menutupi sisi bayangannya: pakai tepi bawahnya, makin besar makin rendah.
        return next((i for i, y in enumerate(cls.BAWAH) if bawah is not None and abs(bawah - y) <= 14), None)

    def kerja(self, a):
        m = self.m
        m.status = "kerja sampingan: packing pesanan"
        if self.cukup(a):
            return
        i, s = (self.ukuran_baru if m.hp.baru else self.ukuran)(a), self.skor(a)
        if i is None:
            self.kapan = -1e9               # barang lama sudah pergi
            self.buntu = self.buntu or m.jam.time()
            if m.jam.time() - self.buntu > 1.5:
                m.tangkap(a, "packing-tak-terbaca")
            m.jam.sleep(0.02)
            return
        self.buntu = 0.0
        # Barang yang sama masih kelihatan sesaat setelah diketuk: tunggu angkanya berubah.
        if m.jam.time() - self.kapan < 1.0 and (s is None or s == self.nilai):
            m.jam.sleep(0.02)
            return
        m.hp.ketuk(1650, self.BARIS[i])
        self.nilai, self.kapan = s, m.jam.time()


class Rengginang(Lomba):
    """Bikin Rengginang Nenek Sumi: mentah ke wajan, yang matang ke tampah, yang gosong ke ember.

    Dari rekaman: di wajan warnanya menua pelan-pelan dan matang setelah sekitar 3 detik. Yang diangkat
    terlalu cepat ditolak tampah dan balik ke wajan. Tampah penuh dikosongkan game sendiri.
    """
    judul = ("rengginang",)
    PIRING = ((679, 484), (829, 484), (679, 595), (831, 596))
    WAJAN = ((1057, 731), (1176, 737))
    TAMPAH = ((1476, 509), (1645, 515), (1392, 635), (1560, 635), (1729, 635), (1476, 756), (1645, 756))
    EMBER = (542, 804)
    HIJAU_MATANG = 139                      # yang ditolak tampah 151, yang diterima 136 ke bawah
    TAHAN_MS = 260

    def __init__(self, mesin):
        super().__init__(mesin)
        self.tunda = {}                     # tempat asal -> jangan disentuh sebelum waktu ini

    @staticmethod
    def isi(a, x, y, wajan=False):
        """mentah / kuning / matang / gosong, atau None kalau kosong dan sedang bergerak."""
        r = iris(a, x - 30, y - 30, x + 30, y + 30)
        (m, h, b), kasar = r.mean((0, 1)), r.mean(2).std()
        if kasar < 13:
            return None                     # piring biru atau minyak yang polos
        if m < 110:
            return "gosong" if m < 95 and b < 60 else None
        if wajan:
            return "matang" if h <= Rengginang.HIJAU_MATANG and m > h + 45 else "digoreng"
        if m > 190 and h > 180 and b > 150:
            return "mentah"
        return "kuning" if m > 200 and 140 < h < 180 and b < 110 else None

    def kosong(self, a):
        """Lubang tampah yang masih kosong."""
        return [(x, y) for x, y in self.TAMPAH if iris(a, x - 30, y - 30, x + 30, y + 30)[..., 0].mean() < 205]

    def rencana(self, a):
        """Gerakan yang bisa dilakukan sekarang, yang langsung bernilai dulu: [(asal, tujuan)]."""
        w = [self.isi(a, *p, True) for p in self.WAJAN]
        p = [self.isi(a, *q) for q in self.PIRING]
        lubang = self.kosong(a) or [self.TAMPAH[3]]
        gerak = [(q, "tampah") for q, i in zip(self.WAJAN, w) if i == "matang"]
        gerak += [(q, "tampah") for q, i in zip(self.PIRING, p) if i == "kuning"]
        gerak += [(q, self.EMBER) for q, i in zip(self.WAJAN + self.PIRING, w + p) if i == "gosong"]
        # Wajan diisi begitu ada tempat, sebelum yang lain: menggorengnya yang paling lama.
        isi = [(q, t) for q, t in zip([q for q, i in zip(self.PIRING, p) if i == "mentah"],
                                      [q for q, i in zip(self.WAJAN, w) if i is None])]
        hasil = []
        for q, t in isi + gerak:
            if t == "tampah":
                if not lubang:
                    continue
                t = lubang.pop(0)
            hasil.append((q, t))
        return hasil

    def kerja(self, a):
        m = self.m
        m.status = "kerja sampingan: bikin rengginang"
        if self.cukup(a):
            return
        kini = m.jam.time()
        gerak = [g for g in self.rencana(a) if self.tunda.get(g[0], 0) <= kini
                 and self.tunda.get(g[1], 0) <= kini][:3]
        if not gerak:
            m.jam.sleep(0.03)
            return
        m.hp.seret_banyak([(*q, *t, self.TAHAN_MS) for q, t in gerak])
        for q, t in gerak:                  # isinya baru berganti setelah barangnya mendarat
            self.tunda[q] = self.tunda[t] = m.jam.time() + 0.35


class Kebun(Lomba):
    judul = ("kebun",)
    POHON = ((615, 430, 210, 960), (1006, 470, 180, 960), (1394, 470, 180, 960), (1812, 470, 170, 960))
    DAUN = {1: (1006, 595, 162, 142), 2: (1396, 602, 180, 140), 3: (1786, 594, 158, 157)}   # tengah dan jari-jari
    KERANJANG = (1200, 925)

    def __init__(self, mesin):
        super().__init__(mesin)
        self.gagal, self.coba, self.kosong = set(), None, 0.0
        self.sia = 0                        # petikan beruntun yang tidak masuk keranjang

    @staticmethod
    def matang(a):
        """Pohon yang tulisannya kuning ("4/8 matang")."""
        hasil = []
        for i, (x, _, _, y) in enumerate(Kebun.POHON):
            r = iris(a, x - 85, y - 14, x + 85, y + 18)
            if ((r[..., 0] > 200) & (r[..., 1] > 150) & (r[..., 2] < 120)).sum() > 150:
                hasil.append(i)
        return hasil

    @staticmethod
    def buah(a, pohon):
        """Titik buah di satu pohon, yang paling besar dan cerah dulu."""
        x, _, l, _ = Kebun.POHON[pohon]
        y0, y1 = (400, 560) if pohon == 0 else (430, 760)
        r = iris(a, x - l, y0, x + l, y1)[::2, ::2]
        m = (r[..., 0] > r[..., 1] + 22) & (r.max(2) > 95)
        if pohon == 0:                      # kelapa matang jingga; batang pohon coklat dibuang
            m &= (r[..., 0] - r[..., 2] > 95) & (r[..., 0] > 170)
        hasil = []
        for bx, by, b in potongan(m):
            if b.sum() < 40 or max(b.shape) > 60:
                continue
            ys, xs = np.nonzero(b)
            w = r[by:by + b.shape[0], bx:bx + b.shape[1]][b]
            nilai = b.sum() * (w.max(1) - w.min(1)).mean() * w.max(1).mean()
            hasil.append((nilai, int(x - l + 2 * (bx + xs.mean())), int(y0 + 2 * (by + ys.mean()))))
        if pohon in Kebun.DAUN:                 # batang, pagar, dan buah pohon sebelah bukan buah pohon ini
            cx, cy, rx, ry = Kebun.DAUN[pohon]
            hasil = [h for h in hasil if ((h[1] - cx) / rx) ** 2 + ((h[2] - cy) / ry) ** 2 <= 1]
        return [(px, py) for _, px, py in sorted(hasil, reverse=True)]

    def dipetik(self, a):
        r = iris(a, 1330, 160, 1452, 232)
        s = self.m.bawaan.angka((r[..., 0] > 200) & (r[..., 1] > 160) & (r[..., 2] < 150))
        return s.partition("/")[0]

    def kerja(self, a):
        m = self.m
        m.status = "kebun buah"
        kini, n = m.jam.time(), self.dipetik(a)
        if self.coba and self.coba[1] == n:
            self.gagal.add(self.coba[0])        # tidak masuk keranjang: coba buah lain dulu
            self.sia += 1
        elif self.coba:
            self.sia = 0
        self.coba = None
        if self.sia >= 4:                       # "Tas penuh": buah sisanya tidak akan pernah masuk
            self.sia = 0
            self.gagal.clear()
            m.catat("kebun: buahnya tidak masuk lagi, tasnya mungkin penuh", True)
            m.hp.ketuk(1830, 393)               # Selesai
            m.jam.sleep(1.5)
            return
        jauh = lambda p: all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 40 for q in self.gagal)
        for i in self.matang(a):
            for p in self.buah(a, i):
                if jauh(p):
                    self.coba, self.kosong = (p, n), 0.0
                    m.hp.seret(*p, *self.KERANJANG, 260)
                    m.jam.sleep(0.35)
                    return
        if self.gagal:
            self.gagal.clear()
        self.kosong = self.kosong or kini
        if kini - self.kosong > 4:              # tidak ada lagi yang bisa dipetik
            self.kosong = 0.0
            m.hp.ketuk(1830, 393)               # Selesai
        m.jam.sleep(0.4)


class Selipan:
    """Layar sela yang tombolnya bukan kuning: upah kerja dan kabar maling."""
    nama = "selipan"

    def __init__(self, mesin):
        self.m = mesin
        self.kabar = -1e9

    def kenal(self, a):
        b = self.m.bawaan
        self.hasil = None
        if self.m.cfg["sampingan"]:
            p = b.cari_judul(a, "terima upah", 70, 30)
            if p:
                self.hasil = ("terima upah", p)
        if not self.hasil:
            p = b.cari_judul(a, "astaghfirullah", 20, 90)
            if p:
                self.hasil = ("semalam ada maling", p)
        if not self.hasil:
            p = b.cari_judul(a, "bayar nanti", 20, 60)
            if p:
                self.hasil = ("sewa kios ditagih, dipilih bayar nanti (tanpa denda)", p)
        return self.hasil is not None

    def kerja(self, a):
        if self.hasil[0] == "terima upah" and not self.m.cfg["upah_otomatis"]:
            # Upah biasa atau tonton iklan untuk 2x: pemain yang memilih.
            kini = self.m.jam.time()
            if kini - self.kabar > 10:
                self.m.catat("kerja selesai, pilih sendiri: terima upah atau tonton iklan 2x", True)
            self.kabar = kini
            self.m.status = "upah: kamu yang pilih"
            self.m.jam.sleep(0.5)
            return
        self.m.catat(self.hasil[0], "sewa" in self.hasil[0])
        self.m.hp.ketuk(*self.hasil[1])
        self.m.jam.sleep(0.7)


class Obrolan:
    """Percakapan warga: terima kerja yang gratis, tolak yang minta tonton iklan, lanjutkan sisanya."""
    nama = "obrolan"

    def __init__(self, mesin):
        self.m = mesin

    def kenal(self, a):
        self.hasil = None
        if self.m.cfg["sampingan"] or self.m.cfg["sapa_warga"]:
            for n in ("gratis", "baru gratis", "nanti saja", "klik lanjut", "baru klik", "baru klik sinema"):
                p = self.m.bawaan.cari_judul(a, n, *((40, 6) if "klik" in n else (75, 12)))
                if p:
                    self.hasil = ("klik lanjut" if "klik" in n else n.replace("baru ", ""), p)
                    break
        return self.hasil is not None

    def kerja(self, a):
        m, (n, p) = self.m, self.hasil
        m.status = "ngobrol"
        m.harian.terbuka()
        if n == "nanti saja":
            m.jam.sleep(0.5)                # pilihan pertama bisa muncul belakangan
            b = m._frame()
            if b is None or not self.kenal(b):
                return
            n, p = self.hasil
        if n == "nanti saja" and (m.harian.ikut or not m.harian.baru_menyapa()):
            # Kamu sendiri yang memilih kerja ini, jadi iklannya juga kamu yang putuskan.
            m.status = "pilihan cerita, kamu yang pilih"
            m.jam.sleep(0.5)
            return
        if n == "nanti saja":
            if not m.bawaan.cari_judul(b, "tonton iklan", 75, 12):
                m.status = "pilihan cerita, kamu yang pilih"    # misalnya ajakan Jumatan
                m.jam.sleep(0.5)
                return
            m.catat("dilewati: kerjanya harus tonton iklan dulu")
        if n == "gratis" and not m.harian.mau_kerja():
            n, p = "tolak", (1707, 642)         # disapa malah ditawari kerja, padahal bukan waktunya
        if n != "klik lanjut":
            m.harian.ikut = 0.0
        if n == "gratis":
            m.catat("terima kerja sampingan")
        m.hp.ketuk(*((1100, 960) if n == "klik lanjut" else p))
        m.jam.sleep(0.35 if n == "klik lanjut" else 1.2)


class Jalan:
    """Di luar warung, warung yang belum buka, dan layar hitam pindah tempat."""
    nama = "jalan"

    def __init__(self, mesin):
        self.m = mesin

    baru = False                            # tampilan akhir Desember: bar atas biru, tombol lonjong

    def lapang(self, a):
        """Di luar dan tidak tertutup popup atau obrolan."""
        # Tampilan lama: tombol Dukung Kami masih kuning terang.
        r = a[38:46:2, 1730:1960:6].reshape(-1, 3)
        if (r[:, 0] > 240).mean() > 0.95 and (r[:, 1] > 195).mean() > 0.95 and (r[:, 2] < 130).mean() > 0.95:
            self.baru = False
            return True
        # Tampilan baru: garis tiga di pojok kanan putih terang, dan tidak ada kotak obrolan biru tua.
        baris = a[50:94, 2222:2256].min(2).mean(1)
        if baris.max() < 235 or baris.min() > 120:
            return False
        r = a[1000:1030:3, 900:1500:6].reshape(-1, 3).astype(np.float32)
        if (r.std(0) < 15).all() and (np.abs(r.mean(0) - (42, 53, 80)) < 14).all():
            return False
        if self.m.bawaan.cari_judul(a, "baru dukung", 6, 6) is None:
            return False
        self.baru = True
        return True

    def kenal(self, a):
        b, self.apa = self.m.bawaan, None
        if b.cari_judul(a, "dukung", 6, 6, 0) is not None or b.cari_judul(a, "baru dukung", 6, 6, 0) is not None:
            self.apa = "luar"
        elif (a[::40, ::40].max(2) < 30).mean() > 0.9:
            self.apa = "gelap"
        elif b.ada_judul(a, "keluar warung") or b.ada_judul(a, "baru keluar warung"):
            self.apa = "warung"
        return self.apa is not None

    def kerja(self, a):
        m = self.m
        if self.apa == "gelap":
            m.status = "pindah tempat"
            m.jam.sleep(0.3)
        elif self.apa == "warung":
            m.status = "di warung, belum buka"
            m.jam.sleep(0.3)
        else:
            m.harian.kerja(a)


class Energi:
    """Ngopi atau makan mi selagi warung sepi. Masing-masing 1x sehari dan memakai stok warung."""

    def __init__(self, mesin):
        self.m = mesin
        self.lagi, self.lalu, self.akhir = 0.0, None, None

    @staticmethod
    def persen(a, luar=False):
        """Isi bar energi, 0-100. None kalau barnya tidak terlihat. Di luar warung letaknya beda."""
        if luar:                            # tampilan baru: bar pendek di sebelah tulisan "Energi"
            r = iris(a, 536, 90, 684, 98).mean(0)
            isi = np.flatnonzero((r.max(1) > 150) & (r.max(1) - r.min(1) > 45))
            tepi = a[88:100, 700:706].astype(int).mean((0, 1))
            if len(isi) > 6 and isi[0] < 8 and np.ptp(isi) < 1.3 * len(isi) and tepi[2] > tepi[0]:
                return min(100, round(100 * (isi[-1] + 1) / 146))
        r = iris(a, 763, 124, 1041, 131).mean(0) if luar else iris(a, 742, 110, 1020, 117).mean(0)
        w = r[2:8].mean(0)
        if w.max() < 150 or w.max() - w.min() < 90:
            return None
        beda = np.where(np.abs(r - w).max(1) > 60)[0]
        return round(100 * (beda[0] + 4 if len(beda) else 285) / 285)

    def perlu(self, a):
        batas = self.m.cfg["energi_min"]
        if not batas or self.m.jam.time() < self.lagi:
            return False
        p, lalu = self.persen(a), self.lalu
        self.lalu = p
        # Dua kali baca berturut-turut, supaya layar yang sedang memudar tidak menipu.
        return p is not None and lalu is not None and max(p, lalu) <= batas

    def kerja(self):
        m, b = self.m, self.m.bawaan
        self.lagi = m.jam.time() + 600
        m.status = "isi energi"
        m.hp.ketuk(860, 100)
        for _ in range(12):
            m.jam.sleep(0.25)
            a = m._frame()
            if a is not None and b.ada_judul(a, "energi"):
                break
        else:
            return
        m.jam.sleep(0.4)
        a = m._frame()
        if a is None:
            return
        for nama, y in (("ngopi", 572), ("makan mi rebus", 688)):
            w = a[y, 815:835].astype(int).mean(0)
            if w[0] > 230 and w[1] > 180 and w[2] < 110:
                m.hp.ketuk(1200, y)
                m.catat("energi menipis, " + nama, True)
                break
        else:
            m.catat("energi menipis, tapi kopi dan mi hari ini sudah dipakai", True)
            self.lagi = m.jam.time() + 1800
        for _ in range(6):
            m.jam.sleep(0.8)
            a = m._frame()
            if a is None or not b.ada_judul(a, "energi"):
                return
            m.hp.ketuk(1200, 964)               # Nanti saja
