#!/usr/bin/env python3
"""WarungBot: melayani pembeli otomatis di Warung Life Simulator.

    python warungbot.py          jalan (panel di http://127.0.0.1:8765)
    python warungbot.py cek      tes root + baca layar, tanpa mengetuk apa pun
"""
import json
import os
import re
import sys
import threading
import time
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

from baca import Pembaca
from hp import HP, HPError, png
from mesin import Mesin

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
    with open(os.path.join(SINI, "panel.html"), "rb") as f:
        halaman = f.read()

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
            if self.path == "/":
                return self.kirim(halaman, "text/html; charset=utf-8")
            if self.path == "/status":
                return self.kirim({
                    "jalan": mesin.jalan, "status": mesin.status, "selesai": mesin.selesai,
                    "gagal": mesin.gagal, "log": mesin.log[-60:], "ada_layar": mesin.terakhir is not None,
                    "tombol": [t["nama"] for t in mesin.tombol],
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


def main():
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
