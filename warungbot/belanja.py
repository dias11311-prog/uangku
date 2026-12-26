"""Restock lewat HP dalam game: STOK > Belanja lewat HP > Checkout > Bayar.

Hanya memakai saldo di dalam game (neobank). Koordinat dalam skala 2000x900.
"""
import re

import numpy as np

from baca import potongan
from layar import abu, cari_teks
from minigame import kuning, potong

KARTU_X = (351, 675, 1000, 1323)
ONGKIR = 10000
TIAP = 5                         # tombol +5
KURANG, TAMBAH, TAMBAH5 = 36, 216, 277   # jarak tombol dari tepi kiri kartu


def rencana(kartu, anggaran, cfg):
    """Isi "beli" tiap kartu: kekurangannya saja supaya TOTAL stok jadi `restock_jumlah` (diskon lebih banyak)."""
    pilih = []
    for k in kartu:
        k["beli"] = 0
        n = cfg["restock_jumlah"]
        if k["diskon"]:
            n = cfg["restock_diskon_besar"] if k["diskon"] >= 15 else cfg["restock_diskon_kecil"]
        k["target"] = min(n, k["maks"])
        if k["stok"] + k["qty"] < k["target"]:
            pilih.append(k)
    pilih.sort(key=lambda k: k["stok"])
    # Uang pas-pasan: yang paling tipis naik dulu, baru sisanya, terakhir jatah diskon.
    for batas in (cfg["restock_minimal"], cfg["restock_jumlah"], 10 ** 6):
        for k in pilih:
            kurang = min(batas, k["target"]) - k["stok"] - k["qty"] - k["beli"]
            n = max(0, min(kurang, anggaran // k["harga"]))
            k["beli"] += n
            anggaran -= k["harga"] * n
    return anggaran


class Belanja:
    def __init__(self, mesin):
        self.m = mesin
        self.lagi = 0.0                 # tidak belanja sebelum waktu ini
        self.gagal = 0                  # belanja gagal beruntun
        self.sudah = {}                 # titik rak -> kapan dipesan (menunggu kurir)
        self.tipis = []
        self.tunda_buka = 0.0           # jangan tekan "Buka Warung" sebelum waktu ini

    # ---------- baca ----------
    def menipis(self, a):
        """Titik rak yang lingkaran stoknya merah."""
        hasil = []
        for s in self.m.pembaca.rak(a):
            r = a[s["y"] - 18:s["y"] + 23, s["x"] + 42:s["x"] + 83].astype(np.int16)
            merah = (r[..., 0] > 170) & (r[..., 1] < 75) & (r[..., 2] < 75)
            pinggir = r.min(2) > 200
            if merah.mean() > 0.35 and pinggir.mean() > 0.08:
                hasil.append((s["x"], s["y"]))
        return hasil

    def saldo(self, a):
        """Saldo neobank. Kalau DANA sudah aktif, saldo DANA tertulis di sebelah kanannya."""
        m = potong(a, 1130, 114, 1650, 140).min(2) > 150
        b = [p for p in potongan(m) if p[2].sum() >= 8]
        if not b:
            return None
        alas = np.median([y + k.shape[0] for _, y, k in b])
        for x, y, k in b:                               # huruf p dari "Rp" yang paling kiri
            if y + k.shape[0] < alas + 3 or k.shape[0] < 10:
                continue
            awal = akhir = x + k.shape[1]
            for x2, _, k2 in b:
                if x2 >= awal:
                    if x2 - akhir > 11:
                        break
                    akhir = x2 + k2.shape[1]
            s = self.m.bawaan.angka(m[:, awal:akhir], "nunito")
            return int(s) if s.isdigit() else None
        return None

    def _baca_kecil(self, r, pola):
        """Baris tulisan kecil -> hasil re yang hurufnya paling mirip, atau None.

        Terang tulisannya beda-beda, jadi beberapa ambang dicoba; yang menang bukan yang pertama cocok.
        """
        P, terbaik = self.m.bawaan.pembaca, (0.0, None)
        daftar = self.m.bawaan.kecil + P.angka
        dasar, puncak = float(np.median(r)), float(np.percentile(r, 99.5))
        if puncak - dasar < 50:
            return None
        for bagian in (0.35, 0.42, 0.5, 0.58, 0.66):
            huruf = [p for p in potongan(r > dasar + bagian * (puncak - dasar)) if p[2].sum() >= 8]
            if not huruf:
                continue
            tinggi = max(k.shape[0] for _, _, k in huruf)
            s, nilai = "", []
            for _, _, k in huruf:
                if k.shape[0] >= tinggi * 0.45:
                    c, n, _ = P._paling_mirip(k, daftar, 0.45)
                    s += c if c and n >= 0.5 else "?"
                    nilai.append(n)
            c = re.search(pola, s)
            if c:
                n = float(np.mean(nilai[c.start():c.end()]))
                if n > terbaik[0]:
                    terbaik = (n, c)
        return terbaik[1]

    def _stok(self, r):
        """(cocokan stok/maks, jumlah yang sedang dikirim) dari tulisan "Stok 11/100 (+5 dikirim)"."""
        s = self._baca_kecil(r, r"(\d{1,3})/(100|\d{2})(?=\D|$)")
        if not s:
            return None, 0
        sisa = s.string[s.end():]
        if len(sisa) < 4:
            return s, 0
        n = re.match(r"\?{1,3}(\d{1,2})\?", sisa)
        return s, int(n[1]) if n else TIAP

    def _promo(self, garis):
        """Potongan dari baris merah "PROMO -20%": 0 (tidak ada), 10, 15, atau 20 (dua puluh ke atas)."""
        merah = (garis[..., 0] > 130) & (garis[..., 1] < 90) & (garis[..., 0] - garis[..., 1] > 70)
        if merah.sum() < 250:
            return 0
        # Letak kedua angkanya tetap, sedangkan "%"-nya sering menempel: potong langsung di tempatnya.
        b, r = self.m.bawaan, garis[..., 0]
        dasar, puncak = float(np.median(r)), float(np.percentile(r, 99.5))

        def nilai(x0, x1, boleh):
            daftar = [t for t in b.kecil + b.pembaca.angka if t[0] in boleh]
            return max(b.pembaca._paling_mirip(r[:, x0:x1] > dasar + n * (puncak - dasar), daftar, 0.6)[1]
                       for n in (0.42, 0.5, 0.58, 0.66))
        if max(nilai(99, 112, "234567"), 0.35) > nilai(99, 112, "1"):
            return 20
        return 15 if nilai(112, 123, "5") > max(nilai(112, 123, "0"), 0.3) else 10

    def kartu(self, a):
        b, hasil = self.m.bawaan, []
        for x in KARTU_X:
            kol = a[:830, round((x + 254) * 1.2)].astype(np.int16)
            ys = np.where((kol[:, 0] > 240) & (np.abs(kol[:, 1] - 208) < 14) & (kol[:, 2] < 100))[0]
            ys = ys[ys > 255]
            if not len(ys):
                continue
            for q in np.split(ys, np.where(np.diff(ys) > 3)[0] + 1):
                y0, y1 = q[0] / 1.2, q[-1] / 1.2
                if y1 - y0 < 44 or y0 < 280:
                    continue
                s, dikirim = self._stok(potong(a, x + 126, y0 - 30, x + 310, y0 - 3).max(2))
                garis = potong(a, x + 92, y0 - 53, x + 310, y0 - 30)
                diskon = self._promo(garis)
                naik = 24 if diskon else 0
                # Di tampilan baru baris promonya selalu disediakan, jadi harganya 30 piksel lebih atas.
                harga = next((h for h in (b.rupiah(potong(a, x + 92, y0 - 53 - n, x + 310, y0 - 30 - n).max(2) > 150,
                                                   "nunito") for n in (naik, 30)) if h), None)
                qty = b.angka(potong(a, x + 95, y0 + 12, x + 155, y1 - 12).max(2) > 110, "nunito")
                if s and harga and qty.isdigit():
                    hasil.append({"x": x, "y": (y0 + y1) / 2, "stok": int(s[1]) + dikirim, "asli": int(s[1]), "maks": int(s[2]),
                                  "harga": harga, "diskon": diskon, "qty": int(qty)})
        return sorted(hasil, key=lambda k: (round(k["y"] / 60), k["x"]))

    # ---------- langkah ----------
    def perlu(self, a):
        if not self.m.cfg["restock"] or self.m.jam.time() < self.lagi:
            return False
        kini = self.m.jam.time()
        self.sudah = {k: t for k, t in self.sudah.items() if kini - t < self.m.cfg["restock_tunggu_kurir"]}
        tipis = self.menipis(a)
        self.sudah = {k: t for k, t in self.sudah.items() if k in tipis}
        self.tipis = tipis
        # Kiriman di jalan belum masuk angka stok: belanja lagi sekarang berarti beli dobel.
        # Barang merah yang belum ikut kiriman itu tetap dibeli; yang sedang dikirim terbaca di daftar belanja.
        return any(t not in self.sudah for t in tipis)

    def _tunggu(self, syarat, detik=5):
        """Frame pertama yang memenuhi syarat(frame), atau None."""
        batas = self.m.jam.time() + detik
        a = None
        while self.m.jalan and self.m.jam.time() < batas:
            self.m.jam.sleep(0.25)
            a = self.m._frame()
            if a is not None and syarat(a):
                return a
        if a is not None:
            self.m.tangkap(a, "belanja-macet")
        return None

    def _ketuk(self, x, y):
        self.m.hp.ketuk(x * 1.2, y * 1.2)

    def _gulung(self, a, arah):
        """Geser daftar barang satu layar: 1 = ke bawah, -1 = ke atas. Frame barunya, atau None kalau sudah mentok."""
        y = (760, 400) if arah > 0 else (400, 800)
        self.m.hp.seret(1200, y[0], 1200, y[1], 600 if arah > 0 else 250)
        self.m.jam.sleep(1.0 if arah > 0 else 0.7)
        b = self.m._frame()
        if b is None or np.abs(b[330:830:9, 420:1980:9].astype(np.int16) - a[330:830:9, 420:1980:9]).mean() < 2:
            return None
        return b

    def _ke_atas(self, a):
        """Game mengingat posisi daftar terakhir, padahal barang yang menipis ada di paling atas."""
        for _ in range(14):
            b = self._gulung(a, -1)
            if b is None:
                break
            a = b
        return a

    def _isi_keranjang(self, a, anggaran):
        total = 0
        for _ in range(9):
            kartu = self.kartu(a)
            if not kartu:
                break
            sisa = rencana(kartu, anggaran, self.m.cfg)
            for k in kartu:
                k["mau"] = k["qty"] + k["beli"]
            for _ in range(4):
                beda = [k for k in kartu if k["qty"] != k["mau"]]
                if not beda or not self.m.jalan:
                    break
                for k in beda:
                    n = k["mau"] - k["qty"]
                    tombol = [TAMBAH5] * (n // TIAP) + [TAMBAH] * (n % TIAP) if n > 0 else [KURANG] * -n
                    for dx in tombol:
                        self._ketuk(k["x"] + dx, k["y"])
                        self.m.jam.sleep(0.12)
                self.m.jam.sleep(0.35)
                a = self.m._frame()
                baru = {(k["x"], round(k["y"] / 12)): k["qty"] for k in self.kartu(a)} if a is not None else {}
                for k in kartu:
                    k["qty"] = baru.get((k["x"], round(k["y"] / 12)), k["mau"])
            total += sum(k["beli"] for k in kartu)
            anggaran = sisa
            # Daftar urut dari stok paling sedikit: berhenti begitu semua di halaman ini sudah banyak.
            if min(k["asli"] for k in kartu) >= self.m.cfg["restock_diskon_besar"]:
                break
            b = self._gulung(a, 1) if a is not None else None
            if b is None:
                break                                   # sudah mentok bawah
            a = b
        return total

    def _tutup(self):
        """Kembali ke warung dari halaman HP mana pun."""
        m = self.m
        for _ in range(12):
            a = m._frame()
            if a is None:
                return
            if m.pembaca.pesanan(a) is not None or m.bawaan.ada_judul(a, "baru keluar warung"):
                return
            t = m.bawaan.tombol(a, ["Lanjut"])
            if m.bawaan.ada_judul(a, "bayar?"):
                self._ketuk(767, 642)                   # Batal, letaknya sama di tampilan lama dan baru
            elif "Lanjut" in t:
                m.hp.ketuk(*t["Lanjut"])
            elif m.bawaan.ada_judul(a, "hp"):
                self._ketuk(1418, 811)                  # TUTUP HP
            else:
                m.tangkap(a, "belanja-tutup")
            m.jam.sleep(0.8)

    def kerja(self, dialog=None):
        """dialog: titik tombol "Belanja di HP" kalau dipanggil dari popup stok belum cukup."""
        m = self.m
        m.status = "restock"
        berhasil = False
        try:
            berhasil = self._belanja(dialog)
        finally:
            kini = m.jam.time()
            # Gagal bisa karena pembeli datang atau layar telat: coba lagi sebentar, makin sering gagal makin jarang.
            self.gagal = 0 if berhasil else self.gagal + 1
            self.lagi = kini + (30 if berhasil else min(300, 20 * 2 ** self.gagal))
            if berhasil:
                self.sudah.update({t: kini for t in self.tipis})
            self._tutup()

    def _cari_stok(self, a):
        """Titik ikon STOK di baris bawah. Letaknya berubah menurut versi game dan buka/tutupnya warung."""
        terbaik = (0.0, None)
        for n in ("stok", "baru stok"):
            x, y, t = self.m.bawaan.judul_[n]
            r = abu(a[y - 10:y + t.shape[0] + 10, 1150:2350])
            for x0 in range(0, r.shape[1] - t.shape[1], 60):
                terbaik = max(terbaik, (cari_teks(r[:, x0:x0 + t.shape[1] + 64], t),
                                        (1150 + x0 + 32 + t.shape[1] // 2, y - 60)))
        return terbaik[1] if terbaik[0] > 0.75 else None

    def _buka_hp(self, dialog):
        """Sampai ke halaman Belanja Online. True kalau berhasil."""
        m, b = self.m, self.m.bawaan
        if dialog:
            m.catat("stok belum cukup buat buka warung, belanja dulu", True)
            m.hp.ketuk(*dialog)
            return self._tunggu(lambda a: b.ada_judul(a, "belanja")) is not None
        a = m._frame()
        if a is None or m.pembaca.pesanan(a) != []:
            return False                                # keburu ada pembeli
        p = self._cari_stok(a)
        if p is None:
            m.catat("tombol STOK tidak ketemu, restock dilewati", True)
            m.tangkap(a, "stok-tak-ketemu")
            return False
        m.catat("stok menipis, buka belanja")
        m.hp.ketuk(*p)
        siap = lambda a: b.ada_judul(a, "belanja") or b.tombol(a, ["Belanja lewat HP"]) or b.belanja_hijau(a)
        a = self._tunggu(siap, 4)
        if a is None:
            return False
        if b.ada_judul(a, "belanja"):
            return True
        t = b.tombol(a, ["Belanja lewat HP"])
        m.hp.ketuk(*(t["Belanja lewat HP"] if t else b.belanja_hijau(a)))
        return self._tunggu(lambda a: b.ada_judul(a, "belanja")) is not None

    def _di(self, *judul):
        """Syarat _tunggu: salah satu judul ini terlihat, di letak lama atau baru."""
        b = self.m.bawaan
        return lambda a: any(b.ada_judul(a, n) for j in judul for n in (j, "baru " + j) if n in b.judul_)

    def _lanjut(self, judul):
        """Tombol kuning lebar di halaman checkout/kurir, di mana pun letaknya, lalu tunggu `judul`."""
        m, b = self.m, self.m.bawaan
        m.jam.sleep(0.3)
        a = m._frame()
        k = [q for q in (b.kotak_kuning(a) if a is not None else []) if q[2] - q[0] > 260 and q[1] > 500]
        if not k:
            if a is not None:
                m.tangkap(a, "belanja-tanpa-tombol")
            return None
        x0, y0, x1, y1 = max(k, key=lambda q: q[1])
        m.hp.ketuk((x0 + x1) // 2, (y0 + y1) // 2)
        return self._tunggu(self._di(judul))

    def _belanja(self, dialog=None):
        m, b = self.m, self.m.bawaan
        if not self._buka_hp(dialog):
            return False
        m.jam.sleep(0.4)
        a = m._frame()
        saldo = self.saldo(a)
        if not saldo:
            m.tangkap(a, "saldo-tak-terbaca")
            return False
        batas = min(saldo * m.cfg["restock_maks_persen_uang"] // 100, saldo - ONGKIR)
        jumlah = self._isi_keranjang(self._ke_atas(a), batas)
        a = m._frame()
        if a is not None:
            self._ke_atas(a)                            # belanja berikutnya mulai dari atas lagi
        if not jumlah:
            m.catat("restock batal: uang belum cukup atau tidak ada yang perlu dibeli", True)
            return False
        self._ketuk(1585, 735)                          # Checkout
        if self._tunggu(self._di("checkout")) is None:
            return False
        if self._lanjut("kurir") is None or self._lanjut("bayar?") is None:     # kurir bawaan game
            return False
        m.jam.sleep(0.4)
        a = m._frame()
        # Dicek sebelum memilih neobank: di tampilan baru ketukan itu bisa langsung membayar.
        total = b.rupiah(kuning(potong(a, 880, 300, 1120, 350))) if a is not None else None
        # Ongkir belum masuk hitungan keranjang (kurir Cepat dua kali lipatnya).
        if total is None or total > min(saldo, max(0, batas) + 3 * ONGKIR):
            if a is not None:
                m.tangkap(a, "bayar-tak-wajar")
            m.catat(f"restock dibatalkan, total {total} tidak wajar untuk saldo {saldo}", True)
            return False
        self._ketuk(696, 505)                           # neobank
        a = self._tunggu(lambda a: b.ada_judul(a, "belanja") or b.tombol(a, ["Ya, bayar"]))
        if a is None:
            return False
        if not b.ada_judul(a, "belanja"):
            m.hp.ketuk(*b.tombol(a, ["Ya, bayar"])["Ya, bayar"])
        m.catat(f"restock {jumlah} barang, Rp{total}", True)
        m.jam.sleep(1.5)
        return True


class StokKurang:
    """Popup "Stok belum cukup": game menolak buka warung selama ada barang yang stoknya di bawah 2."""
    nama = "stok kurang"

    def __init__(self, mesin):
        self.m = mesin

    def kenal(self, a):
        b = self.m.bawaan
        self.titik = b.cari_judul(a, "belanja di hp", 20, 60) if b.ada_judul(a, "stok kurang") else None
        return self.titik is not None

    def kerja(self, a):
        m = self.m
        kini = m.jam.time()
        if not m.cfg["restock"]:
            m.status = "stok belum cukup, kamu yang belanja"
            m.jam.sleep(0.5)
        elif kini >= m.belanja.lagi:
            m.belanja.kerja(self.titik)
            m.belanja.tunda_buka = m.jam.time() + 20
        else:                               # barusan belanja: tutup popupnya, kurirnya butuh waktu
            m.status = "menunggu kurir"
            m.hp.ketuk(self.titik[0] - 304, self.titik[1])
            m.belanja.tunda_buka = kini + 20
            m.jam.sleep(0.8)
