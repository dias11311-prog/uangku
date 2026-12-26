#!/usr/bin/env python3
"""WarungBot: melayani pembeli otomatis di Warung Life Simulator.

    python warungbot.py          jalan (panel di http://127.0.0.1:8765)
    python warungbot.py cek      tes root + baca layar, tanpa mengetuk apa pun
"""
import json
import os
import re
import sys
import subprocess
import shutil
import threading
import time
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

from baca import Pembaca
from hp import HP, HPError, png
from mesin import Mesin
import saklar

SINI = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.expanduser("~/.warungbot")     # setelan & tombol: tidak tersentuh update


def muat_setelan():
    with open(os.path.join(SINI, "config.json")) as f:
        cfg = json.load(f)
    pribadi = os.path.join(FOLDER, "config.json")
    if os.path.exists(pribadi):
        with open(pribadi) as f:
            cfg.update(json.load(f))
    return cfg


def baca_png(data):
    """Hanya untuk PNG buatan hp.png() (tanpa filter)."""
    l, t = int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    p = data.index(b"IDAT")
    isi = zlib.decompress(data[p + 4:p + 4 + int.from_bytes(data[p - 4:p], "big")])
    return np.frombuffer(isi, np.uint8).reshape(t, l * 3 + 1)[:, 1:].reshape(t, l, 3)


def buat_panel(mesin, port):
    tangkapan = os.path.join(FOLDER, "tangkapan")
    berkas = {}
    for jalur, nama, tipe in (("/", "panel.html", "text/html; charset=utf-8"), ("/ikon.png", "ikon.png", "image/png"),
                              ("/manifest.webmanifest", "panel.webmanifest", "application/manifest+json"),
                              ("/sw.js", "panel-sw.js", "text/javascript")):
        with open(os.path.join(SINI, nama), "rb") as f:
            berkas[jalur] = f.read(), tipe

    def layar(nama):
        if nama == "terakhir":
            return mesin.terakhir
        if not re.fullmatch(r"[\w-]+\.png", nama):
            return None
        with open(os.path.join(tangkapan, nama), "rb") as f:
            return baca_png(f.read())

    class Panel(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def kirim(self, isi, tipe="application/json", kode=200):
            if not isinstance(isi, bytes):
                isi = json.dumps(isi).encode()
            self.send_response(kode)
            self.send_header("Content-Type", tipe)
            self.send_header("Content-Length", str(len(isi)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(isi)

        def sah(self):
            # Tolak situs lain yang mencoba memakai panel lewat browser yang sama.
            if self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}"):
                return True
            self.kirim({"error": "host"}, kode=403)
            return False

        def do_GET(self):
            if not self.sah():
                return
            if self.path in berkas:
                return self.kirim(*berkas[self.path])
            if self.path == "/setelan":
                return self.kirim(saklar.daftar())
            if self.path == "/status":
                return self.kirim({
                    "jalan": mesin.jalan, "status": mesin.status, "selesai": mesin.selesai,
                    "gagal": mesin.gagal, "log": mesin.log[-60:], "ada_layar": mesin.terakhir is not None,
                    "tombol": [t["nama"] for t in mesin.tombol], "setelan": saklar.keadaan(mesin.cfg),
                    "tangkapan": sorted(os.listdir(tangkapan), reverse=True)})
            if self.path.startswith("/layar/"):
                try:
                    a = layar(self.path[7:].split("?")[0])
                except OSError:
                    a = None
                if a is not None:
                    return self.kirim(png(a), "image/png")
            self.kirim({"error": "tidak ada"}, kode=404)

        def do_POST(self):
            if not self.sah():
                return
            if self.headers.get("X-WarungBot") != "1":
                return self.kirim({"error": "header"}, kode=403)
            try:
                d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 5000)) or b"{}")
                if self.path == "/ganti":
                    mesin.ganti_jalan()
                elif self.path == "/atur":
                    mesin.catat(saklar.atur(mesin.cfg, FOLDER, str(d["kunci"]), d["nilai"]))
                elif self.path == "/ajari":
                    nama = re.sub(r"[^\w -]", "", str(d["nama"])).strip()[:30]
                    a = layar(str(d["layar"]))
                    if not nama or a is None:
                        raise ValueError
                    mesin.ajari(a, nama, int(d["x"]), int(d["y"]))
                elif self.path == "/lupakan":
                    mesin.lupakan(str(d["nama"]))
                else:
                    return self.kirim({"error": "tidak ada"}, kode=404)
            except (KeyError, ValueError, TypeError, AttributeError, OSError):
                return self.kirim({"error": "data salah"}, kode=400)
            self.kirim({"ok": True})

    return ThreadingHTTPServer(("127.0.0.1", port), Panel)


def cek(hp):
    print("Root     :", "OK" if b"uid=0" in su_id() else "GAGAL")
    print("Buka game dalam 6 detik, biarkan kertas pesanan & rak kelihatan...")
    time.sleep(6)
    t = time.time()
    a = hp.layar()
    print(f"Layar    : {a.shape[1]}x{a.shape[0]} ({time.time() - t:.2f} dtk per gambar)")
    print("Game di depan:", {True: "ya", False: "TIDAK", None: "tidak bisa dicek"}[hp.game_di_depan()])
    if a.shape[:2] != (1080, 2400):
        return print("Resolusi harus 2400x1080 mendatar.")
    p = Pembaca()
    t = time.time()
    pesanan = p.pesanan(a)
    print(f"Pesanan  : ({time.time() - t:.2f} dtk)",
          "kertas tidak kelihatan" if pesanan is None else
          [f"{b['nama']} {b['jumlah']}" for b in pesanan] or "menunggu pembeli")
    print("Rak      :", ", ".join(n for n in map(p.kenali_slot, p.rak(a)) if n))


def su_id():
    from hp import su
    return su("id")


def pilih_video():
    """Tanya rekaman mana yang dipakai. (waktu, path)"""
    sd = os.environ.get("WARUNGBOT_SDCARD", "/sdcard")
    if not os.access(sd + "/Movies", os.R_OK) and shutil.which("termux-setup-storage"):
        subprocess.run(["termux-setup-storage"])
        input("Pencet Izinkan di layar, lalu balik ke sini dan tekan Enter ")
    ketemu = []
    for d, sub, isi in os.walk(sd):
        sub[:] = [x for x in sub if not x.startswith(".") and not (d == sd and x == "Android")]
        for f in isi:
            if f.lower().endswith((".mp4", ".mkv")):
                p = os.path.join(d, f)
                try:
                    s = os.stat(p)
                except OSError:
                    continue
                if s.st_size > 3e6:
                    ketemu.append((s.st_mtime, s.st_size, p))
    ketemu = sorted(ketemu, reverse=True)[:9]
    if not ketemu:
        sys.exit("Tidak ada video di atas 3 MB. Pastikan izin file Termux sudah diizinkan.")
    print("\nVideo di HP, paling baru di atas:\n")
    for i, (t, b, p) in enumerate(ketemu, 1):
        print(f" {i}. {time.strftime('%d-%m %H:%M', time.localtime(t))}  {b / 1e6:.0f} MB  {os.path.basename(p)}")
    pilih = input("\nKetik nomor videonya lalu Enter: ").strip()
    if not pilih.isdigit() or not 1 <= int(pilih) <= len(ketemu):
        sys.exit("Nomornya tidak ada di daftar. Ulangi perintahnya.")
    t, _, asal = ketemu[int(pilih) - 1]
    if not shutil.which("ffmpeg"):
        subprocess.run(["pkg", "install", "-y", "ffmpeg"])
        if not shutil.which("ffmpeg"):
            sys.exit("GAGAL: ffmpeg tidak terpasang. Cek internet, lalu ulangi.")
    return t, asal


def daftar():
    """Daftar isi rekaman: cuplikan tiap 10 detik, 48 cuplikan (8 menit) per gambar."""
    t, asal = pilih_video()
    nama = time.strftime("daftar%d%m-%H%M", time.localtime(t))
    sd = os.environ.get("WARUNGBOT_SDCARD", "/sdcard")
    tujuan = os.path.join(sd, "Pictures", "daftar")
    os.makedirs(tujuan, exist_ok=True)
    print("\nDiproses, tunggu sampai muncul BERES. Video asli tidak diubah.\n")
    r = subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-stats", "-skip_frame", "nokey", "-i", asal,
                        "-an", "-vf", "fps=1/10:round=up,scale=400:-2,tile=6x8:padding=4", "-q:v", "4",
                        os.path.join(tujuan, nama + "_%02d.jpg")])
    selesai(r, tujuan, nama, "Pictures > daftar")


def selesai(r, tujuan, nama, letak):
    if r.returncode:
        sys.exit("\nGAGAL. Kirim screenshot layar ini.")
    if shutil.which("termux-media-scan"):
        subprocess.run(["termux-media-scan", "-r", tujuan], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"\nBERES. Hasilnya di folder {letak}:\n")
    for f in sorted(os.listdir(tujuan)):
        if f.startswith(nama):
            print(f"  {f}  {os.path.getsize(os.path.join(tujuan, f)) / 1e6:.1f} MB")


def video():
    """Kecilkan rekaman layar jadi potongan 3 menit supaya bisa dikirim."""
    t, asal = pilih_video()
    sd = os.environ.get("WARUNGBOT_SDCARD", "/sdcard")
    nama = time.strftime("rekam%d%m-%H%M", time.localtime(t))
    tujuan = os.path.join(sd, "Movies", "kecil")
    os.makedirs(tujuan, exist_ok=True)
    print("\nDiproses, tunggu sampai muncul BERES. Video asli tidak diubah.\n")
    r = subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-stats", "-i", asal, "-an",
                        "-vf", "fps=10,scale=1600:-2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
                        "-maxrate", "1000k", "-bufsize", "2000k", "-force_key_frames", "expr:gte(t,n_forced*180)",
                        "-f", "segment", "-segment_time", "180", "-reset_timestamps", "1",
                        os.path.join(tujuan, nama + "_%02d.mp4")])
    selesai(r, tujuan, nama, "Movies > kecil")


def main():
    if sys.argv[1:] == ["video"]:
        return video()
    if sys.argv[1:] in (["jalan-mati"], ["jalan-nyala"]):
        sys.exit("Jalan otomatis sudah dihapus, kamu yang jalan. Jalankan saja: warungbot")
    if sys.argv[1:] == ["daftar"]:
        return daftar()
    os.makedirs(FOLDER, exist_ok=True)
    cfg = muat_setelan()
    hp = HP(cfg)
    try:
        if sys.argv[1:] == ["cek"]:
            return cek(hp)
        if b"uid=0" not in su_id():
            raise HPError("izin root ditolak. Buka Magisk/KernelSU, izinkan Termux.")
    except HPError as e:
        sys.exit("GAGAL: " + str(e))
    mesin = Mesin(hp, Pembaca(), cfg, FOLDER)
    try:
        panel = buat_panel(mesin, cfg["port"])
    except OSError:
        sys.exit("WarungBot sepertinya sudah jalan di sesi Termux lain.")
    threading.Thread(target=panel.serve_forever, daemon=True).start()
    volume = hp.dengar_volume(mesin.ganti_jalan)
    mesin.catat("VERSI 16: panel baru dengan saklar per fitur")
    mesin.catat(f"WarungBot jalan. Panel: http://127.0.0.1:{cfg['port']}", True)
    if volume:
        mesin.catat(f"Volume {cfg['tombol_jeda'].title()} 2x cepat = jeda / lanjut")
    try:
        while True:
            mesin.aman()
    except KeyboardInterrupt:
        mesin.catat("berhenti")


if __name__ == "__main__":
    main()
