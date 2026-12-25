"""Bikin template.npz dari font Nunito. Dijalankan di komputer (butuh Pillow), bukan di HP.

    python buat_template.py nunito-700.ttf nunito-800.ttf
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

NAMA = """Mie goreng|Mie rebus|Telur|Beras|Wipol|Makanan kucing|Sunlight|Rinso|Molto|Sayuran|Obat
Garam Segitiga Emas|Galon|LPG 3 kg|Gula|Minyak 1L Segitiga Emas|Ciki|Permen|Biskuit|Air mineral
Kopi sachet|Roti|Jamu|Granita Teh Tarik|Rengginang|Granita Cappucino|Minuman energi|Soda|Susu kotak
Es krim|Kurma|Sirup|Top-up DANA 50 ribu|2 GB|5 GB|10 GB|Token listrik""".replace("\n", "|").split("|")
H = 24
UKURAN = 96


def gambar(teks, font, rata="center"):
    im = Image.new("L", (3000, 500))
    d = ImageDraw.Draw(im)
    baris = teks.split("\n")
    lebar = [d.textlength(b, font=font) for b in baris]
    for i, b in enumerate(baris):   # jarak baris di game = 1,2 x ukuran font
        x = (max(lebar) - lebar[i]) / 2 if rata == "center" else 0
        d.text((50 + x, 50 + i * UKURAN * 1.2), b, 255, font=font)
    return im.crop(im.getbbox())


def bit(im, h):
    return np.asarray(im.resize((max(3, round(h * im.width / im.height)), h), Image.BOX)) > 127


# Ukuran font label rak (px): satu baris, dua baris, dan panel pulsa yang lebih kecil.
SATU, DUA = (19.25, 20.75, 21.5, 22, 22.5, 23), (18, 21, 21.5)
hasil = {}


def simpan(jenis, teks, a):
    hasil[f"{jenis}|{len(hasil)}|{teks}"] = a


def label(teks, berkas, ukuran):
    im = gambar(teks, ImageFont.truetype(berkas, UKURAN))
    k = ukuran / UKURAN
    a = np.asarray(im.resize((round(im.width * k), round(im.height * k)), Image.BOX))
    return (a >> 4).astype(np.uint8)


for berkas in sys.argv[1:]:
    f = ImageFont.truetype(berkas, UKURAN)
    for n in NAMA:
        kata = n.split(" ")
        dua = [" ".join(kata[:i]) + "\n" + " ".join(kata[i:]) for i in range(1, len(kata))]
        simpan("nama", n, bit(gambar(n, f), H))
        for d in dua:
            for rata in ("center", "left"):
                simpan("nama", n, bit(gambar(d, f, rata), H * 2))
        if "800" in berkas:
            for u in SATU:
                simpan("label", n, label(n, berkas, u))
            for d in dua:
                for u in DUA:
                    simpan("label", n, label(d, berkas, u))
    for c in "0123456789/":
        simpan("angka", c, bit(gambar(c, f), H))
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "template.npz")
np.savez_compressed(out, **{k.replace("/", "%"): v for k, v in hasil.items()})
print(len(hasil), os.path.getsize(out))
