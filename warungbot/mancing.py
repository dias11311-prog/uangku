"""Minigame Memancing di Sungai.

Fase: bidik (lama tahan = jarak, posisi jari = kiri-kanan), tunggu, ketuk saat
tanda seru, lalu tahan-lepas supaya tegangan senar tetap di zona hijau.
Koordinat di berkas ini memakai skala 1600x720 (layar asli dibagi 1,5).
"""
import json
import os

import numpy as np

from baca import potongan

S = 1.5
POROS_X, CAKRAWALA, Y_DEKAT = 901, 330, 566        # titik hilang perspektif dan garis 4 m
# lama tahan (detik) -> tinggi cincin bidik di layar, diukur dari rekaman
TAHAN = ((0.0, 566), (0.10, 558), (0.16, 548), (0.26, 523), (0.36, 513), (0.46, 504), (0.54, 493),
         (0.61, 484), (0.68, 478), (0.75, 466), (0.85, 459), (0.95, 447), (1.05, 442), (1.12, 437), (1.27, 426))
NAIK, TURUN = 420, 380                              # laju tegangan (px layar asli per detik)
TEGANG_KIRI, TEGANG_AMAN, TEGANG_KANAN = 925, 1195, 1424
LEBAR_BIDIK = (500, 545)                            # lebar tulisan "Tahan layar untuk membidik"


BENTUK = 0.65                                       # kemiripan minimal bulatan ikan di tampilan baru
# Yang dibaca selagi menunggu ikan: baris tulisan dan panel tegangan. Letaknya bisa geser sedikit.
PETAK_BIDIK = [(560, 800, 370, 1780)]               # airnya saja, selagi mengikuti cincin bidik
PETAK_CEPAT = [(383, 438, 780, 1500), (470, 582, 850, 1430)]


class Mancing:
    nama = "mancing"

    def __init__(self, mesin):
        self.m = mesin
        self.berkas = os.path.join(mesin.folder, "pancing2.json")
        try:
            with open(self.berkas) as f:
                self.gain = min(1.6, max(0.6, float(json.load(f)["gain"])))
        except (OSError, ValueError, KeyError, TypeError):
            self.gain = 1.0
        self.gagal = 0
        self.foto = {}
        self.laju, self.tunda, self.lama = 1.0, 0.0, None    # gerak cincin dibanding rekaman lama, dipelajari tiap lemparan
        self.jauh = None                    # sejak kapan semua bulatan di luar jangkauan
        self.incar, self.abaikan = 0, 0.0   # lemparan beruntun ke bulatan emas yang belum kena

    def kenal(self, a):
        return self.m.bawaan.ada_judul(a, "mancing")

    # ---------- baca ----------
    @staticmethod
    def fase(a):
        r = a[383:438, 780:1500].astype(np.int16)
        if Mancing.tegangan(a) is not None:
            return "tarik"
        putih = r.min(2) > 225
        emas = (r[..., 0] > 230) & (r[..., 1] > 170) & (r[..., 2] < 120)
        # Yang dihitung lebar tulisan, bukan isinya.
        lebar = lambda m: int(np.ptp(np.where(m.sum(0) > 1)[0])) if (m.sum(0) > 1).sum() > 20 else 0
        e, p = lebar(emas[:, 120:620]), lebar(putih)
        if 308 < e < 360:
            return "ketuk"
        if e > 60:
            return "pesan"
        if LEBAR_BIDIK[0] < p < LEBAR_BIDIK[1]:
            return "bidik"
        return "tunggu"

    @staticmethod
    def tegangan(a):
        """Posisi penanda tegangan senar (x layar asli), None kalau panelnya tidak ada."""
        for y in (510, 490, 530, 472, 548):
            r = a[y:y + 32, 850:1430].astype(np.int16)
            hijau = (r[..., 1] > 170) & (r[..., 0] < 130)
            if hijau.sum() < 1500:
                continue
            merah = (r[..., 0] > 220) & (r[..., 1] < 140) & (r[..., 2] < 150)
            x = np.where((r.min(2) > 215).sum(0) > 20)[0]
            if merah.sum() >= 800 and len(x):
                return 850 + float(x.mean())
        return None

    @staticmethod
    def energi(a):
        r = a[294, 552:908].astype(np.int16)
        hijau = np.where((r[:, 1] > 150) & (r[:, 0] < 140))[0]
        # Batangnya berubah warna saat rendah, jadi ujung isi dicari lewat terang.
        terang = np.where(r.max(1) > 120)[0]
        x = hijau if len(hijau) else terang
        return (int(x[-1]) + 1) / 356 if len(x) else 0.0

    @staticmethod
    def ikan(a):
        """Bayangan ikan di air: [(x, y)] skala 1600x720."""
        k = 4
        b = a[588:894, 440:1750].astype(np.float32)
        t, l = b.shape[0] // k, b.shape[1] // k
        b = b[:t * k, :l * k].reshape(t, k, l, k, 3).mean((1, 3))
        g = b.mean(2)
        yy, xx = np.mgrid[:t, :l]
        tangan = (yy * k + 588 > 765) & (abs(xx * k + 440 - 1230) < 330)
        bukan_air = tangan | (b[..., 0] - b[..., 2] > 62) | (g < 38) | (b.min(2) > 185)
        integral = lambda m: np.pad(m, ((1, 0), (1, 0))).cumsum(0).cumsum(1)

        def kotak_rata(m, r):
            """Rata-rata kotak (2r+1)^2, tepi dipotong."""
            i = integral(np.pad(m, r, mode="edge"))
            d = 2 * r + 1
            return (i[d:, d:] - i[:-d, d:] - i[d:, :-d] + i[:-d, :-d]) / d ** 2
        dalam, luar = kotak_rata(g, 3), (kotak_rata(g, 8) * 289 - kotak_rata(g, 5) * 121) / 168
        kotor = kotak_rata(bukan_air.astype(np.float32), 5)
        ragam = kotak_rata(g * g, 3) - dalam ** 2
        skor = np.where((kotor < 0.02) & (ragam < 90), luar - dalam, 0)
        hasil = []
        while len(hasil) < 6:
            y, x = np.unravel_index(int(skor.argmax()), skor.shape)
            if skor[y, x] < 16:
                break
            hasil.append(((440 + (x + .5) * k) / S, (588 + (y + .5) * k) / S))
            skor[max(0, y - 9):y + 10, max(0, x - 9):x + 10] = 0
        return hasil

    @staticmethod
    def istimewa(a):
        """Bulatan emas/kuning/pink di air: [(x, y)] skala 1600x720, yang terbesar dulu.

        Belum pernah ada rekamannya, jadi syaratnya: warnanya mencolok dan dikelilingi air.
        """
        k = 4
        b = a[588:894, 440:1750].astype(np.float32)
        t, l = b.shape[0] // k, b.shape[1] // k
        b = b[:t * k, :l * k].reshape(t, k, l, k, 3).mean((1, 3))
        r, g, u = b[..., 0], b[..., 1], b[..., 2]
        yy, xx = np.mgrid[:t, :l]
        tangan = (yy * k + 588 > 765) & (abs(xx * k + 440 - 1230) < 330)
        emas = (r > 165) & (g > 115) & (r - u > 75) & (g - u > 35)
        pink = (r > 165) & (r - g > 45) & (u - g > 5)
        warna = (emas | pink) & ~tangan
        air = ~tangan & ~warna & (r - u < 45)
        hasil = []
        for x, y, p in potongan(warna):
            h, w = p.shape
            if not (7 <= w <= 60 and 3 <= h <= 40 and 0.7 < w / h < 6 and p.sum() >= 20):
                continue
            y0, y1, x0, x1 = y - 4, y + h + 4, x - 4, x + w + 4
            if y0 < 0 or x0 < 0 or y1 > t or x1 > l:
                continue
            tepi = np.ones((h + 8, w + 8), bool)
            tepi[3:-3, 3:-3] = False
            if air[y0:y1, x0:x1][tepi].mean() > 0.85:
                hasil.append((int(p.sum()), (440 + (x + w / 2) * k) / S, (588 + (y + h / 2) * k) / S))
        return [(x, y) for _, x, y in sorted(hasil, reverse=True)]

    @staticmethod
    def bulatan(a):
        """Bulatan ikan di tampilan baru: (gelap, istimewa), masing-masing [(x, y)] skala 1600x720.

        Semua bulatan sama besar, jadi dicari lewat bentuknya: piringan rata dikelilingi air (pelampung merah-putih tidak rata). Kemiripannya
        tidak tergantung siang atau malam. Yang istimewa condong ke kuning/emas atau pink dibanding airnya.
        """
        k, x0, y0 = 4, 360, 580
        b = a[y0:900, x0:1780].astype(np.float32)
        t, l = b.shape[0] // k, b.shape[1] // k
        b = b[:t * k, :l * k].reshape(t, k, l, k, 3).mean((1, 3))
        yy, xx = np.mgrid[-9:10, -9:10]
        jarak = np.hypot(xx, yy)
        dalam, luar = jarak < 4.6, (jarak > 6.3) & (jarak < 9)
        titik = [(y, x, True) for y, x in np.argwhere(dalam)] + [(y, x, False) for y, x in np.argwhere(luar)]
        n1, n2 = int(dalam.sum()), int(luar.sum())
        # Isi: r, g, b, terang; dan kuadratnya, supaya kemiripan bentuk bisa dihitung untuk semua letak sekaligus.
        isi = np.concatenate([b, b.mean(2, keepdims=True)], 2)
        h, w = t - 18, l - 18
        s1, s2 = np.zeros((h, w, 4), np.float32), np.zeros((h, w, 4), np.float32)
        q, q1 = np.zeros((h, w, 4), np.float32), np.zeros((h, w, 4), np.float32)
        for y, x, d in titik:
            v = isi[y:y + h, x:x + w]
            if d:
                s1 += v
                q1 += v * v
            else:
                s2 += v
            q += v * v
        n = n1 + n2
        ragam = np.maximum(q / n - ((s1 + s2) / n) ** 2, 4)
        beda = s1 / n1 - s2 / n2
        mirip = beda * np.sqrt(n1 * n2) / n / np.sqrt(ragam)        # korelasi dengan bentuk piringan, -1..1
        rata = (q1 / n1 - (s1 / n1) ** 2)[..., :3].max(2) < 500
        gelap = np.where(rata & (beda[..., 3] < -7), -mirip[..., 3], 0)
        kuning, pink = beda[..., 0] - beda[..., 2], beda[..., 0] - beda[..., 1]
        langka = np.where(rata & (beda[..., 0] > 25) & (np.maximum(kuning, pink) > 30), mirip[..., 0], 0)
        cy, cx = np.mgrid[:h, :w]
        langka[(y0 + (cy + 9.5) * k > 745) & (np.abs(x0 + (cx + 9.5) * k - 1200) < 400)] = 0   # warna kulit tangan

        def puncak(skor, batas):
            skor, hasil = skor.copy(), []
            while len(hasil) < 8:
                y, x = np.unravel_index(int(skor.argmax()), skor.shape)
                if skor[y, x] < batas:
                    return hasil
                hasil.append(((x0 + (x + 9.5) * k) / S, (y0 + (y + 9.5) * k) / S))
                skor[max(0, y - 9):y + 10, max(0, x - 9):x + 10] = 0
            return hasil
        return puncak(gelap, BENTUK), puncak(langka, BENTUK)

    @staticmethod
    def cincin(a):
        """Titik tengah cincin bidik, atau None."""
        # Hanya di atas gulungan pancing (warnanya mirip).
        r = a[560:755, 430:1750].astype(np.int16)
        m = (r[..., 0] > 205) & (r[..., 1] > 155) & (r[..., 1] < 228) & (r[..., 2] < 135) & \
            (r[..., 0] - r[..., 2] > 95)
        for x, y, p in potongan(m):
            h, w = p.shape
            if w >= 34 and 1.6 < w / h < 4.5:
                return (430 + x + w / 2) / S, (560 + y + h / 2) / S
        return None

    def cincin_baru(self, a, awal):
        """Cincin bidik dicari dari yang berubah jadi emas sejak sebelum layar ditahan."""
        c = self.cincin(a)
        if c:
            return c
        r, q = a[560:800, 370:1780].astype(np.int16), awal[560:800, 370:1780].astype(np.int16)
        m = (r[..., 0] > 190) & (r[..., 1] > 140) & (r[..., 0] - r[..., 2] > 70) & (np.abs(r - q).max(2) > 50)
        y, x = np.nonzero(m)
        if len(x) < 40:
            return None
        (x0, x1), (y0, y1) = np.percentile(x, (3, 97)), np.percentile(y, (3, 97))
        if not (30 < x1 - x0 < 260 and y1 - y0 < 110):
            return None
        return (370 + (x0 + x1) / 2) / S, (560 + (y0 + y1) / 2) / S

    # ---------- main ----------
    def bidik(self, a, ikan, x, t):
        """Tahan layar, ikuti cincinnya, geser jari sampai lurus ke ikan, lepas saat jaraknya pas.

        t: lama tahan menurut rekaman lama, dipakai selama cincinnya belum kelihatan.
        False kalau Android-nya tidak bisa menahan sambil membaca layar.
        """
        m, jam = self.m, self.m.jam
        waktu = lambda y: float(np.interp(-y, [-y for _, y in TAHAN], [t for t, _ in TAHAN]))
        mulai = jam.time()
        if not m.hp.mulai_tahan(x * S, 560 * S):
            return False
        telat = min(0.15, (jam.time() - mulai) * 0.6)       # perintah sampai ke game terlambat segini
        mulai += telat
        lepas, jejak, laju = mulai + self.tunda + self.laju * t, [], self.laju
        try:
            while jam.time() - mulai < 2.5:
                t1 = jam.time()
                if self.lama and lepas - telat - t1 < self.lama * 1.2:
                    jam.sleep(max(0, lepas - telat - t1))   # tidak sempat membaca layar sekali lagi
                    break
                b = m._frame(PETAK_BIDIK)
                lama = jam.time() - t1
                c = self.cincin_baru(b, a) if b is not None else None
                if c and CAKRAWALA + 40 < c[1]:
                    saat = t1 + lama * 0.4
                    jejak.append((saat, waktu(c[1])))
                    if len(jejak) > 1 and jejak[-1][1] - jejak[0][1] > 0.12:
                        laju = min(2.0, max(0.5, (saat - jejak[0][0]) / (jejak[-1][1] - jejak[0][1])))
                    lepas = saat + laju * (waktu(ikan[1]) - waktu(c[1]))
                    skala = (Y_DEKAT - CAKRAWALA) / (c[1] - CAKRAWALA)
                    asli = (c[0] - POROS_X) * skala         # arah cincin, diukur di garis terdekat
                    if abs(x - POROS_X) > 60 and 0.4 < asli / (x - POROS_X) < 2.5:
                        self.gain = min(1.6, max(0.6, 0.5 * self.gain + 0.5 * asli / (x - POROS_X)))
                    mau = (ikan[0] - POROS_X) * (Y_DEKAT - CAKRAWALA) / (ikan[1] - CAKRAWALA)
                    if abs(mau - asli) > 10:
                        x = min(max(x + (mau - asli) / self.gain, 300), 1160)
                        m.hp.geser_tahan(x * S, 560 * S)
                    if self.foto.get("mancing-bidik", 0) < 3:
                        self.simpan(b, "mancing-bidik", 3)
                sisa = lepas - telat - jam.time()
                if sisa < lama * 1.3 + 0.05:
                    jam.sleep(max(0, sisa))
                    break
        finally:
            m.hp.lepas(x * S, 560 * S)
        if jejak:
            self.laju, self.lama = laju, lama
            self.tunda = min(0.4, max(-0.2, jejak[-1][0] - laju * jejak[-1][1] - mulai))
            with open(self.berkas, "w") as f:
                json.dump({"gain": self.gain}, f)
        else:
            m.catat("cincin bidik tidak kelihatan, lemparan pakai hitungan")
            self.simpan(a, "mancing-tanpa-cincin")
        return True

    def simpan(self, a, alasan, kali=1):
        """Layar mancing mirip semua, jadi dibatasi per alasan, bukan per kemiripan."""
        if self.m.hp.baru and self.foto.get(alasan, 0) < kali:
            self.foto[alasan] = self.foto.get(alasan, 0) + 1
            self.m.tangkap(a, alasan, paksa=True)

    def lempar(self, a):
        m, cfg = self.m, self.m.cfg
        if m.hp.baru:
            gelap, langka = self.bulatan(a)
        else:
            gelap, langka = None, self.istimewa(a)
        if m.jam.time() < self.abaikan:
            langka = []
        if langka:
            self.incar += 1
            m.catat("ada bulatan emas/pink, itu yang diincar", self.incar == 1)
            m.tangkap(a, "mancing-emas")
            if self.incar >= 6:             # berkali-kali tidak kena: mungkin bukan ikan
                self.incar, self.abaikan = 0, m.jam.time() + 90
        ikan = langka[:1] or (self.ikan(a) if gelap is None else gelap)
        if not ikan:
            m.jam.sleep(0.3)
            return False
        # Ikan yang paling dekat ke tengah jangkauan paling mudah kena.
        jari = lambda i: POROS_X + ((i[0] - POROS_X) * (Y_DEKAT - CAKRAWALA) / (i[1] - CAKRAWALA)) / self.gain
        bisa = [i for i in ikan if 300 < jari(i) < 1160 and 428 < i[1] < 560]
        if not bisa:                        # melempar asal cuma membuang 5 energi: tunggu yang lebih dekat
            self.jauh = self.jauh or m.jam.time()
            if m.jam.time() - self.jauh < 6:
                m.jam.sleep(0.3)
                return False
            bisa = ikan
        self.jauh = None
        i = min(bisa, key=lambda i: abs(i[1] - 480))
        x = min(max(jari(i), 300), 1160)
        t = float(np.interp(-i[1], [-y for _, y in TAHAN], [t for t, _ in TAHAN]))
        t += (0, -0.08, 0.08)[self.gagal % 3] + cfg["mancing_geser_detik"]
        ms = int(1000 * max(0.06, t))
        m.catat(f"lempar pancing, tahan {ms} ms")
        if self.bidik(a, i, x, ms / 1000):
            return True
        proses = m.hp.tahan_latar(x * S, 560 * S, ms)
        c = self.cincin(m.hp.layar()) if ms > 450 else None
        m.hp.tunggu(proses)
        if c and abs(x - POROS_X) > 60 and CAKRAWALA + 60 < c[1]:
            asli = (c[0] - POROS_X) * (Y_DEKAT - CAKRAWALA) / (c[1] - CAKRAWALA)
            g = asli / (x - POROS_X)
            if 0.2 < g < 4:
                self.gain = 0.5 * self.gain + 0.5 * g
                with open(self.berkas, "w") as f:
                    json.dump({"gain": self.gain}, f)

    def tarik(self, a, waktu):
        m = self.m
        p = self.tegangan(a) - TURUN * (m.jam.time() - waktu)
        lama = (TEGANG_AMAN - max(p, TEGANG_KIRI - 60)) / NAIK
        if lama > 0.06:
            m.hp.tahan(1200, 850, int(1000 * min(lama, 0.7)))

    def kerja(self, a):
        m = self.m
        if not m.cfg["mancing"]:
            m.status = "mancing: kamu yang main (bot tidak ikut)"
            m.jam.sleep(0.5)
            return
        m.status = "mancing"
        sudah_lempar = False
        mulai = m.jam.time()
        cepat = None                        # sesudah melempar cukup baca tulisan dan panel tegangan
        while m.jalan and m.cfg["mancing"] and m.jam.time() - mulai < 120:
            waktu = m.jam.time()
            a = m._frame(cepat)
            if a is None or not self.kenal(a):
                return
            f = self.fase(a)
            if f == "ketuk":
                m.hp.ketuk(1200, 850)       # ikan langka lepas dalam sepersekian detik: ketuk dulu, sisanya nanti
                self.simpan(a, "mancing-gigit")
            elif f == "tarik":
                self.gagal = self.incar = 0
                self.tarik(a, waktu)
                self.simpan(a, "mancing-tarik")
            elif f == "bidik":
                if sudah_lempar:
                    return                          # satu lemparan selesai, putaran baru
                if self.energi(a) < m.cfg["mancing_energi_min"] / 100:
                    m.catat("energi menipis, berhenti mancing", True)
                    m.hp.ketuk(568, 409)            # tombol Selesai
                    m.jam.sleep(2)
                    return
                if self.lempar(a) is False:
                    return
                cepat = PETAK_CEPAT
                self.gagal += 1
                sudah_lempar = True
                m.jam.sleep(0.8)
            else:
                if f == "pesan" and cepat:
                    self.simpan(a, "mancing-pesan", 3)      # siapa tahu ini tulisan gigit yang belum dikenal
                m.jam.sleep(0.005)
