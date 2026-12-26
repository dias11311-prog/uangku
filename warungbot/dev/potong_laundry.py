"""Tambah template Laundry dari empat cuplikan rekaman: judul dan kata wanginya.

    python dev/potong_laundry.py mewah.jpg segar.jpg manis.jpg seger.jpg
"""
import sys

import numpy as np

from judul_baru import abu, tambah


def main(berkas, mewah, segar, manis, seger):
    d = dict(np.load(berkas))
    tambah(d, "laundry", 506, 37, abu(mewah, 506, 37, 822, 70))
    for n, p, x0, x1, y1 in (("mewah", mewah, 1604, 1710, 286), ("segar", segar, 1570, 1652, 293),
                             ("manis", manis, 1621, 1711, 286), ("seger", seger, 1588, 1670, 293)):
        tambah(d, "molto" + n, x0, 254, abu(p, x0, 254, x1, y1))
    np.savez_compressed(berkas, **d)


if __name__ == "__main__":
    main("bawaan.npz", *sys.argv[1:])
