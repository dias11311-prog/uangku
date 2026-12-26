"""Akses HP lewat root: ambil gambar layar, ketuk, notifikasi, tombol volume."""
import os
import re
import select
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


class Cangkang:
    """Satu shell root yang dibiarkan terbuka, supaya tidak menunggu `su` tiap perintah."""

    def __init__(self):
        self.p = None
        self.kunci = threading.Lock()

    def _tutup(self):
        if self.p:
            self.p.kill()
            self.p.wait()
            self.p = None

    def jalankan(self, perintah, ukuran=None, batas=8):
        """Hasil perintah: tepat `ukuran` byte, atau sampai penanda selesai kalau None."""
        akhir = b"@@SELESAI@@\n"
        with self.kunci:
            try:
                if self.p is None or self.p.poll() is not None:
                    self._tutup()
                    self.p = subprocess.Popen(["su"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                              stderr=subprocess.DEVNULL, env=LINGKUNGAN, bufsize=0)
                    self.p.stdin.write(b"PATH=/system/bin:/system/xbin:$PATH\n")
                self.p.stdin.write(perintah.encode() + (b"\n" if ukuran else b"\necho @@SELESAI@@\n"))
                d, habis = bytearray(), time.time() + batas
                while len(d) < ukuran if ukuran else not d.endswith(akhir):
                    if not select.select([self.p.stdout], [], [], max(0, habis - time.time()))[0]:
                        raise OSError("tidak menjawab")
                    b = os.read(self.p.stdout.fileno(), 1 << 20)
                    if not b:
                        raise OSError("tertutup")
                    d += b
                if ukuran and len(d) != ukuran:
                    raise OSError("ukuran berubah")
                return bytes(d) if ukuran else bytes(d[:-len(akhir)])
            except OSError as e:
                self._tutup()
                raise HPError("shell root: " + str(e))


def urai_fokus(s):
    """(paket, activity) dari keluaran dumpsys window. Jendela lebih dulu, lalu aplikasinya."""
    for kunci in ("mCurrentFocus", "mFocusedApp"):
        for b in s.splitlines():
            c = re.search(r"([\w.]+)/([\w.$]+)", b) if kunci in b else None
            if c:
                return c[1], c[1] + c[2] if c[2].startswith(".") else c[2]
    return None


def png(a):
    t, l = a.shape[:2]
    baris = np.zeros((t, l * 3 + 1), np.uint8)
    baris[:, 1:] = a[:, :, :3].reshape(t, -1)
    blok = lambda n, d: struct.pack(">I", len(d)) + n + d + struct.pack(">I", zlib.crc32(n + d))
    return b"\x89PNG\r\n\x1a\n" + blok(b"IHDR", struct.pack(">IIBBBBB", l, t, 8, 2, 0, 0, 0)) + \
        blok(b"IDAT", zlib.compress(baris.tobytes(), 2)) + blok(b"IEND", b"")


def dalam(x, y):
    """Titik usapan dijauhkan dari tepi layar: di sana Android membacanya sebagai Home, Kembali, atau tirai."""
    return min(max(int(x), 110), 2290), min(max(int(y), 50), 1000)


def cari_sentuh(daftar):
    """Layar sentuh dari keluaran `getevent -lp`: {"alat", "x", "y", "slot", "punya"}, atau None."""
    calon = []
    for b in re.split(r"(?=add device)", daftar):
        alat = re.search(r"(/dev/input/event\d+)", b)
        maks = {n: int(v) for n, v in re.findall(r"(ABS_MT_\w+)\s*:.*?max (\d+)", b)}
        if alat and "BTN_TOUCH" in b and {"ABS_MT_POSITION_X", "ABS_MT_POSITION_Y", "ABS_MT_TRACKING_ID",
                                          "ABS_MT_SLOT"} <= set(maks) and maks["ABS_MT_POSITION_X"] > 100:
            calon.append(("INPUT_PROP_DIRECT" in b, {
                "alat": alat[1], "x": maks["ABS_MT_POSITION_X"], "y": maks["ABS_MT_POSITION_Y"],
                "slot": min(9, maks["ABS_MT_SLOT"]), "punya": maks, "jari": "BTN_TOOL_FINGER" in b}))
    return max(calon, key=lambda c: c[0])[1] if calon else None


class Sentuh:
    """Mengetuk TENGAH layar langsung lewat layar sentuhnya.

    `input` harus menyalakan program Java dulu, jadi telatnya berubah-ubah puluhan milidetik. Yang ini
    cuma menulis beberapa byte. Hanya tengah layar, karena titik itu sama ke mana pun HP-nya diputar.
    """

    def __init__(self):
        self.p = self.info = None
        self.nomor = 4200
        self.format = "<qqHHi" if sys.maxsize > 2 ** 32 else "<iiHHi"

    def siap(self):
        if self.p and self.p.poll() is None:
            return True
        try:
            self.info = self.info or cari_sentuh(su("getevent -lp").decode(errors="replace"))
            if not self.info:
                return False
            self.p = subprocess.Popen(["su", "-c", f"cat > {self.info['alat']}"], stdin=subprocess.PIPE,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=LINGKUNGAN, bufsize=0)
            time.sleep(0.4)
            return self.p.poll() is None
        except (HPError, OSError):
            return False

    def _kirim(self, kejadian):
        self.p.stdin.write(b"".join(struct.pack(self.format, 0, 0, *k) for k in kejadian + [(0, 0, 0)]))

    def ketuk(self, ms):
        i = self.info
        self.nomor = 4200 + (self.nomor - 4199) % 1000
        turun = [(3, 0x2f, i["slot"]), (3, 0x39, self.nomor), (3, 0x35, i["x"] // 2), (3, 0x36, i["y"] // 2)]
        for nama, kode in (("ABS_MT_TOUCH_MAJOR", 0x30), ("ABS_MT_PRESSURE", 0x3a)):
            if nama in i["punya"]:
                turun.append((3, kode, max(1, min(60, i["punya"][nama] // 4))))
        jari = [0x14a] + [0x145] * i["jari"]
        try:
            self._kirim(turun + [(1, k, 1) for k in jari])
            time.sleep(ms / 1000)
            self._kirim([(3, 0x2f, i["slot"]), (3, 0x39, -1)] + [(1, k, 0) for k in jari])
            return True
        except OSError:
            self.p = None
            return False


class HP:
    def __init__(self, cfg):
        self.cfg = cfg
        self._fokus = self._depan = None
        self._mata, self._jari = Cangkang(), Cangkang()
        self._ukuran = None
        self._sentuh = Sentuh()
        self._bisa_tahan = None             # Android lama tidak punya `input motionevent`

    def _jepret(self):
        if self._ukuran:
            try:
                return self._mata.jalankan("screencap", self._ukuran, 4)
            except HPError:
                self._ukuran = None         # shell bermasalah: pakai cara biasa dulu
                return su("screencap")
        d = su("screencap")
        self._ukuran = len(d) if len(d) > 10 ** 6 else None
        return d

    def _input(self, perintah, batas=10):
        try:
            self._jari.jalankan(perintah, None, batas)
        except HPError:
            # Jangan diulang: ketukannya mungkin sudah masuk. Pemanggil memeriksa layar.
            pass

    def layar(self):
        d = self._jepret()
        if len(d) < 16:
            raise HPError("screencap kosong (layar mati?)")
        l, t, fmt = struct.unpack("<III", d[:12])
        kepala = len(d) - l * t * 4
        if fmt not in (1, 2) or kepala not in (12, 16):
            raise HPError(f"format screencap tidak dikenal: {l}x{t} format {fmt}, {len(d)} byte")
        return np.frombuffer(d, np.uint8, offset=kepala).reshape(t, l, 4)[:, :, :3]

    def ketuk(self, x, y):
        self.ketuk_banyak([(x, y)], 0)

    def siap_kilat(self):
        """True kalau tengah layar bisa diketuk tanpa lewat program `input`."""
        return self._sentuh.siap()

    def ketuk_kilat(self):
        return self._sentuh.ketuk(int(self.cfg["tahan_ms"]))

    def ketuk_banyak(self, titik, jeda):
        # Ditahan sebentar: `input tap` selesai dalam 1 frame dan sering tidak ditangkap game.
        ms = int(self.cfg["tahan_ms"])
        self._input(f"; sleep {jeda:.2f}; ".join(
            f"input swipe {int(x)} {int(y)} {int(x)} {int(y)} {ms}" for x, y in titik), 15)

    def seret(self, x, y, x2, y2, ms=350):
        self.seret_banyak([(x, y, x2, y2, ms)])

    def seret_banyak(self, garis):
        """Banyak seretan berurutan dalam satu perintah: [(x, y, x2, y2, ms), ...]."""
        self._input("; ".join("input swipe " + " ".join(str(int(v)) for v in (*dalam(*g[:2]), *dalam(*g[2:4]), g[4]))
                              for g in garis), 20)

    def tahan(self, x, y, ms):
        self._input(f"input swipe {int(x)} {int(y)} {int(x)} {int(y)} {int(ms)}")

    def tahan_latar(self, x, y, ms):
        """Tahan layar di belakang, supaya layar bisa dibaca selagi ditahan."""
        t = threading.Thread(target=self.tahan, args=(x, y, ms), daemon=True)
        t.start()
        return t

    # ---------- seretan berbelok ----------
    def _punya_tahan(self):
        if self._bisa_tahan is None:
            try:
                self._bisa_tahan = b"motionevent" in su("input 2>&1 || true")
            except HPError:
                self._bisa_tahan = False
        return self._bisa_tahan

    def telusuri(self, titik):
        """Satu usapan yang berbelok mengikuti `titik`."""
        titik = [dalam(*t) for t in titik]
        if self._punya_tahan():
            jenis = ["DOWN"] + ["MOVE"] * (len(titik) - 1)
            self._input("; ".join(f"input motionevent {j} {x} {y}" for j, (x, y) in zip(jenis, titik)) +
                        f"; input motionevent UP {titik[-1][0]} {titik[-1][1]}", 15)
        else:
            self._input("; ".join(f"input swipe {a[0]} {a[1]} {b[0]} {b[1]} 60" for a, b in zip(titik, titik[1:])), 15)

    # Jari yang ditahan sambil layarnya dibaca, supaya bisa digeser dan dilepas tepat waktu.
    def mulai_tahan(self, x, y):
        """False kalau Android-nya tidak mendukung."""
        if not self._punya_tahan():
            return False
        self._input(f"input motionevent DOWN {int(x)} {int(y)}")
        return True

    def geser_tahan(self, x, y):
        self._input(f"input motionevent MOVE {int(x)} {int(y)}")

    def lepas(self, x, y):
        self._input(f"input motionevent UP {int(x)} {int(y)}")

    def tunggu(self, t):
        t.join(10)

    def _cek_fokus(self):
        try:
            s = su("dumpsys window | grep -E 'mCurrentFocus|mFocusedApp'").decode(errors="replace")
            self._depan = urai_fokus(s)
            return self.cfg["paket"] in s if "/" in s else None
        except HPError:
            self._depan = None
            return None

    def game_di_depan(self):
        """True/False, atau None kalau Android tidak memberi tahu. Diperbarui di belakang layar."""
        if self._fokus is None:
            self._fokus = [self._cek_fokus()]

            def pantau():
                while True:
                    time.sleep(1.5)
                    self._fokus[0] = self._cek_fokus()
            threading.Thread(target=pantau, daemon=True).start()
        return self._fokus[0]

    def depan(self, segar=False):
        """(paket, activity) yang tampil di depan, atau None kalau tidak tahu."""
        if segar and self._fokus is not None:
            self._fokus[0] = self._cek_fokus()
        else:
            self.game_di_depan()
        return self._depan

    def kembali(self):
        self._input("input keyevent 4")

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
