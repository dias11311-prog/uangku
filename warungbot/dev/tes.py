"""Tes tanpa HP: game tiruan dari screenshot asli, dengan ketukan yang sengaja hilang.

    python tes.py <folder screenshot> nunito-700.ttf
"""
import json
import glob, os, random, sys, tempfile
import multiprocessing as mp
os.environ["OPENBLAS_NUM_THREADS"] = "1"     # tes sudah paralel per proses
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import baca, mesin

FOLDER, FONT = sys.argv[1], sys.argv[2]
NAMA = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "buat_template.py")).read() \
    .split('"""')[3].replace("\n", "|").split("|")
LATAR = next(np.asarray(Image.open(f).convert("RGB")) for f in sorted(glob.glob(FOLDER + "/*.png")) if "c4dc" in f)
CFG = dict(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.json"))), mode="klik", tahan_ms=80, jeda_ketuk=.12, tunggu_konfirmasi=.9, maks_ulang=3,
           restock=False, utang=True, minigame=True, jeda_coba_lagi_macet=5, jeda_nganggur=.1, titik_kresek=[1200, 960], paket="x")
BUKA = {"Mie goreng": (238, 287), "Mie rebus": (418, 287), "Telur": (598, 287), "Ciki": (1620, 287),
        "Permen": (1801, 287), "Biskuit": (1981, 287), "Air mineral": (2161, 287), "Kopi sachet": (1620, 428)}


def tempel(im, dx=0, s=3):
    m = Image.new("L", im.size, 255)
    ims = [q.rotate(baca.SUDUT, Image.BICUBIC, True) for q in (im, m)]
    ims = [q.resize((q.width // s, q.height // s), Image.LANCZOS) for q in ims]
    layar = Image.fromarray(LATAR.copy())
    layar.paste(ims[0], (1200 - ims[0].width // 2 + dx, 168), ims[1])
    return np.asarray(layar)


def angka(d, x, c, a, m, f, s, kanan):
    """Jumlah; kalau sudah lengkap hijau dengan centang, seperti di game."""
    w = (20, 130, 70) if a == m else (190, 90, 30)
    l = f.getlength(f"{a}/{m}")
    x = x - l if kanan else x + (24 * s if a == m else 0)
    d.text((x, c), f"{a}/{m}", w, font=f, anchor="lm")
    if a == m:
        d.line((x - 22 * s, c + 1 * s, x - 18 * s, c + 8 * s, x - 11 * s, c - 9 * s), w, 2 * s, joint="curve")


def kertas2(baris, dx=0):
    """Kertas dua kolom untuk pesanan banyak barang."""
    s, l = 3, 489
    im = Image.new("RGB", (l * s, (74 + 84 * ((len(baris) + 1) // 2)) * s), baca.KUNING)
    d = ImageDraw.Draw(im)
    f, fj = ImageFont.truetype(FONT, 25 * s), ImageFont.truetype(FONT, 26 * s)
    d.text((l * s // 2, 43 * s), "PESANAN", (100, 55, 10), font=fj, anchor="mm")
    for i, (n, a, m) in enumerate(baris):
        x, y = (84 + 233 * (i % 2)) * s, (64 + 84 * (i // 2)) * s
        d.rectangle((x - 58 * s, y + 24 * s, x - 14 * s, y + 60 * s), (190, 30, 40))
        d.text((x, y + 26 * s), n, (74, 48, 25), font=f, anchor="lm")
        angka(d, x, y + 58 * s, a, m, fj, s, False)
    return tempel(im, dx)


def kertas(baris, dx=0):
    """Gambar kertas PESANAN seperti di game di atas screenshot asli."""
    f, fj = ImageFont.truetype(FONT, 25), ImageFont.truetype(FONT, 26)
    l = max(328, int(max(f.getlength(b[0]) for b in baris)) + 215)
    s = 3
    im = Image.new("RGB", (l * s, (74 + 57 * len(baris)) * s), baca.KUNING)
    d = ImageDraw.Draw(im)
    f, fj = ImageFont.truetype(FONT, 25 * s), ImageFont.truetype(FONT, 26 * s)
    d.text((l * s // 2, 43 * s), "PESANAN", (100, 55, 10), font=fj, anchor="mm")
    for i, (n, a, m) in enumerate(baris):
        c = (64 + 57 * i + 28) * s
        d.line((15 * s, c - 28 * s, (l - 15) * s, c - 28 * s), (232, 205, 105), s)
        d.rectangle((25 * s, c - 22 * s, 62 * s, c + 20 * s), (190, 30, 40))
        d.text((82 * s, c), n, (74, 48, 25), font=f, anchor="lm")
        angka(d, (l - 19) * s, c, a, m, fj, s, True)
    return tempel(im, dx)


def tes_baca(n):
    global P
    acak, dua = random.Random(n), n >= 185
    P = p = globals().get("P") or baca.Pembaca()
    k = acak.randint(4, 6) if dua else acak.randint(1, 4)
    baris = []
    pendek = [x for x in NAMA if len(x) < 13]       # nama panjang di kertas 2 kolom belum pernah terlihat
    for nama in acak.sample(pendek, k) if dua else [NAMA[n % len(NAMA)]] + acak.sample(NAMA, k - 1):
        m = acak.randint(1, 20)
        baris.append((nama, m if acak.random() < .3 else acak.randint(0, m), m))
    h = p.pesanan((kertas2 if dua else kertas)(baris, acak.randint(-6, 6)))
    dapat = [(b["nama"], b["jumlah"]) for b in h or []]
    mau = [(a, (b, c)) for a, b, c in baris]
    urut = lambda q: sorted(map(str, q))       # urutan kolom tidak penting
    return None if urut(dapat) == urut(mau) or urut(b["nama"] if b["lengkap"] else (b["nama"], b["jumlah"]) for b in h or []) \
        == urut(a if b == c else (a, (b, c)) for a, b, c in baris) else (mau, dapat)


class Jam:
    t = 0.0
    def time(self): return self.t
    def sleep(self, s): self.t += s


class GameTiruan:
    """Ketukan bisa hilang, angka naik terlambat, stok terbatas, pembeli punya batas sabar."""
    def __init__(self, jam, acak, hilang, stok=99, sabar=25):
        self.jam, self.acak, self.hilang, self.stok, self.sabar = jam, acak, hilang, {n: stok for n in BUKA}, sabar
        self.pesan, self.antre, self.cache = None, [], {}
        self.layani = self.pergi = self.lebih = self.nyasar = 0
        self.jadwal = 1.0

    def _maju(self):
        t = self.jam.t
        for w, n in [q for q in self.antre if q[0] <= t]:
            for b in self.pesan or []:
                if b[0] == n:
                    if b[1] < b[2]: b[1] += 1
                    else: self.lebih += 1
        self.antre = [q for q in self.antre if q[0] > t]
        if self.pesan and all(b[1] == b[2] for b in self.pesan):
            self.layani += 1; self.pesan = None; self.jadwal = t + 3
        elif self.pesan and t > self.batas:
            self.pergi += 1; self.pesan = None; self.antre = []; self.jadwal = t + 3
        elif not self.pesan and t >= self.jadwal:
            self.pesan = [[n, 0, self.acak.randint(1, 3)] for n in self.acak.sample(list(BUKA), self.acak.randint(1, 3))]
            self.batas = t + self.sabar

    def layar(self):
        self.jam.t += 0.3
        self._maju()
        k = str(self.pesan)
        if k not in self.cache:
            self.cache = {k: kertas(self.pesan) if self.pesan else LATAR}
        return self.cache[k]

    def ketuk(self, x, y):
        self.jam.t += 0.15
        self._maju()
        n = next((n for n, p in BUKA.items() if p == (x, y)), None)
        if n is None:
            self.nyasar += 1
        elif self.pesan and self.acak.random() > self.hilang and self.stok[n] > 0:
            self.stok[n] -= 1
            self.antre.append((self.jam.t + self.acak.uniform(.05, .5), n))

    def ketuk_banyak(self, titik, jeda):
        for t in titik:
            self.jam.t += jeda
            self.ketuk(*t)

    def lepas(self): pass
    def game_di_depan(self): return True
    def notifikasi(self, t): pass
    def simpan_publik(self, n, d): pass


def tes_main(arg):
    judul, benih, hilang, stok, sabar = arg
    jam = Jam()
    g = GameTiruan(jam, random.Random(benih), hilang, stok, sabar)
    with tempfile.TemporaryDirectory() as d:
        sys.stdout = open(os.devnull, "w")
        m = mesin.Mesin(g, baca.Pembaca(), CFG, d, jam)
        while jam.t < 90:
            m.aman()
        sys.stdout = sys.__stdout__
    return f"{judul}: dilayani {g.layani}, pergi {g.pergi}, kelebihan {g.lebih}, ketukan nyasar {g.nyasar}"


if __name__ == "__main__":
    p = baca.Pembaca()
    asli = {"5594": [("Air mineral", (0, 1)), ("Ciki", (0, 2))], "55c0": [("Kopi sachet", (0, 2)), ("Biskuit", (0, 1))]}
    for f in sorted(glob.glob(FOLDER + "/*.png")):
        a = np.asarray(Image.open(f).convert("RGB"))
        h = [(b["nama"], b["jumlah"]) for b in p.pesanan(a)]
        assert h == asli.get(os.path.basename(f)[:4], []), (f, h)
        r = p.rak(a)
        for n, xy in BUKA.items():
            s = p.cari_di_rak({"nama": n, "gambar": None}, r)
            assert s and (s["x"], s["y"]) == xy, (f, n, s)
        for n in set(NAMA) - set(BUKA):
            assert p.cari_di_rak({"nama": n, "gambar": None}, r) is None, (f, n)
    print("screenshot asli: OK")
    with mp.Pool() as pool:
        s = [x for x in pool.map(tes_baca, range(265), 8) if x]
        print(f"baca kertas tiruan (185 satu kolom, 80 dua kolom): {265 - len(s)}/265 benar", flush=True)
        for x in s[:12]: print("  ", x)
        if "baca" in sys.argv: sys.exit()
        for x in pool.imap(tes_main, [("normal", 1, 0, 99, 25), ("ketukan hilang 30%", 2, .3, 99, 25),
                                      ("ketukan hilang 50%", 3, .5, 99, 25), ("stok cuma 2", 4, .1, 2, 25),
                                      ("pembeli tidak sabar 6 dtk", 5, .1, 99, 6)]):
            print(x)
