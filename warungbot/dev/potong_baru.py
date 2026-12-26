"""Tambah template dari rekaman: judul Lawan Preman dan Tebak Pesanan, tombol "Saya akan lawan!" dan "Tagih penuh".

    python dev/potong_baru.py popup_preman.png preman.png tebak.png tagih.png
"""
import sys

import numpy as np

from judul_baru import abu, tambah


def main(berkas, popup, preman, tebak, tagih):
    d = dict(np.load(berkas))
    tambah(d, "lawan preman", 246, 37, abu(preman, 246, 37, 480, 70))
    tambah(d, "tebak", 506, 37, abu(tebak, 506, 37, 918, 70))
    for nama, p, kotak in (("Saya akan lawan!", popup, (1406, 624, 1702, 666)), ("Tagih penuh", tagih, (1270, 646, 1482, 692))):
        for k in [k for k in d if k.startswith("teks|") and k.endswith("|" + nama)]:
            del d[k]
        n = max(int(k.split("|")[1]) for k in d) + 1
        d[f"teks|{n}|{nama}"] = np.asarray(abu(p, *kotak), np.uint8)
    np.savez_compressed(berkas, **d)


if __name__ == "__main__":
    main("bawaan.npz", *sys.argv[1:])
