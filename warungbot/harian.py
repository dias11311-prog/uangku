"""Keseharian dari bangun sampai tidur: ikut kerja sampingan, ke warung, tutup, pulang, tidur.

Jalan ke tempat kerja memakai tombol "Ikuti" dari game. Joystick hanya dipakai menyusuri trotoar
Masjid - Warung - Rumah Warga - rumah, jadi tidak pernah menyeberang jalan.
Koordinat piksel layar 2400x1080.
"""
import numpy as np

from baca import kotak, mirip, potongan, ubah_ukuran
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


def _baris(m, tinggi):
    """Potongan baris berurutan yang True: [(awal, akhir)], paling sedikit `tinggi`."""
    y = np.where(m)[0]
    if not len(y):
        return []
    return [(int(q[0]), int(q[-1])) for q in np.split(y, np.where(np.diff(y) > 3)[0] + 1) if q[-1] - q[0] >= tinggi]


class Harian:
    nama = "harian"

    def __init__(self, mesin):
        self.m = mesin
        self.ikut = self.ada_kerja = 0.0
        self.diam = self.gulir = 0.0
        self.arah_gulir = 1
        self.tolak = 0                      # menit game sampai kapan tidak ikut kerja lagi
        self.jadwal, self.selesai = set(), set()        # kerja sampingan hari ini: (mulai, selesai) menit
        self.kunci = self.target = None     # kerjaan yang sedang diikuti / alasan izin dari warung
        self.target_sejak, self.izin_coba, self.dipindai = 0.0, {}, False
        self.luput, self.menyapa = [], -1e9
        self.gerak, self.arah, self.tekan = False, None, None
        self.di = self.gambar = self.tombol_lama = None
        self.coba = []
        self.asal = None                    # lokasi sebelum ini
        self.boleh = False
        self.disapa = []                    # gambar nama warga yang sudah disapa hari ini
        self.susur = [KANAN, 0.0]
        self.jejak = [None, 0.0, 0.0]       # (lokasi, tujuan), mulai, terakhir
        self.lapor = {}
        self.jam_akhir = None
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

    def daftar_kerja(self, a):
        """Isi panel KERJA SAMPINGAN: [(kunci, y tombol, "ikuti"/"nanti")]. Kunci = jam mulai & selesai."""
        r = a[190:720, 1870:2316].astype(np.int16)
        hijau = (np.abs(r[:, 330:, 0] - 48) < 30) & (np.abs(r[:, 330:, 1] - 152) < 28) & (np.abs(r[:, 330:, 2] - 72) < 28)
        hasil = []
        for y0, y1 in _baris(hijau.mean(1) > 0.14, 22):
            y = 190 + (y0 + y1) // 2
            # Barisnya rata kanan, jadi awal jamnya bergeser. Buang gambar jam, titik, dan strip.
            m = a[y - 16:y + 16, 1866:2070].max(2) > 140
            huruf = [p[2] for p in potongan(m) if 13 <= p[2].shape[0] <= 19][:8]
            s = "".join(self.m.bawaan.angka(k, "panel", 0.5) for k in huruf)
            kunci = None
            if len(s) >= 8 and s[:8].isdigit():
                m, k = int(s[:2]) * 60 + int(s[2:4]), int(s[4:6]) * 60 + int(s[6:8])
                kunci = (m, k) if m < k <= 1440 else None
            t = a[y + 26:y + 82:3, 1880:2300:6].astype(np.int16)
            kuning = ((t[..., 0] > 235) & (t[..., 1] > 185) & (t[..., 2] < 110)).mean()
            if kunci or kuning > 0.5:           # selain itu cuma daun yang kebetulan hijau
                hasil.append((kunci, y + 54, "ikuti" if kuning > 0.5 else "nanti"))
        return hasil

    def tombol_kanan(self, a):
        """Tombol kuning di pojok kanan bawah: (x, y, lebar)."""
        for x0, y0, x1, y1 in self.m.bawaan.kotak_kuning(a[840:1040, 1600:]):
            if x1 + 1600 > 2300 and x1 - x0 > 300:
                return 1600 + (x0 + x1) // 2, 840 + (y0 + y1) // 2, x1 - x0
        return None

    # ---------- jadwal ----------
    def rencana(self, t, jumat):
        """(boleh mulai kerja sampingan, tujuan) untuk jam game `t`."""
        c = self.m.cfg
        if t >= menit(c["jam_pulang"]):
            return False, "tidur"
        if t >= menit(c["jam_tutup"]):
            sepi = self.m.jam.time() - self.ada_kerja > 8
            return t <= menit(c["jam_kerja_terakhir"]), "tidur" if t >= 19 * 60 + 15 and sepi else None
        if jumat or t < menit(c["jam_berangkat"]):
            return True, None
        return True, "warung"

    def coret(self):
        """Kerjaan yang sedang diikuti tidak perlu didatangi lagi hari ini."""
        k = self.kunci or self.target
        if k:
            self.selesai.add(k)
        self.kunci = self.target = None

    def catat_jadwal(self, a):
        d = self.daftar_kerja(a)
        for kunci, _, _ in d:
            if kunci and kunci not in self.jadwal:
                self.jadwal.add(kunci)
                self.m.catat("kerja sampingan hari ini: %02d.%02d-%02d.%02d" % (*divmod(kunci[0], 60), *divmod(kunci[1], 60)))
        return d

    def gulir_daftar(self, naik):
        y = (440, 250) if naik else (250, 440)
        self.m.hp.seret(2090, y[0], 2090, y[1], 400)
        self.m.jam.sleep(0.7)

    def izin(self, a):
        """Dari warung: keluar sebentar kalau ada kerja sampingan yang sedang berlangsung."""
        m, c = self.m, self.m.cfg
        t, p = self.jam(a), m.energi.persen(a)
        if not (c["auto_harian"] and c["izin_kerja"]) or t is None or p is None or p < c["energi_min_kerja"]:
            return False
        if t > menit(c["jam_izin_terakhir"]) or m.belanja.sudah:       # menunggu kurir dulu
            return False
        k = next((k for k in sorted(self.jadwal - self.selesai) if k[0] < t <= k[1] - 30), None)
        if k is None:
            return False
        self.izin_coba[k] = self.izin_coba.get(k, 0) + 1
        if self.izin_coba[k] > 3:
            self.selesai.add(k)
            self.sekali("izin", "tidak bisa keluar warung untuk kerja sampingan, dilewati")
            return False
        m.catat("izin dari warung, ada kerja sampingan", True)
        self.target, self.target_sejak = k, m.jam.time()
        m.hp.ketuk(1490, 1000)
        m.jam.sleep(2)
        b = m._frame()
        if b is not None and m.pembaca.pesanan(b) is None and not m.modul[-1].kenal(b):
            m.tangkap(b, "izin-warung")
        return True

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
        # Paling dulu: warganya cuma sebentar di dekat kita. Berlaku juga waktu kamu yang jalan.
        mepet = m.cfg["auto_harian"] and (self.jam_akhir or 0) >= 21 * 60 + 20      # keburu tidur
        if not mepet and self.sapa(a):
            return
        if b.cari_judul(a, "berhenti", 25, 60):
            return self.mengikuti(a, kini)
        self.tombol_lama = None
        if not m.cfg["auto_harian"]:
            m.status = "di luar warung, kamu yang jalan"
            m.jam.sleep(0.05)
            return
        if kini < self.diam:
            m.jam.sleep(0.3)
            return
        lokasi, t = self.lokasi(a), self.jam(a)
        if lokasi is None or t is None:
            m.jam.sleep(0.1)                # sedang pindah tempat atau tertutup sesuatu
            return
        self.hari_baru(t)
        if lokasi != self.di:
            self.asal, self.di, self.tekan = self.di, lokasi, None
        boleh, tujuan = self.rencana(t, self.jumat(a))
        self.boleh = boleh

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

        daftar = self.catat_jadwal(a)
        if tujuan != "tidur" and daftar and not self.dipindai:
            self.dipindai = True            # sekali sehari: lihat juga yang di bawah daftar
            for naik in (True, True, False, False):
                self.gulir_daftar(naik)
                c = m._frame()
                if c is not None and self.lokasi(c):
                    self.catat_jadwal(c)
            return
        ikuti = next(((k, y) for k, y, s in daftar if s == "ikuti" and k not in self.selesai), None)
        if ikuti:
            self.gulir = kini
            if boleh:
                self.ada_kerja = kini
        if ikuti and boleh and self.tolak <= t:
            if p is not None and p < m.cfg["energi_min_kerja"]:
                self.sekali("lelah", f"energi {p}%, kerja sampingan dilewati")
                self.tolak = t + 60
                return
            self.coba = [w for w in self.coba if kini - w < 300] + [kini]
            if len(self.coba) > 4:
                self.sekali("ikuti", "sudah diikuti berkali-kali tapi kerjaannya tidak mulai")
                self.coba.clear()
                self.kunci = ikuti[0]
                self.coret()
                self.tolak = t + 60
                return
            m.catat("ikut kerja sampingan")
            m.hp.ketuk(2090, ikuti[1])
            self.ikut, self.kunci = kini, ikuti[0]
            m.jam.sleep(0.8)
            return
        if self.target:                     # sudah izin dari warung tapi tombolnya belum kelihatan
            if kini - self.target_sejak < 25:
                m.status = "mencari kerja sampingan di daftar"
                self.gulir_daftar(self.arah_gulir > 0)
                self.arah_gulir = -self.arah_gulir
                return
            self.kunci = None
            self.coret()

        if tujuan == "warung" and p is not None and p < 20:
            self.sekali("lemas", f"energi {p}%, warung tidak bisa dibuka")
            tujuan = None
        if lokasi == "sawah":
            self.sekali("sawah", "di sawah: pulangnya harus menyeberang, kamu yang jalan ya")
            m.jam.sleep(0.5)
            return
        if tujuan is None:
            m.status = f"menunggu kerja sampingan, jam {t // 60:02d}.{t % 60:02d}"
            if boleh and not ikuti and kini - self.gulir > 6 and \
                    any(k[0] <= t < k[1] for k in self.jadwal - self.selesai):
                self.gulir = kini
                self.gulir_daftar(self.arah_gulir > 0)
                self.arah_gulir = -self.arah_gulir
            elif m.cfg["sapa_warga"] and p is not None and p >= m.cfg["energi_min_susur"]:
                self.menyusuri(a, lokasi, kini)
            else:
                m.jam.sleep(0.5)
            return
        self.menuju(a, lokasi, tujuan, kini)

    def hari_baru(self, t):
        if self.jam_akhir is not None and t < self.jam_akhir - 60:
            self.disapa.clear()
            self.jadwal.clear()
            self.selesai.clear()
            self.izin_coba.clear()
            self.tolak, self.dipindai, self.target = 0, False, None
        self.jam_akhir = t

    def mau_kerja(self):
        """Tawaran kerja gratis diterima kalau memang sedang waktunya."""
        if self.ikut:
            return True
        e = self.m.energi.akhir
        return self.m.cfg["auto_harian"] and self.boleh and (e is None or e >= self.m.cfg["energi_min_kerja"])

    def baru_menyapa(self):
        return self.m.jam.time() - self.menyapa < 25

    def _sama(self, d, k):
        return abs(d.shape[1] - k.shape[1]) <= 6 and \
            mirip(ubah_ukuran(d, 24, k.shape[1])[:, 52:], k[:, 52:]) > 0.75

    def sapa(self, a):
        """Sapa warga di dekat Pak Misran yang belum disapa hari ini."""
        m = self.m
        p = self.tombol_kanan(a) if m.cfg["sapa_warga"] else None
        k = tulisan_tombol(a, *p[:2]) if p else None
        if k is None or k.shape[1] < 60 or mirip(k[:, :52], m.bawaan.sapa) < 0.7:
            return False
        if any(self._sama(d, k) for d in self.disapa):
            return False
        kini = m.jam.time()
        self.luput = [(d, w) for d, w in self.luput if kini - w < 40]
        if sum(self._sama(d, k) for d, _ in self.luput) >= 4:
            return False
        m.hp.ketuk(*p[:2])
        # Baru dicoret kalau obrolannya benar-benar terbuka.
        for _ in range(6):
            m.jam.sleep(0.2)
            b = m._frame()
            if b is not None and not m.modul[-1].lapang(b):
                self.disapa.append(k)
                self.menyapa = m.jam.time()
                m.catat(f"sapa warga (ke-{len(self.disapa)} hari ini)")
                return True
        self.luput.append((k, kini))
        return True

    def mengikuti(self, a, kini):
        """Game sedang menjalankan Pak Misran sendiri. Begitu tombol kerjanya muncul, tekan."""
        m = self.m
        m.status = "jalan ke tempat kerja sampingan"
        self.ada_kerja = kini
        if not self.ikut:
            self.ikut = kini
        p = self.tombol_kanan(a)
        kecil = abu(a[400:800:8, 800:1700:8])
        if p is None:
            self.tombol_lama = None
        else:
            # Tombol lebar = "Bantu ... (+Rp35.000)". Yang lain harus diam dulu: itu cuma dilewati.
            t = self.tombol_lama
            if t is None or np.median(np.abs(kecil - t[0])) > 3:
                t = self.tombol_lama = (kecil, kini)
            k = tulisan_tombol(a, *p[:2])
            kenal = k is not None and k.shape[1] >= 60 and mirip(k[:, :52], m.bawaan.sapa) >= 0.7
            if p[2] > 465 or (not kenal and kini - t[1] > 0.8):
                m.catat("sampai, mulai kerja")
                m.hp.ketuk(*p[:2])
                self.tombol_lama = None
                m.jam.sleep(0.8)
                return
        if kini - self.ikut > 120:
            m.catat("kelamaan di jalan, berhenti mengikuti", True)
            b = m.bawaan.cari_judul(a, "berhenti", 25, 60)
            m.hp.ketuk(*(b or (2090, 358)))
            self.ikut = 0.0
        m.jam.sleep(0.15)

    # ---------- joystick ----------
    def langkah(self, arah):
        """Joystick ditahan terus; yang berubah cuma arahnya."""
        self.gerak, self.arah = True, arah
        self.m.hp.tuas(*arah)
        self.m.jam.sleep(0.03)

    def mentok(self, a, kini):
        """True kalau joystick ditahan tapi gambarnya tidak bergeser."""
        kecil = abu(a[400:800:8, 800:1700:8])
        if self.gambar is None or np.median(np.abs(kecil - self.gambar[0])) > 3 or kini - self.gambar[2] > 2:
            self.gambar = [kecil, kini, kini]
            return False
        self.gambar[2] = kini
        return kini - self.gambar[1] > 1.2

    def menyusuri(self, a, lokasi, kini):
        """Selagi menunggu, mondar-mandir di trotoar supaya ketemu warga."""
        if lokasi == "rumah":
            self.menuju(a, lokasi, "warung", kini)
            return
        arah, sejak = self.susur
        if lokasi == "masjid" and arah != KIRI:
            arah, sejak = KIRI, kini
        elif kini - sejak > 25:
            arah, sejak = (KIRI if arah == KANAN else KANAN), kini
        self.susur = [arah, sejak]
        if self.mentok(a, kini):
            arah = (0.3, -0.95) if kini % 1.5 > 0.9 else arah
        self.langkah(arah)

    def menuju(self, a, lokasi, tujuan, kini):
        m, b = self.m, self.m.bawaan
        if self.jejak[0] != (lokasi, tujuan) or kini - self.jejak[2] > 8:
            self.jejak = [(lokasi, tujuan), kini, kini]
        self.jejak[2] = kini
        lama = kini - self.jejak[1]
        m.status = "jalan ke warung" if tujuan == "warung" else "jalan pulang"
        if lama > 60:
            self.sekali("nyasar", f"{m.status} tapi mentok di {lokasi}, tolong dibantu", 120)
            m.tangkap(a, "mentok")
            self.jejak = [None, 0.0, 0.0]
            self.diam = kini + 5
            return
        cari = {("warung", "warung"): "Masuk warung", ("warga", "tidur"): "Masuk rumah Pak Misran",
                ("rumah", "warung"): "Keluar rumah", ("rumah", "tidur"): "Tidur"}.get((lokasi, tujuan))
        if cari and self.tombol_kanan(a) and cari in b.tombol(a, [cari]):
            m.catat(cari.lower())
            m.hp.ketuk(*b.tombol(a, [cari])[cari])
            self.tekan = (kini, self.arah)
            if cari == "Tidur":
                self.diam = kini + 15
            m.jam.sleep(1.5)
            return
        if lokasi == "rumah":
            rute = RUMAH_KELUAR if tujuan == "warung" else RUMAH_KASUR
            self.langkah(rute[int(lama / 0.6) % len(rute)])
            return
        if self.tekan and kini - self.tekan[0] < 7 and self.tekan[1] in (KIRI, KANAN):
            # Kebablasan waktu menekan tombol pintu: mundur.
            self.langkah(KANAN if self.tekan[1] == KIRI else KIRI)
            return
        asal, tuju = LOKASI.index(lokasi), LOKASI.index("warung" if tujuan == "warung" else "rumah")
        arah = KIRI if tuju > asal else KANAN
        if cari:
            # Pintunya di layar ini: susuri trotoar, bolak-balik kalau kelewatan.
            awal = (KANAN, KIRI) if lokasi == "warung" and self.asal != "masjid" else (KIRI, KANAN)
            arah = awal[int(lama / 11) % 2]
        if (self.mentok(a, kini) and lama % 1.5 > 0.9) or (cari and lama % 3 > 2.6):
            arah = (0.3, -0.95)             # merapat ke pintu, menjauhi jalan raya
        self.langkah(arah)
