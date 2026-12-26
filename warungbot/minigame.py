"""Popup warga, Hitung Kembalian Kilat, Bungkus Rapi, dan Adu Warung."""
from functools import lru_cache

import numpy as np

from baca import kotak, mirip, potongan, ubah_ukuran


def potong(a, x0, y0, x1, y1):
    """Potongan layar; koordinat dalam skala 2000x900."""
    return a[round(y0 * 1.2):round(y1 * 1.2), round(x0 * 1.2):round(x1 * 1.2)].astype(np.int16)


gelap = lambda a: a.max(2) < 125
kuning = lambda a: (a[..., 0] > 190) & (a[..., 1] > 150) & (a[..., 2] < 150)
putih = lambda a: a.min(2) > 175


class Popup:
    nama = "popup"

    def __init__(self, mesin):
        self.m = mesin
        self.pilih = {"Kasih utang": "utang", "Main!": "minigame", "Saya akan lawan!": "lawan_preman", "Tagih penuh": "tagih_penuh", "Lanjut": None, "Buka Warung": "buka_warung", "Mantap!": None}
        self.dana_coba, self.dana_kapan = 0, -1e9

    @staticmethod
    def cicil(a, x, y):
        """Titik tengah tombol biru CICIL 0% di sebelah kanan tombol kuning (x, y), atau None."""
        r = a[y - 30:y + 31, x:x + 900].astype(np.int16)
        biru = (r[..., 2] > 180) & (r[..., 2] - r[..., 0] > 90) & (r[..., 1] > 90) & (r[..., 1] < 190)
        kolom = np.where(biru.mean(0) > 0.45)[0]        # tulisan dan logo DANA putih, jadi tidak perlu penuh
        for g in np.split(kolom, np.where(np.diff(kolom) > 60)[0] + 1):
            if len(g) and 200 <= g[-1] - g[0] <= 480:
                return x + int(g[0] + g[-1]) // 2, y
        return None

    def _tiga_tombol(self, a):
        """Popup utang yang tulisannya tidak terbaca: kuning, kuning, biru, sejajar dan sama lebar."""
        k = [q for q in self.m.bawaan.kotak_kuning(a) if q[2] - q[0] > 200]
        for p in k:
            for q in k:
                if 0 < q[0] - p[2] < 80 and abs(p[1] - q[1]) < 13 and abs((p[2] - p[0]) - (q[2] - q[0])) < 25:
                    x, y = (q[0] + q[2]) // 2, (q[1] + q[3]) // 2
                    if 31 < y < a.shape[0] - 31 and self.cicil(a, x, y):
                        return "Kasih utang", (x, y)
        return None

    def utang(self, a, x, y):
        """DANA CICIL kalau tombolnya ada: uangnya langsung diterima. Kalau tidak, dicatat di buku utang."""
        m = self.m
        if m.jam.time() - self.dana_kapan > 12:
            self.dana_coba = 0
        p = self.cicil(a, x, y) if m.cfg["utang_dana"] else None
        m.tangkap(a, "utang-dana" if p else "utang")
        if p is None or self.dana_coba >= 2:
            m.catat("popup: kasih utang, dicatat di buku")
            m.hp.ketuk(x, y)
        else:
            self.dana_coba, self.dana_kapan = self.dana_coba + 1, m.jam.time()
            m.catat("popup: CICIL 0% lewat DANA")
            m.hp.ketuk(*p)
        m.jam.sleep(0.7)

    def kenal(self, a):
        t = self.m.bawaan.tombol(a, list(self.pilih))
        self.hasil = next((x for x in t.items() if self.pilih[x[0]] is None or self.m.cfg[self.pilih[x[0]]]), None)
        if not self.hasil and self.m.cfg["utang"] and self.m.cfg["utang_dana"]:
            self.hasil = self._tiga_tombol(a)
        if self.hasil and self.hasil[0] == "Buka Warung" and \
                (self.m.harian.sudah_tutup(a) or self.m.jam.time() < self.m.belanja.tunda_buka):
            self.hasil = None
        # Popup yang saklarnya dimatikan: dikenal, tapi dibiarkan untuk pemain.
        self.diam = self.hasil is None and any(self.pilih[n] not in (None, "buka_warung") for n in t)
        self.biarkan = bool(self.hasil) and self.hasil[0] == "Lanjut" and self.hasil_mancing(a)
        return self.diam or self.hasil is not None

    def hasil_mancing(self, a):
        """Kartu hasil mancing: jangan dilanjutkan sendiri, pemain bisa memilih kali 2 lewat iklan."""
        n = self.m.tampilan.nama(a, redup=True)
        if n:
            return n in ("mancing", "kebun")
        # Kerja sampingan yang judulnya terbaca sudah kembali di atas. Tanpa judul: lihat dari mana asalnya.
        return self.m.konteks in ("mancing", "luar")

    def kerja(self, a):
        if self.diam:
            self.m.status = "popup ini dimatikan di panel, kamu yang pilih"
            self.m.jam.sleep(0.4)
            return
        nama, (x, y) = self.hasil
        if self.biarkan:
            self.m.status = "hasil mancing: Lanjut atau kali 2, kamu yang pilih"
            self.m.jam.sleep(0.4)
            return
        if nama == "Kasih utang":
            self.m.jam.sleep(0.3)           # popupnya bisa masih bergerak masuk
            b = self.m._frame()
            if b is None or not self.kenal(b) or self.diam or self.hasil[0] != nama:
                return
            return self.utang(b, *self.hasil[1])
        self.m.catat("popup: " + nama)
        self.m.hp.ketuk(x, y)
        self.m.jam.sleep(0.7)


def pecahan(sisa, laci):
    """Lembar paling sedikit untuk `sisa` dengan isi laci terbatas. [nilai, ...] atau None."""
    jenis = sorted((n for n, j in laci.items() if j > 0), reverse=True)

    @lru_cache(None)
    def cari(i, s):
        if s == 0:
            return ()
        if i == len(jenis):
            return None
        n, terbaik = jenis[i], None
        for j in range(min(laci[n], s // n), -1, -1):
            r = cari(i + 1, s - n * j)
            if r is not None and (terbaik is None or j + len(r) < len(terbaik)):
                terbaik = (n,) * j + r
        return terbaik
    r = cari(0, sisa)
    return None if r is None else list(r)


class Kembalian:
    nama = "kembalian"

    def __init__(self, mesin):
        self.m, self.buntu = mesin, -1e9
        self.slot, self.terlihat = {}, -1e9     # nilai uang tiap kotak laci selama satu permainan

    def kenal(self, a):
        return self.m.bawaan.ada_judul(a, "kembalian")

    def struk(self, a):
        """Jumlah kembalian, diperiksa silang dengan DIBAYAR - TOTAL."""
        b = self.m.bawaan
        tegak = lambda r: np.stack([np.roll(r[:, x], round(x * 0.0225), 0) for x in range(r.shape[1])], 1)
        k = b.rupiah(tegak(gelap(potong(a, 440, 728, 735, 782))))
        r = potong(a, 560, 615, 772, 715)
        merah = (r[..., 0] > 140) & (r[..., 1] < 135) & (r[..., 2] < 130)
        hijau = (r[..., 1] > r[..., 0] + 25) & (r[..., 0] < 150)
        total, bayar = b.rupiah(tegak(merah)), b.rupiah(tegak(hijau))
        selisih = bayar - total if total is not None and bayar is not None else None
        if k is not None and selisih is not None and k != selisih:
            return None
        return k if k is not None else selisih

    def isi(self, a):
        return self.m.bawaan.rupiah(kuning(potong(a, 1400, 594, 1607, 640)))

    def laci(self, a):
        """{nilai: (jumlah, x, y)}"""
        b, hasil = self.m.bawaan, {}
        m = kuning(potong(a, 830, 368, 1625, 396))
        x = np.where(m.any(0))[0]
        if not len(x):
            return hasil
        for g in np.split(x, np.where(np.diff(x) > 40)[0] + 1):
            n = b.angka(m[:, g[0]:g[-1] + 1]).lstrip("?")
            c = 830 + (g[0] + g[-1]) / 2.4
            if not n.isdigit():
                continue
            kotak_ke = self.slot.setdefault(round((c - 933) / 193), {})
            for naik in (0, 7, 14, 21):             # makin tebal tumpukannya, makin tinggi lembar teratas
                nilai = b.angka(putih(potong(a, c - 57, 434 - naik, c + 27, 478 - naik)))
                if nilai in ("500", "1000", "2000", "5000", "10000", "20000", "50000", "100000"):
                    kotak_ke[int(nilai)] = kotak_ke.get(int(nilai), 0) + 1
                    break
            # Uang yang sedang melayang bisa menutupi angkanya; isi tiap kotak tidak pernah berubah.
            if kotak_ke:
                hasil[max(kotak_ke, key=kotak_ke.get)] = (int(n), round((c - 55) * 1.2), round(455 * 1.2))
        return hasil

    def kerja(self, a):
        m = self.m
        m.status = "minigame kembalian"
        if m.jam.time() - self.terlihat > 8:
            self.slot = {}
        self.terlihat = m.jam.time()
        butuh, isi, laci = self.struk(a), self.isi(a), self.laci(a)
        if butuh is None or isi is None or not laci:
            m.jam.sleep(0.04)
            return
        if isi == butuh:
            m.jam.sleep(0.04)                       # game lanjut sendiri ke struk berikutnya
            return
        rencana = pecahan(butuh - isi, {n: j for n, (j, _, _) in laci.items()}) if isi < butuh else None
        if rencana is None:
            if m.jam.time() - self.buntu > 1.5:     # bisa jadi cuma tertutup uang yang sedang melayang
                self.buntu = m.jam.time()
            if m.jam.time() - self.buntu < 0.4:
                m.jam.sleep(0.12)
            elif isi:
                m.hp.ketuk(1822, 912)               # Kosongkan
                m.jam.sleep(0.4)
            else:
                m.tangkap(a, "kembalian-buntu")
                m.jam.sleep(0.5)
            return
        # Semua lembarnya sekaligus. Struk berikutnya langsung muncul begitu jumlahnya pas.
        kertas = lambda b: potong(b, 440, 300, 735, 782)[::6, ::6]
        lama = kertas(a)
        m.hp.ketuk_banyak([laci[n][1:] for n in rencana], 0.06)
        batas = m.jam.time() + 0.6
        while m.jam.time() < batas:
            b = m._frame()
            if b is None or not self.kenal(b) or np.abs(kertas(b) - lama).mean() > 6:
                return
            kini = self.isi(b)
            if kini is not None and kini != isi:
                isi, batas = kini, m.jam.time() + 0.6   # masih ada lembar yang menyusul
            m.jam.sleep(0.02)


class Bungkus:
    nama = "bungkus"
    BARANG = ((488, 430), (712, 430), (488, 656), (712, 656))
    LUBANG_X, BARIS_Y = (1212, 1343, 1475), (417, 563, 710)      # atas, tengah, bawah

    def __init__(self, mesin):
        self.m = mesin

    def kenal(self, a):
        return self.m.bawaan.ada_judul(a, "bungkus")

    def baca(self, a):
        """([jenis tiap slot], [[terisi] tiap baris]); jenis 0/1/2 = atas/tengah/bawah, None = kosong."""
        jenis = []
        for x, y in self.BARANG:
            r = potong(a, x - 45, y - 40, x + 45, y + 40)
            if r.mean(2).std() < 14:
                jenis.append(None)
                continue
            t = potong(a, x - 62, y + 55, x + 62, y + 74)
            pink = ((t[..., 0] > 195) & (t[..., 2] > 125) & (t[..., 0] > t[..., 2] + 25)).sum()
            biru = ((t[..., 2] > 170) & (t[..., 2] > t[..., 0] + 15)).sum()
            jenis.append(0 if pink > 150 else 2 if biru > 90 else 1)
        terisi = [[bool(potong(a, x - 25, y - 25, x + 25, y + 25).mean(2).std() > 9) for x in self.LUBANG_X]
                  for y in self.BARIS_Y]
        return jenis, terisi

    def kerja(self, a):
        m = self.m
        m.status = "minigame bungkus rapi"
        jenis, terisi = self.baca(a)
        gerak = 0
        for (x, y), j in zip(self.BARANG, jenis):
            if j is None or all(terisi[j]) or not m.jalan:
                continue
            i = terisi[j].index(False)
            terisi[j][i] = True
            m.hp.seret(x * 1.2, y * 1.2, self.LUBANG_X[i] * 1.2, self.BARIS_Y[j] * 1.2, m.cfg["seret_ms"])
            gerak += 1
        m.jam.sleep(0.25 if gerak else 0.1)


class Adu:
    nama = "adu"
    KOLOM = (315, 482, 1510, 1678)
    BARIS = (317, 443, 569, 696, 822)

    def __init__(self, mesin):
        self.m = mesin
        self.peta = {}

    def kenal(self, a):
        w = lambda x, y: a[round(y * 1.2), round(x * 1.2)].astype(int)
        return bool(np.abs(w(745, 457) - (250, 146, 60)).sum() < 60 and np.abs(w(300, 201) - (255, 95, 100)).sum() < 90
                    and np.abs(w(1480, 201) - (27, 185, 252)).sum() < 90)

    def latihan(self, a):
        return int(kuning(potong(a, 840, 187, 1160, 204)).sum()) > 900

    def pesanan(self, a):
        """[{gambar, ikon, jumlah}]"""
        hasil = []
        for y in (524, 569, 614, 659):
            if potong(a, 890, y - 3, 940, y + 3).min() < 225:
                break
            s = self.m.bawaan.angka(gelap(potong(a, 935, y - 18, 1002, y + 18)))
            ada, _, minta = s.partition("/")
            hasil.append({"y": y, "nama": kotak(gelap(potong(a, 746, y - 18, 928, y + 18))),
                          "ikon": potong(a, 702, y - 21, 740, y + 21),
                          "jumlah": (int(ada), int(minta)) if ada.isdigit() and minta.isdigit() else None})
        return hasil

    @staticmethod
    def _ikon(r, latar):
        """Rapikan ikon ke 20x20 warna, latar dibuang."""
        m = np.abs(r - latar).sum(2) > 45
        ys, xs = np.where(m.sum(1) > 1)[0], np.where(m.sum(0) > 1)[0]
        if len(ys) < 8 or len(xs) < 8:
            return None
        r = np.where(m[..., None], r, 128)[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]
        return np.stack([ubah_ukuran(r[..., c], 20, 20) for c in range(3)]), len(xs) / len(ys)

    def cari(self, a, baris):
        """Titik ketuk barang: gabungan kecocokan tulisan dan gambar."""
        n, k = baris["nama"], self._ikon(baris["ikon"], np.array((254, 250, 242)))
        if n is None:
            return None
        nilai = []
        for y in self.BARIS:
            for x in self.KOLOM:
                l = kotak(potong(a, x - 72, y - 9, x + 72, y + 10).min(2) > 175)
                if l is None:
                    continue
                w = max(6, round(24 * n.shape[1] / n.shape[0]))
                beda = abs(np.log(n.shape[1] * l.shape[0] / n.shape[0] / l.shape[1]))
                s = max(0, mirip(ubah_ukuran(n, 24, w), ubah_ukuran(l, 24, w))) - beda
                g = self._ikon(potong(a, x - 45, y - 77, x + 45, y - 11), a[round((y - 60) * 1.2), round((x - 62) * 1.2)].astype(np.int16))
                i = mirip(k[0], g[0]) - abs(np.log(k[1] / g[1])) if k and g else 0
                nilai.append((s + i, x, y))
        nilai.sort(reverse=True)
        if len(nilai) < 2 or nilai[0][0] < 0.9 or nilai[0][0] - nilai[1][0] < 0.25:
            return None
        return nilai[0][1] * 1.2, (nilai[0][2] - 42) * 1.2

    def kerja(self, a):
        m = self.m
        if not self.latihan(a) and not m.cfg["adu_peringkat"]:
            m.status = "adu warung peringkat: tidak diotomatiskan (lihat setelan adu_peringkat)"
            m.jam.sleep(1)
            return
        m.status = "adu warung"
        p = self.pesanan(a)
        ketuk = 0
        for b in p:
            if not b["jumlah"] or b["jumlah"][0] >= b["jumlah"][1]:
                continue
            t = self.cari(a, b)
            if t is None:
                m.tangkap(a, "adu-tak-ketemu")
                continue
            for _ in range(b["jumlah"][1] - b["jumlah"][0]):
                m.hp.ketuk(*t)
                m.jam.sleep(m.cfg["adu_jeda"])
                ketuk += 1
            break                           # satu barang, lalu baca ulang: pesanannya bisa sudah ganti
        # Beri waktu angka naik supaya barang tidak kelebihan.
        m.jam.sleep(0.45 if ketuk else 0.1)
