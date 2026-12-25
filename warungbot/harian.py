"""Keseharian dari bangun sampai tidur: ikut kerja sampingan, ke warung, tutup, pulang, tidur.

Jalan ke tempat kerja memakai tombol "Ikuti" dari game. Joystick hanya dipakai menyusuri trotoar
Masjid - Warung - Rumah Warga - rumah, jadi tidak pernah menyeberang jalan.
Koordinat piksel layar 2400x1080.
"""
import numpy as np

from baca import kotak, mirip, ubah_ukuran
from layar import abu

LOKASI = ("masjid", "warung", "warga", "rumah")     # urut dari ujung kanan trotoar ke kiri
KIRI, KANAN = (-0.86, -0.52), (0.91, 0.41)          # arah joystick yang sejajar trotoar
RUMAH_KELUAR = ((0.2, 1), (0, 1), (0, 1), (0.5, 1), (0, 1), (-0.5, 1))
RUMAH_KASUR = ((-0.65, -0.76), (-0.65, -0.76), (0.76, -0.65), (0.76, -0.65), (0.76, -0.65), (0, -1), (1, 0.2))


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
        self.ikut = self.ada_kerja = 0.0
        self.diam = self.gulir = 0.0
        self.arah_gulir = 1
        self.tolak = {}                     # menit game sampai kapan tidak ikut kerja lagi
        self.coba = []
        self.asal = None                    # lokasi sebelum ini
        self.boleh = False
        self.disapa = []                    # gambar nama warga yang sudah disapa hari ini
        self.susur = [KANAN, 0]
        self.jejak = [None, 0, 0.0]         # lokasi, langkah di sana, mulai
        self.lapor = {}
        self.lama = self.jam_akhir = None
        self.di_warung = self.masuk = 0.0
        self.tutup_coba = [0, 0.0]

    # ---------- baca layar ----------
    def jam(self, a):
        """Jam game dalam menit, None kalau tidak terbaca (layar redup, tertutup popup)."""
        r = a[50:112, 100:300].astype(np.int16)
        s = self.m.bawaan.angka(r.min(2) > 190)
        if len(s) != 4 or not s.isdigit() or int(s[:2]) > 23 or int(s[2:]) > 59:
            return None
        return int(s[:2]) * 60 + int(s[2:])

    def jumat(self, a):
        return self.m.bawaan.ada_judul(a, "jumat")

    def lokasi(self, a):
        return next((n for n in (*LOKASI, "sawah") if self.m.bawaan.ada_judul(a, "di " + n)), None)

    @staticmethod
    def panel(a):
        """Tombol kuning "Ikuti" di daftar kerja sampingan, atau None."""
        r = a[200:720:4, 1870:2310:4].astype(np.int16)
        k = ((r[..., 0] > 235) & (r[..., 1] > 185) & (r[..., 2] < 110)).mean(1) > 0.75
        y = np.where(k)[0]
        if len(y) < 8:
            return None
        y = y[:np.where(np.diff(y) > 2)[0][0] + 1] if (np.diff(y) > 2).any() else y
        return (2090, int(200 + 4 * y.mean())) if len(y) >= 8 else None

    def tombol_kanan(self, a):
        """Tombol kuning di pojok kanan bawah: (x, y)."""
        for x0, y0, x1, y1 in self.m.bawaan.kotak_kuning(a):
            if y0 > 850 and x1 > 2300 and x1 - x0 > 300:
                return (x0 + x1) // 2, (y0 + y1) // 2
        return None

    # ---------- jadwal ----------
    def rencana(self, t, jumat):
        """(boleh mulai kerja sampingan, tujuan) untuk jam game `t`."""
        c = self.m.cfg
        buka, tutup = menit(c["jam_berangkat"]), menit(c["jam_tutup"])
        if t >= menit(c["jam_pulang"]):
            return False, "tidur"
        if t >= tutup:
            sepi = self.m.jam.time() - self.ada_kerja > 8
            return t <= menit(c["jam_kerja_terakhir"]), "tidur" if t >= 19 * 60 + 15 and sepi else None
        if jumat:
            return True, None
        if t < buka:
            return t <= menit("07.50"), None
        return False, "warung"

    def sudah_tutup(self, a):
        """True kalau warung jangan dibuka lagi hari ini."""
        t = self.jam(a) if self.m.cfg["auto_harian"] else None
        return t is not None and t >= menit(self.m.cfg["jam_tutup"])

    def sekali(self, kunci, teks, jeda=600):
        kini = self.m.jam.time()
        if kini - self.lapor.get(kunci, -1e9) > jeda:
            self.lapor[kunci] = kini
            self.m.catat(teks, True)

    # ---------- di dalam warung ----------
    def tutup(self, a):
        """Dipanggil selagi tidak ada pembeli. True kalau sedang menutup warung."""
        if not self.sudah_tutup(a):
            self.tutup_coba[0] = 0
            return False
        kini = self.m.jam.time()
        if self.tutup_coba[0] >= 3:
            self.sekali("tutup", "sudah jam tutup tapi warung tidak mau tutup, tolong tutup sendiri")
            return False
        if kini - self.tutup_coba[1] < 6:
            return False
        p = self.m.bawaan.tombol(a, ["Tutup Warung"]).get("Tutup Warung")
        if not p:
            return False
        self.tutup_coba = [self.tutup_coba[0] + 1, kini]
        self.m.catat("sudah jam tutup, tutup warung")
        self.m.hp.ketuk(*p)
        self.m.jam.sleep(1.5)
        b = self.m._frame()
        if b is not None:
            self.m.tangkap(b, "tutup-warung")
        return True

    def warung_belum_buka(self, a):
        m, kini = self.m, self.m.jam.time()
        t = self.jam(a)
        if t is None:
            m.jam.sleep(0.3)
            return
        if kini - self.di_warung > 6:
            self.di_warung = kini - 1e-3
            self.masuk = kini
        if self.rencana(t, self.jumat(a))[1] == "warung":
            m.status = "di warung, menunggu bisa dibuka"
        elif kini - self.masuk > 2:
            m.catat("keluar warung")
            m.hp.ketuk(1490, 1000)
            m.jam.sleep(2)
        self.di_warung = kini
        m.jam.sleep(0.5)

    # ---------- di luar ----------
    def kerja(self, a):
        m, b, kini = self.m, self.m.bawaan, self.m.jam.time()
        if kini < self.diam:
            m.jam.sleep(0.4)
            return
        lokasi, t = self.lokasi(a), self.jam(a)
        if lokasi is None or t is None:
            m.jam.sleep(0.2)                # sedang pindah tempat atau tertutup sesuatu
            return
        if self.jam_akhir is not None and t < self.jam_akhir - 60:      # sudah ganti hari
            self.tolak.clear()
            self.disapa.clear()
        self.jam_akhir = t
        if self.jejak[0] and lokasi != self.jejak[0][0]:
            self.asal = self.jejak[0][0]
        jumat = self.jumat(a)
        boleh, tujuan = self.rencana(t, jumat)
        self.boleh = boleh

        if b.cari_judul(a, "berhenti", 25, 60):
            return self.mengikuti(a, kini)
        self.lama = None
        if b.cari_judul(a, "kerja kecil", 90, 10):
            m.hp.ketuk(2319, 164)           # daftar kerja sedang diciutkan
            self.ada_kerja = kini
            m.jam.sleep(0.8)
            return

        p = m.energi.akhir = m.energi.persen(a, True)
        # Malam cukup sampai rumah: isi energi hanya kalau jalannya bakal pelan.
        batas = m.cfg["energi_min"] if tujuan != "tidur" else 21 if lokasi != "rumah" else 0
        if p is not None and p <= batas and kini >= m.energi.lagi:
            m.energi.kerja()
            return
        ikuti = self.panel(a)
        if ikuti:
            self.gulir = kini
        if tujuan != "tidur" and self.sapa(a):
            return
        if ikuti and boleh and self.tolak.get("sampai", 0) <= t:
            self.ada_kerja = kini
            if p is not None and p >= m.cfg["energi_min_kerja"]:
                self.coba = [w for w in self.coba if kini - w < 300] + [kini]
                if len(self.coba) > 4:
                    self.tolak["sampai"] = t + 180
                    self.sekali("ikuti", "sudah diikuti berkali-kali tapi kerjaannya tidak mulai")
                    return
                m.catat("ikut kerja sampingan")
                m.hp.ketuk(*ikuti)
                self.ikut = kini
                m.jam.sleep(1.0)
                return
            self.sekali("lelah", f"energi {p}%, kerja sampingan dilewati")
            self.tolak["sampai"] = t + 60
            return

        if tujuan == "warung" and p is not None and p < 20:
            self.sekali("lemas", f"energi {p}%, warung tidak bisa dibuka")
            tujuan = None
        if tujuan is None or (tujuan == "tidur" and lokasi == "sawah"):
            if lokasi == "sawah":
                self.sekali("sawah", "di sawah: pulangnya harus menyeberang, kamu yang jalan ya")
            m.status = f"menunggu kerja sampingan, jam {t // 60:02d}.{t % 60:02d}"
            if not ikuti and kini - self.gulir > 4:
                self.gulir = kini           # kerja lain ada di bawah daftar
                y = (440, 250) if self.arah_gulir > 0 else (250, 440)
                self.arah_gulir = -self.arah_gulir
                m.hp.seret(2090, y[0], 2090, y[1], 400)
            if m.cfg["sapa_warga"] and lokasi != "sawah" and p is not None and p >= m.cfg["energi_min_susur"]:
                self.menyusuri(a, lokasi)
            else:
                m.jam.sleep(0.5)
            return
        if lokasi == "sawah":
            self.sekali("sawah", "di sawah: pulangnya harus menyeberang, kamu yang jalan ya")
            m.jam.sleep(1)
            return
        self.menuju(a, lokasi, tujuan)

    def mau_kerja(self):
        """Tawaran kerja gratis diterima kalau memang sedang waktunya."""
        e = self.m.energi.akhir
        return bool(self.ikut) or (self.boleh and (e is None or e >= self.m.cfg["energi_min_kerja"]))

    def sapa(self, a):
        """Sapa warga di dekat Pak Misran yang belum disapa hari ini."""
        m = self.m
        p = self.tombol_kanan(a) if m.cfg["sapa_warga"] else None
        k = tulisan_tombol(a, *p) if p else None
        if k is None or k.shape[1] < 60 or mirip(k[:, :52], m.bawaan.sapa) < 0.7:
            return False
        for d in self.disapa:
            if abs(d.shape[1] - k.shape[1]) <= 6 and mirip(ubah_ukuran(d, 24, k.shape[1])[:, 52:], k[:, 52:]) > 0.75:
                return False
        self.disapa.append(k)
        m.catat(f"sapa warga (ke-{len(self.disapa)} hari ini)")
        m.hp.ketuk(*p)
        m.jam.sleep(1.2)
        return True

    def menyusuri(self, a, lokasi):
        """Selagi menunggu, mondar-mandir di trotoar supaya ketemu warga."""
        m = self.m
        if lokasi == "rumah":
            self.menuju(a, lokasi, "warung")
            return
        arah, n = self.susur
        if lokasi == "masjid" or n >= 45:
            arah, n = (KIRI if lokasi == "masjid" or arah == KANAN else KANAN), 0
        self.susur = [arah, n + 1]
        self.langkah((0.3, -0.95) if n % 9 == 8 else arah, 500)

    def mengikuti(self, a, kini):
        """Game sedang menjalankan Pak Misran sendiri."""
        m = self.m
        m.status = "jalan ke tempat kerja sampingan"
        self.ada_kerja = kini
        if not self.ikut:
            self.ikut = kini
        kecil = abu(a[400:800:8, 800:1700:8])
        diam = self.lama is not None and np.abs(kecil - self.lama).mean() < 4
        self.lama = kecil
        p = self.tombol_kanan(a)
        if p and diam:
            m.catat("sampai, mulai kerja")
            m.hp.ketuk(*p)
            self.lama = None
            m.jam.sleep(1.5)
        elif kini - self.ikut > 120:
            m.catat("kelamaan di jalan, berhenti mengikuti", True)
            m.hp.ketuk(2090, 358)
            self.ikut = 0.0
        m.jam.sleep(0.8)

    def langkah(self, arah, ms=600):
        self.m.hp.tuas(*arah, ms)

    def menuju(self, a, lokasi, tujuan):
        m, b = self.m, self.m.bawaan
        kini = m.jam.time()
        if self.jejak[0] != (lokasi, tujuan):
            self.jejak = [(lokasi, tujuan), 0, kini]
        n = self.jejak[1]
        self.jejak[1] += 1
        m.status = "jalan ke warung" if tujuan == "warung" else "jalan pulang"
        if n and n % 70 == 0:
            self.sekali("nyasar", f"{m.status} tapi mentok di {lokasi}, tolong dibantu", 120)
            m.tangkap(a, "mentok")
            m.jam.sleep(5)
        cari = {("warung", "warung"): "Masuk warung", ("warga", "tidur"): "Masuk rumah Pak Misran",
                ("rumah", "warung"): "Keluar rumah", ("rumah", "tidur"): "Tidur"}.get((lokasi, tujuan))
        p = b.tombol(a, [cari]).get(cari) if cari else None
        if p:
            m.catat(cari.lower())
            m.hp.ketuk(*p)
            self.jejak = [None, 0, kini]
            if cari == "Tidur":
                self.diam = kini + 15
            m.jam.sleep(2)
            return
        if lokasi == "rumah":
            rute = RUMAH_KELUAR if tujuan == "warung" else RUMAH_KASUR
            self.langkah(rute[n % len(rute)], 500)
            return
        asal, tuju = LOKASI.index(lokasi), LOKASI.index("warung" if tujuan == "warung" else "rumah")
        arah = KIRI if tuju > asal else KANAN
        if cari:
            # Pintunya di layar ini: susuri trotoar, bolak-balik kalau kelewatan.
            if lokasi == "warung":
                awal = (KIRI, KANAN) if self.asal == "masjid" else (KANAN, KIRI)
                arah = awal[(n // 24) % 2]
            else:
                arah = KIRI if (n // 24) % 2 == 0 else KANAN
            if n % 4 == 3:
                arah = (0.3, -0.95)         # merapat ke pintu, menjauhi jalan raya
        elif n % 9 == 8:
            arah = (0.3, -0.95)
        self.langkah(arah, 450 if cari else 1300)
