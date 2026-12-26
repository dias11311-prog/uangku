"""Angkut Material Mang Ujang: jatuhkan sak semen tepat di tengah gerobak.

Dari rekaman (piksel 2400x1080): sak berayun lurus bolak-balik di x 571..1831 dengan laju tetap,
sekitar 950 piksel/detik lalu makin cepat tiap sak yang masuk. Setelah layar diketuk ia jatuh tegak
lurus, dan sak berikutnya mulai dari titik yang sama. Gerobak selalu berhenti di tengah x 1200;
enam sak = penuh dan gerobaknya berganti. Sak yang menumpuk terlalu miring ambruk (-2).

Ketukan sampai ke game terlambat sekian milidetik, beda tiap HP. Telatnya diukur dari tempat sak
mendarat, lalu dipakai (dan disimpan) untuk ketukan berikutnya.
"""
import json
import os

import numpy as np

from sampingan import Lomba, iris

KIRI, KANAN, TENGAH = 571, 1831, 1203
LEBAR_CAP = 136                         # lebar label biru "SEMEN"
Y_GANTUNG = (424, 444)
Y_GANTUNG_BARU, LEBAR_CAP_BARU = (440, 462), 129    # tampilan baru: sak lebih rendah dan ikut miring
TEBAKAN = (0.2, 0.0, 0.4, -0.2)         # telat awal, dalam detik, sebelum pernah terukur


def biru(r):
    return (r[..., 2] > 125) & (r[..., 0] < 70) & (r[..., 1] < 120) & (r[..., 2] - r[..., 0] > 70)


def gantung(a, baru=False):
    """x tengah sak yang masih tergantung, atau None. baru: tampilan game sejak akhir Desember."""
    y, lebar, beda, tebal = (Y_GANTUNG_BARU, LEBAR_CAP_BARU, 12, 6) if baru else (Y_GANTUNG, LEBAR_CAP, 10, 4)
    k = np.flatnonzero(biru(iris(a, 480, y[0], 1920, y[1])).sum(0) >= tebal)
    if len(k) < 40 or abs(k[-1] - k[0] + 1 - lebar) > beda:
        return None
    return 480 + (k[0] + k[-1]) / 2


def jatuhan(a):
    """Label sak di bawah gantungan (jatuh atau bertumpuk), paling atas dulu: [(x, y)]."""
    m = biru(iris(a, 780, 460, 1640, 900)[::2, ::2])
    hasil, sisa = [], m.copy()
    for y in range(0, m.shape[0] - 6):
        if sisa[y].sum() < 20:
            continue
        # Label bisa miring sedikit: kumpulkan setinggi satu label dari baris pertama yang terisi.
        pita = sisa[y:y + 16]
        k = np.flatnonzero(pita.any(0))
        if abs(k[-1] - k[0] + 1 - LEBAR_CAP / 2) <= 10:
            hasil.append((780 + float(k[0] + k[-1]), 460 + 2 * y + 13))
        sisa[y:y + 16] = False
    return hasil


def ada_gerobak(a):
    """Gerobak sudah berhenti di tempatnya: ujung kirinya papan, di luarnya tanah."""
    papan, tanah = (iris(a, x, 886, x + 14, 894).reshape(-1, 3).mean(0) for x in (1006, 964))
    return bool(papan[0] - papan[2] > 55 and papan[1] < 115 and tanah[1] > 118)


def lipat(u):
    """Jarak tempuh sejak x=KIRI ke arah kanan -> letak x."""
    p = KANAN - KIRI
    u = np.mod(u, 2 * p)
    return KIRI + np.where(u > p, 2 * p - u, u)


def cocokkan(lihat, v0):
    """Laju dan fase ayunan dari [(waktu, x)]. Hasil: (laju, jarak pada waktu terakhir, galat)."""
    t = np.array([w for w, _ in lihat]) - lihat[-1][0]
    x = np.array([p for _, p in lihat])
    v = np.arange(max(600, v0 * 0.75), v0 * 1.35, 8.0)[:, None, None]
    p = KANAN - KIRI
    d = x[-1] - KIRI
    # Titik terakhir bisa sedang ke kanan atau ke kiri, dan pembacaannya boleh meleset sedikit.
    u = np.concatenate([d + np.arange(-60, 61, 4), 2 * p - d + np.arange(-60, 61, 4)])[None, :, None]
    galat = np.sqrt(np.mean((lipat(u + v * t[None, None, :]) - x) ** 2, 2))
    nilai = galat + 8 * np.abs(v[..., 0] / v0 - 1) / 0.1
    i, j = np.unravel_index(nilai.argmin(), nilai.shape)
    return float(v[i, 0, 0]), float(u[0, j, 0]), float(galat[i, j])


class Angkut(Lomba):
    judul = ("angkut",)

    def __init__(self, mesin):
        super().__init__(mesin)
        self.berkas = os.path.join(mesin.folder, "angkut.json")
        self.laju, self.kapan = 950.0, -1e9
        self.bekal = []                     # sak berikutnya yang sudah terlihat selagi mengukur
        self.kilat, self.mandek = None, 0   # ketukan langsung ke layar sentuh; None = belum dicoba
        self._telat_awal()

    @staticmethod
    def sasaran(tumpuk):
        """Selalu tengah gerobak, supaya lurus; kecuali sak paling atas terlanjur jauh dan tidak akan tertapak."""
        if not tumpuk:
            return TENGAH
        atas = tumpuk[0][0]
        return min(atas + 60, max(atas - 60, TENGAH))

    def _telat_awal(self):
        """Muat telat yang dihafal untuk cara mengetuk yang sekarang dipakai."""
        self.kunci = "kilat" if self.kilat else "biasa"
        self.catatan = []
        try:
            with open(self.berkas) as f:
                v = json.load(f)[self.kunci]
            self.catatan = [min(0.8, max(-0.5, float(t))) for t in (v if isinstance(v, list) else [v])][-7:]
        except (OSError, ValueError, KeyError, TypeError):
            pass
        self.terukur = bool(self.catatan)
        self.telat = float(np.median(self.catatan)) if self.catatan else 0.0 if self.kilat else TEBAKAN[0]

    def _simpan(self):
        try:
            with open(self.berkas) as f:
                d = json.load(f)
        except (OSError, ValueError):
            d = {}
        d = d if isinstance(d, dict) else {}
        d[self.kunci] = [round(t, 4) for t in self.catatan]
        try:
            with open(self.berkas, "w") as f:
                json.dump(d, f)
        except OSError:
            pass

    def _ketuk(self):
        if self.kilat and self.m.hp.ketuk_kilat():
            return
        self.m.hp.ketuk(1200, 640)

    def kerja(self, a):
        m, jam = self.m, self.m.jam
        m.status = "kerja sampingan: angkut material"
        if self.cukup(a):
            return
        if self.kilat is None:
            self.kilat = bool(m.hp.siap_kilat())
            self._telat_awal()
        mulai = jam.time()
        if mulai - self.kapan > 15:
            self.laju = 950.0               # permainan baru mulai pelan lagi
        self.kapan = mulai
        lihat, self.bekal = [p for p in self.bekal if mulai - p[0] < 1], []
        while m.jalan and jam.time() - mulai < 5:
            t = jam.time()
            a = m._frame()
            lama = jam.time() - t
            t += 0.4 * lama                 # gambarnya diambil di tengah-tengah proses itu
            if a is None:
                return
            x = gantung(a, bool(m.hp.baru))
            if x is None:
                lihat = []
                if not self.kenal(a):
                    return
                jam.sleep(0.03)
                continue
            lihat.append((t, x))
            if len(lihat) < (2 if lama > 0.22 else 3):
                continue
            laju, u, galat = cocokkan(lihat[-9:], self.laju)
            if galat > 45:
                lihat = lihat[-2:]
                continue
            if not ada_gerobak(a):
                continue
            tumpuk = [p for p in jatuhan(a) if p[1] > 535]
            if any(abs(x - TENGAH) > 190 for x, _ in tumpuk):
                continue                    # gerobak penuh sedang dibawa pergi
            tuju, p = self.sasaran(tumpuk), KANAN - KIRI
            # Jarak sampai lewat di atas sasaran, dihitung sejak gambar terakhir; dua arah.
            kini = jam.time()
            waktu = min(((s - u) % (2 * p)) / laju + n * 2 * p / laju
                        for s in (tuju - KIRI, 2 * p - (tuju - KIRI)) for n in (0, 1)
                        if t + ((s - u) % (2 * p)) / laju + n * 2 * p / laju - self.telat > kini)
            tekan = t + waktu - self.telat
            if tekan - kini > lama + 0.08:
                continue                    # masih sempat melihat sekali lagi, supaya lebih tepat
            jam.sleep(tekan - kini)
            tekan = jam.time()
            self._ketuk()
            self.laju, self.kapan = laju + 35, tekan      # tiap sak yang masuk menambah laju
            self._ukur(lihat[-1][0], u, laju, tekan, tumpuk)
            return

    def _ukur(self, t, u, laju, tekan, tumpuk):
        """Lihat sak jatuh di mana, lalu betulkan perkiraan telatnya."""
        m = self.m
        batas = tumpuk[0][1] - 30 if tumpuk else 900
        ayun = []
        for _ in range(3):
            w = m.jam.time()
            a = m._frame()
            if a is None:
                return
            w += 0.4 * (m.jam.time() - w)
            baru = [p for p in jatuhan(a) if p[1] < batas]
            if baru:
                x = gantung(a, bool(m.hp.baru))
                self.bekal = [(w, x)] if x is not None else []
                break
            ayun.append(gantung(a, bool(m.hp.baru)))
            m.jam.sleep(0.03)
        else:
            if self.kilat and None not in ayun and len(set(ayun)) > 1:
                self.mandek += 1            # saknya tetap berayun: ketukannya tidak sampai
                if self.mandek >= 2:
                    m.catat("ketukan langsung tidak sampai ke game, kembali ke cara biasa", True)
                    self.kilat = False
                    self._telat_awal()
                return
            if not self.terukur and not self.kilat:            # meleset jauh dan tidak terlihat: coba tebakan lain
                self.telat = TEBAKAN[(TEBAKAN.index(self.telat) + 1) % len(TEBAKAN)]
            return
        # Kapan ayunan melewati x itu? Pilih yang paling dekat dengan perkiraan sekarang.
        p, s = KANAN - KIRI, baru[0][0] - KIRI
        calon = [(j - u + n * 2 * p) / laju + t - tekan for j in (s, 2 * p - s) for n in (-1, 0, 1, 2)]
        telat = min(calon, key=lambda c: abs(c - self.telat))
        if not -0.5 <= telat <= 0.8:
            return
        self.mandek = 0
        m.catat(f"semen jatuh {baru[0][0] - TENGAH:+.0f} piksel dari tengah")
        # Nilai tengah beberapa sak terakhir: satu ketukan yang telat sendiri tidak ikut menggeser yang lain.
        self.catatan = (self.catatan + [telat])[-7:]
        self.telat, self.terukur = float(np.median(self.catatan)), True
        self._simpan()
