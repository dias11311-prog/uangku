"""Membaca layar game: kertas PESANAN dan rak barang. Hanya butuh numpy.

Semua koordinat dalam ukuran layar 2400x1080. Kalau game mengubah tata letak,
yang perlu diubah cukup blok TATA LETAK di bawah.
"""
import os
import re

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

# ---------- TATA LETAK ----------
LEBAR, TINGGI = 2400, 1080
SUDUT = 2.86                      # kemiringan kertas pesanan (derajat)
POROS = (1200, 275)
AREA_KERTAS = (930, 150, 1480, 800)
KUNING = (255, 236, 130)
TINGGI_JUDUL = 66                 # dari tepi atas kertas sampai garis pertama
KIRI_NAMA = 76                    # nama mulai setelah ikon
LEBAR_JUMLAH = 74                 # sisi kanan tempat "0/2", untuk menemukan baris
LEBAR_DUA_KOLOM = 440             # kertas selebar ini mungkin berisi dua kolom
CELAH_JUMLAH = 10                 # jarak maksimum antar angka ("11" cukup renggang)
# (panel, x tengah tiap kolom, y tengah tulisan nama tiap baris, jarak ikon di atas nama)
RAK = [
    ("dapur", (238, 418, 598, 779), (355, 496, 637, 777), 68),
    ("camilan", (1620, 1801, 1981, 2161), (355, 496, 637, 777), 68),
    ("pulsa", (372, 522, 671, 821, 970), (981,), 50),
]
PUTIH_AKTIF = 195                 # barang terkunci tulisannya redup (puncak ~145)
AMBANG_HURUF = (0.95, 0.86, 0.77, 0.68)  # dicoba bergantian, diambil yang paling cocok
COCOK_NAMA = 0.70
COCOK_LABEL = 0.62
# --------------------------------

H = 24


def kotak(m):
    ys, xs = np.where(m.any(1))[0], np.where(m.any(0))[0]
    if len(ys) == 0:
        return None
    return m[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]


def ubah_ukuran(a, h, w):
    """Rata-rata area, supaya hasil mengecilkan gambar tetap halus."""
    a = np.asarray(a, np.float32)
    n = 3
    y = ((np.arange(h * n) + 0.5) * a.shape[0] / (h * n)).astype(int)
    x = ((np.arange(w * n) + 0.5) * a.shape[1] / (w * n)).astype(int)
    return a[y][:, x].reshape(h, n, w, n).mean((1, 3))


def mirip(a, b):
    a, b = a - a.mean(), b - b.mean()
    d = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return float((a * b).sum()) / d if d else 0.0


def potongan(m):
    """Komponen tersambung (8 arah), urut dari kiri. Mengembalikan (x, y, masker)."""
    m = m.copy()
    hasil = []
    t, l = m.shape
    for x0 in range(l):
        for y0 in np.where(m[:, x0])[0]:
            if not m[y0, x0]:
                continue
            tumpuk, titik = [(int(y0), x0)], []
            m[y0, x0] = False
            while tumpuk:
                y, x = tumpuk.pop()
                titik.append((y, x))
                for j in range(max(0, y - 1), min(t, y + 2)):
                    for i in range(max(0, x - 1), min(l, x + 2)):
                        if m[j, i]:
                            m[j, i] = False
                            tumpuk.append((j, i))
            p = np.array(titik)
            y1, x1 = p.min(0)
            k = np.zeros(p.max(0) - (y1, x1) + 1, bool)
            k[p[:, 0] - y1, p[:, 1] - x1] = True
            hasil.append((int(x1), int(y1), k))
    return sorted(hasil, key=lambda h: h[0])


class Pembaca:
    def __init__(self, berkas=None):
        berkas = berkas or os.path.join(os.path.dirname(os.path.abspath(__file__)), "template.npz")
        self.nama, self.angka, self.label = [], [], {}
        with np.load(berkas) as d:
            for kunci in d.files:
                jenis, _, teks = kunci.split("|")
                a = d[kunci].astype(np.float32)
                if jenis == "label":
                    self.label.setdefault(teks, []).append(a / 15)
                else:
                    getattr(self, jenis).append((teks.replace("%", "/"), *a.shape, a))
        x0, y0, x1, y1 = AREA_KERTAS
        a = np.deg2rad(SUDUT)
        xx, yy = np.meshgrid(np.arange(x0, x1) - POROS[0], np.arange(y0, y1) - POROS[1])
        sy = -xx * np.sin(a) + yy * np.cos(a) + POROS[1]
        # Kertas miring naik ke kanan: y sumber turun saat x bertambah.
        sx = xx * np.cos(a) + yy * np.sin(a) + POROS[0]
        self._ix, self._iy = sx.astype(int), sy.astype(int)
        self._fx = (sx - self._ix)[..., None].astype(np.float32)
        self._fy = (sy - self._iy)[..., None].astype(np.float32)

    def _tegakkan(self, layar, b=slice(None), k=slice(None)):
        ix, iy, fx, fy = self._ix[b, k], self._iy[b, k], self._fx[b, k], self._fy[b, k]
        g = lambda j, i: layar[j, i].astype(np.float32)
        return (g(iy, ix) * (1 - fx) + g(iy, ix + 1) * fx) * (1 - fy) + \
               (g(iy + 1, ix) * (1 - fx) + g(iy + 1, ix + 1) * fx) * fy

    @staticmethod
    def _paling_mirip(m, daftar, toleransi):
        m = kotak(m)
        if m is None or m.shape[0] < 6:
            return None, 0.0, 0.0
        rasio = m.shape[1] / m.shape[0]
        skor, kecil = {}, {}
        for teks, h, w, t in daftar:
            if abs(np.log(rasio * h / w)) > toleransi:
                continue
            if (h, w) not in kecil:
                kecil[h, w] = ubah_ukuran(m, h, w)
            skor[teks] = max(skor.get(teks, -1), mirip(kecil[h, w], t))
        if not skor:
            return None, 0.0, 0.0
        urut = sorted(skor.items(), key=lambda s: -s[1])
        return urut[0][0], urut[0][1], urut[0][1] - (urut[1][1] if len(urut) > 1 else 0)

    def baca_nama(self, m):
        teks, skor, selisih = self._paling_mirip(m, self.nama, 0.13)
        return teks if skor >= COCOK_NAMA and selisih >= 0.04 else None

    def baca_jumlah(self, m, lengkap=False):
        """'1/3' -> (1, 3). None kalau tidak terbaca. lengkap: tulisan hijau, berarti n/n."""
        s = ""
        for _, _, k in potongan(m):
            if k.sum() < 12:
                continue
            c, skor, _ = self._paling_mirip(k, self.angka, 0.45)
            s += c if skor >= 0.6 else "?"
        if lengkap:
            r = re.search(r"/(\d{1,2})$", s)
            return (int(r[1]), int(r[1])) if r and int(r[1]) else None
        r = re.fullmatch(r"(\d{1,2})/(\d{1,2})", s)
        if not r:
            return None
        ada, minta = int(r[1]), int(r[2])
        return (ada, minta) if 0 < minta and ada <= minta else None

    def pesanan(self, layar):
        """None = kertas tidak ada; [] = menunggu pembeli; selain itu daftar baris."""
        # Cari letak kertas secara kasar dulu, baru bagian itu saja yang dibaca teliti.
        kasar = layar[self._iy[::4, ::4], self._ix[::4, ::4]].astype(np.int16)
        kasar = np.abs(kasar - np.array(KUNING, np.int16)).sum(2) < 60
        ys = np.where(kasar.sum(1) > 18)[0]
        if len(ys) < 8 or ys[0] > 17:
            return None
        putus = np.where(np.diff(ys) > 6)[0]
        y1 = ys[putus[0]] if len(putus) else ys[-1]
        xs = np.where(kasar[ys[0]:y1 + 1].mean(0) > 0.12)[0]
        if len(xs) < 20:
            return None
        k0 = max(0, xs[0] * 4 - 16)
        g = self._tegakkan(layar, slice(0, y1 * 4 + 24), slice(k0, xs[-1] * 4 + 20))
        beda = np.abs(g - np.array(KUNING, np.float32)).sum(2)
        kuning = beda < 50
        baris = np.where(kuning.sum(1) > 90)[0]
        if len(baris) < 40:
            return None
        putus = np.where(np.diff(baris) > 18)[0]
        atas, bawah = baris[0], baris[putus[0]] if len(putus) else baris[-1]
        if atas > 60 or bawah - atas < 40:
            return None
        isi = kuning[atas:bawah + 1].mean(0) > 0.25
        tengah = POROS[0] - AREA_KERTAS[0] - k0
        kiri = kanan = tengah
        # Ikon/tulisan bisa menutup beberapa kolom, jadi celah kecil dilompati.
        while kiri > 6 and isi[kiri - 6:kiri].any():
            kiri -= 1
        while kanan < len(isi) - 6 and isi[kanan + 1:kanan + 7].any():
            kanan += 1
        if kanan - kiri < 200:
            return None
        beda = beda[atas:bawah - 3, kiri:kanan + 1]
        if beda.shape[0] < 95:
            return []                       # kertas pendek: "Menunggu pembeli..."
        hijau = (g[..., 1] - g[..., 0] > 15)[atas:bawah - 3, kiri:kanan + 1] & (beda > 120)
        satu = self._satu_kolom(beda, hijau) or [
            {"nama": None, "gambar": None, "jumlah": None, "lengkap": False}]
        if beda.shape[1] < LEBAR_DUA_KOLOM or (satu and all(b["lengkap"] or (b["nama"] and b["jumlah"]) for b in satu)):
            return satu
        dua = self._dua_kolom(beda, hijau)
        return dua if sum(b["nama"] is not None for b in dua) > sum(b["nama"] is not None for b in satu) else satu

    def _dua_kolom(self, beda, hijau):
        """Pesanan banyak barang: dua kolom, jumlah di bawah nama."""
        t, l = beda.shape
        hasil = []
        for x0, x1 in ((KIRI_NAMA, l // 2 + 8), (l // 2 + KIRI_NAMA - 14, l - 7)):
            k = beda[:, x0:x1]
            ada = (k > 150).sum(1) > 0
            ada[:TINGGI_JUDUL] = False
            ys = np.where(ada)[0]
            if not len(ys):
                continue
            nama = []
            for g in np.split(ys, np.where(np.diff(ys) > 2)[0] + 1):
                if len(g) < 9:
                    continue
                m = k[g[0]:g[-1] + 1] > 150
                xs = np.where(m.any(0))[0]
                # Jumlah selalu di kiri; sisa ikon kolom sebelah dibuang lewat celah lebar.
                putus = np.where(np.diff(xs) > 22)[0]
                kanan = xs[putus[0]] + 1 if len(putus) else xs[-1] + 1
                lengkap = hijau[g[0]:g[-1] + 1, x0:x1].sum() > 40
                jumlah = self.baca_jumlah(m[:, xs[0]:kanan], lengkap)
                if jumlah is None and not lengkap:
                    nama.append((g[0], g[-1] + 1, kanan))
                    continue
                gbr = k[nama[0][0]:nama[-1][1], :max(n[2] for n in nama)] > 220 if nama else None
                hasil.append({"nama": self.baca_nama(gbr) if gbr is not None else None,
                              "gambar": kotak(gbr) if gbr is not None else None, "jumlah": jumlah,
                              "lengkap": bool(lengkap)})
                nama = []
        return hasil

    def _satu_kolom(self, beda, hijau):
        lebar = beda.shape[1]
        kolom = beda[:, lebar - LEBAR_JUMLAH:lebar - 7] > 150
        ada = kolom.any(1)
        ada[:TINGGI_JUDUL] = False
        hasil, y, tengah = [], 0, []
        while y < len(ada):
            if not ada[y]:
                y += 1
                continue
            y2 = y
            while y2 < len(ada) and ada[y2]:
                y2 += 1
            if y2 - y >= 9:
                c = (y + y2) // 2
                # Mulai dari kanan, ambil tulisan yang rapat (celah spasi nama lebih lebar).
                tinta = beda[y:y2, KIRI_NAMA:lebar - 7] > 150
                xs = np.where(tinta.any(0))[0]
                celah = np.where(np.diff(xs) > CELAH_JUMLAH)[0]
                x0 = xs[celah[-1] + 1] if len(celah) else xs[0]
                h = hijau[y:y2, KIRI_NAMA:lebar - 7]
                lengkap = h.sum() > 40
                jumlah = self.baca_jumlah(tinta[:, x0:xs[-1] + 1], lengkap)
                if lengkap:                 # centang ada di kiri angka, jangan ikut terbaca sebagai nama
                    x0 = min(x0, np.where(h.sum(0) > 1)[0][0])
                tengah.append((c, KIRI_NAMA + max(1, x0 - 4)))
                hasil.append({"nama": None, "gambar": None, "jumlah": jumlah, "lengkap": bool(lengkap)})
            y = y2
        for i, (c, kanan) in enumerate(tengah):
            # Nama bisa dua baris ("Garam / Segitiga Emas"): ambil sampai batas baris tetangga.
            atas = max(TINGGI_JUDUL, c - 40, (tengah[i - 1][0] + c) // 2 if i else 0)
            bawah = min(c + 40, (tengah[i + 1][0] + c) // 2 if i + 1 < len(tengah) else c + 40)
            for y0, y1 in ((max(TINGGI_JUDUL, c - 25), c + 25), (atas, bawah)):
                m = beda[y0:y1, KIRI_NAMA:kanan] > 220
                hasil[i].update(nama=self.baca_nama(m), gambar=kotak(m))
                if hasil[i]["nama"]:
                    break
        return hasil

    @staticmethod
    def _tulisan(a, ambang):
        """Ambil huruf putih di dalam label gelap, buang sisa gambar barang."""
        m = a > ambang
        bersih = np.zeros_like(m)
        for x, y, k in potongan(m):
            h, w = k.shape
            if not (y > 0 and y + h < m.shape[0] and y + h / 2 >= 8 and h <= 26 and w <= 45):
                continue
            y0, x0 = max(0, y - 3), max(0, x - 3)
            sekitar = a[y0:y + h + 3, x0:x + w + 3][~m[y0:y + h + 3, x0:x + w + 3]]
            if len(sekitar) and np.percentile(sekitar, 40) < 70:
                bersih[y:y + h, x:x + w] |= k & (k.sum() >= 6)
        # Label selalu di tengah: mulai dari tengah, berhenti di celah yang lebih lebar dari spasi.
        kolom = np.where(bersih.any(0))[0]
        if len(kolom) == 0:
            return None
        grup = np.split(kolom, np.where(np.diff(kolom) > 13)[0] + 1)
        g = min(grup, key=lambda g: abs(g[0] + g[-1] - m.shape[1]) - len(g))
        bersih = bersih[:, g[0]:g[-1] + 1]
        baris = np.where(bersih.any(1))[0]
        grup = np.split(baris, np.where(np.diff(baris) > 8)[0] + 1)
        g = max(grup, key=lambda g: bersih[g[0]:g[-1] + 1].sum())
        bersih = bersih[g[0]:g[-1] + 1]
        return kotak(bersih) if bersih.sum() >= 60 else None

    def rak(self, layar, titik=None):
        """Slot rak yang sudah terbuka: [{potong, x, y, panel}]; x, y = titik ketuk."""
        hasil = []
        for panel, kolom, baris, naik in RAK:
            setengah = min(np.diff(kolom)) // 2 - 3
            for y in baris:
                for x in kolom:
                    if titik and titik != (x, y - naik):
                        continue
                    a = layar[y - 24:y + 38, x - setengah:x + setengah].min(2)
                    if (a[10:40] > PUTIH_AKTIF).sum() < 40:
                        continue
                    hasil.append({"potong": a, "x": x, "y": y - naik, "panel": panel})
        return hasil

    def _skor_label(self, nama, a):
        """Geser tulisan `nama` di sekitar tengah label, ambil kecocokan tertinggi."""
        a = np.clip(a.astype(np.float32), 0, 230)
        skor = 0.0
        for t in self.label[nama]:
            th, tw = t.shape
            if tw > a.shape[1] or th > a.shape[0]:
                continue
            x0 = max(0, (a.shape[1] - tw) // 2 - 4)
            area = a[4:, x0:x0 + tw + 8]
            j = sliding_window_view(area, (th, tw)).reshape(-1, th * tw)
            j = j - j.mean(1, keepdims=True)
            v = (t - t.mean()).ravel()
            n = np.sqrt((j * j).sum(1) * (v * v).sum()) + 1e-6
            skor = max(skor, float((j @ v / n).max()))
        return skor

    def kenali_slot(self, r):
        """Nama barang di satu slot rak."""
        for ambang in AMBANG_HURUF:         # jalur cepat, cukup untuk hampir semua label
            m = self._tulisan(r["potong"], PUTIH_AKTIF * ambang)
            nama = self.baca_nama(m) if m is not None else None
            if nama and self._skor_label(nama, r["potong"]) >= 0.75:
                return nama
        nilai = sorted(((self._skor_label(n, r["potong"]), n) for n in self.label), reverse=True)
        return nilai[0][1] if nilai[0][0] >= COCOK_LABEL else None

    def masih_cocok(self, nama, layar, titik):
        """Pastikan slot yang diingat masih berisi barang itu dan sudah terbuka."""
        for r in self.rak(layar, titik):
            return self._skor_label(nama, r["potong"]) >= COCOK_LABEL
        return False

    def cari_di_rak(self, baris, rak):
        """Slot rak untuk satu baris pesanan, atau None."""
        if baris["nama"]:
            nilai = [(self._skor_label(baris["nama"], r["potong"]), r) for r in rak]
            batas, jarak = COCOK_LABEL, 0.08
        elif baris["gambar"] is not None:
            # Barang baru yang belum ada di template: bandingkan bentuk tulisannya langsung.
            a, nilai = baris["gambar"], []
            for r in rak:
                for ambang in AMBANG_HURUF:
                    b = self._tulisan(r["potong"], PUTIH_AKTIF * ambang)
                    if b is None or abs(np.log(a.shape[1] * b.shape[0] / a.shape[0] / b.shape[1])) > 0.13:
                        continue
                    w = max(4, round(H * a.shape[1] / a.shape[0]))
                    nilai.append((mirip(ubah_ukuran(a, H, w), ubah_ukuran(b, H, w)), r))
            batas, jarak = COCOK_NAMA, 0.08
        else:
            return None
        nilai.sort(reverse=True, key=lambda n: n[0])
        if not nilai or nilai[0][0] < batas:
            return None
        slot = nilai[0][1]
        if baris["nama"] and self.kenali_slot(slot) != baris["nama"]:
            return None          # slot itu lebih mirip barang lain
        lain = [n[0] for n in nilai if n[1] is not slot]
        return slot if not lain or nilai[0][0] - lain[0] >= jarak else None
