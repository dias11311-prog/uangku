"""Akses HP lewat root: ambil gambar layar, ketuk, notifikasi, tombol volume."""
import os
import re
import struct
import subprocess
import sys
import threading
import time
import zlib

import numpy as np

# LD_PRELOAD bawaan Termux bikin program sistem Android gagal jalan.
LINGKUNGAN = {k: v for k, v in os.environ.items() if k not in ("LD_PRELOAD", "LD_LIBRARY_PATH")}


class HPError(Exception):
    pass


def su(perintah, masukan=None, batas=10):
    try:
        r = subprocess.run(["su", "-c", "PATH=/system/bin:/system/xbin:$PATH; " + perintah],
                           input=masukan, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           env=LINGKUNGAN, timeout=batas)
    except FileNotFoundError:
        raise HPError("perintah 'su' tidak ada. HP belum root, atau Termux belum diizinkan.")
    except subprocess.TimeoutExpired:
        raise HPError("perintah root macet: " + perintah[:40])
    if r.returncode and not r.stdout:
        raise HPError(r.stderr.decode(errors="replace").strip()[:200] or "perintah root gagal")
    return r.stdout


def png(a):
    t, l = a.shape[:2]
    baris = np.zeros((t, l * 3 + 1), np.uint8)
    baris[:, 1:] = a[:, :, :3].reshape(t, -1)
    blok = lambda n, d: struct.pack(">I", len(d)) + n + d + struct.pack(">I", zlib.crc32(n + d))
    return b"\x89PNG\r\n\x1a\n" + blok(b"IHDR", struct.pack(">IIBBBBB", l, t, 8, 2, 0, 0, 0)) + \
        blok(b"IDAT", zlib.compress(baris.tobytes(), 2)) + blok(b"IEND", b"")


class HP:
    def __init__(self, cfg):
        self.cfg = cfg
        self._fokus = (0, None)

    def layar(self):
        d = su("screencap")
        if len(d) < 16:
            raise HPError("screencap kosong (layar mati?)")
        l, t, fmt = struct.unpack("<III", d[:12])
        kepala = len(d) - l * t * 4
        if fmt not in (1, 2) or kepala not in (12, 16):
            raise HPError(f"format screencap tidak dikenal: {l}x{t} format {fmt}, {len(d)} byte")
        return np.frombuffer(d, np.uint8, offset=kepala).reshape(t, l, 4)[:, :, :3]

    def ketuk(self, x, y):
        # Ditahan sebentar: `input tap` selesai dalam 1 frame dan sering tidak ditangkap game.
        su(f"input swipe {int(x)} {int(y)} {int(x)} {int(y)} {int(self.cfg['tahan_ms'])}")

    def seret(self, x, y, x2, y2, ms=350):
        su(f"input swipe {int(x)} {int(y)} {int(x2)} {int(y2)} {int(ms)}")

    def tahan(self, x, y, ms):
        su(f"input swipe {int(x)} {int(y)} {int(x)} {int(y)} {int(ms)}")

    def tahan_latar(self, x, y, ms):
        """Tahan layar di belakang, supaya layar bisa dibaca selagi ditahan."""
        t = threading.Thread(target=self.tahan, args=(x, y, ms), daemon=True)
        t.start()
        return t

    def tunggu(self, t):
        t.join(10)

    def game_di_depan(self):
        """True/False, atau None kalau Android tidak memberi tahu."""
        t, v = self._fokus
        if time.time() - t > 1.5:
            try:
                s = su("dumpsys window | grep -E 'mCurrentFocus|mFocusedApp'").decode(errors="replace")
                v = self.cfg["paket"] in s if "/" in s else None
            except HPError:
                v = None
            self._fokus = (time.time(), v)
        return v

    def notifikasi(self, teks):
        aman = re.sub(r"[^\w .,:/!?()%-]", "", teks)
        def kirim():
            try:
                subprocess.run(["su", "2000", "-c",
                                f"/system/bin/cmd notification post -t WarungBot warungbot '{aman}'"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               env=LINGKUNGAN, timeout=8)
            except (OSError, subprocess.SubprocessError):
                pass
        threading.Thread(target=kirim, daemon=True).start()

    def simpan_publik(self, nama, data):
        su(f"mkdir -p /sdcard/WarungBot && cat > /sdcard/WarungBot/{nama}", masukan=data)

    def dengar_volume(self, saat_dobel):
        """Tombol volume ditekan 2x cepat -> saat_dobel(). Jalan di belakang layar."""
        nama, kode_tombol = (("KEY_VOLUMEDOWN", 114) if self.cfg["tombol_jeda"] == "bawah"
                             else ("KEY_VOLUMEUP", 115))
        try:
            daftar = su("getevent -lp").decode(errors="replace")
        except HPError:
            return False
        alat = [re.search(r"(/dev/input/event\d+)", b)[1]
                for b in re.split(r"(?=add device)", daftar)
                if nama in b and "/dev/input/event" in b]
        ukuran = 24 if sys.maxsize > 2 ** 32 else 16
        akhir = [0.0]

        def baca(path):
            try:
                p = subprocess.Popen(["su", "-c", f"cat {path}"], stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, env=LINGKUNGAN)
            except OSError:
                return
            while True:
                d = p.stdout.read(ukuran)
                if len(d) < ukuran:
                    return
                jenis, kode, nilai = struct.unpack("<HHi", d[-8:])
                if jenis == 1 and kode == kode_tombol and nilai == 1:
                    kini = time.time()
                    if kini - akhir[0] < 0.7:
                        akhir[0] = 0.0
                        saat_dobel()
                    else:
                        akhir[0] = kini
        for path in alat:
            threading.Thread(target=baca, args=(path,), daemon=True).start()
        return bool(alat)
