"""Otak bot: baca pesanan, ketuk barang, pastikan angkanya naik, baru lanjut."""
import base64
import json
import os
import time

import numpy as np

from baca import LEBAR, TINGGI
from belanja import Belanja
from hp import HPError, png
from layar import Bawaan
from mancing import Mancing
from minigame import Adu, Bungkus, Kembalian, Popup

UKURAN_TOMBOL = 36     # setengah sisi potongan gambar tombol yang diajarkan
MAKS_TANGKAPAN = 40


class Mesin:
    def __init__(self, hp, pembaca, cfg, folder, jam=time):
        self.hp, self.pembaca, self.cfg, self.folder, self.jam = hp, pembaca, cfg, folder, jam
        self.jalan = True
        self.status = "mulai"
        self.log = []
        self.terakhir = None                # frame game terakhir, untuk panel "ajari tombol"
        self.selesai = self.gagal = 0
        self._tangkap_kecil = []
        self._asing_sejak = None
        self._riwayat_tombol = {}
        self._mati = set()
        self._pesan_error = None
        os.makedirs(os.path.join(folder, "tangkapan"), exist_ok=True)
        self.tombol = self._muat_tombol()
        self.bawaan = Bawaan(pembaca)
        self.belanja = Belanja(self)
        self.modul = [Popup(self), Kembalian(self), Bungkus(self), Adu(self), Mancing(self)]
        self._modul_akhir = None

    # ---------- catatan ----------
    def catat(self, teks, penting=False):
        self.log.append(time.strftime("%H:%M:%S ") + teks)
        del self.log[:-200]
        print(self.log[-1], flush=True)
        if penting:
            self.hp.notifikasi(teks)

    def ganti_jalan(self):
        self.jalan = not self.jalan
        self.catat("LANJUT" if self.jalan else "JEDA", penting=True)

    def tangkap(self, layar, alasan):
        """Simpan layar yang belum dikenal, tanpa duplikat, untuk memperbarui bot."""
        kecil = layar[20::60, 20::60].astype(np.int16)
        if any(np.abs(kecil - k).mean() < 14 for k in self._tangkap_kecil) or \
                len(self._tangkap_kecil) >= MAKS_TANGKAPAN:
            return
        self._tangkap_kecil.append(kecil)
        nama = time.strftime("%m%d-%H%M%S-") + alasan + ".png"
        data = png(layar)
        with open(os.path.join(self.folder, "tangkapan", nama), "wb") as f:
            f.write(data)
        try:
            self.hp.simpan_publik(nama, data)
        except HPError:
            pass
        self.catat("layar disimpan: " + nama)

    # ---------- tombol yang diajarkan ----------
    def _berkas_tombol(self):
        return os.path.join(self.folder, "tombol.json")

    def _muat_tombol(self):
        try:
            with open(self._berkas_tombol()) as f:
                return json.load(f)
        except (OSError, ValueError):
            return []

    def _simpan_tombol(self):
        sementara = self._berkas_tombol() + ".baru"
        with open(sementara, "w") as f:
            json.dump(self.tombol, f)
        os.replace(sementara, self._berkas_tombol())

    def ajari(self, layar, nama, x, y):
        s = UKURAN_TOMBOL
        x, y = min(max(x, s + 8), LEBAR - s - 8), min(max(y, s + 8), TINGGI - s - 8)
        a = np.ascontiguousarray(layar[y - s:y + s, x - s:x + s])
        self.tombol = [t for t in self.tombol if t["nama"] != nama] + [
            {"nama": nama, "x": x, "y": y, "gambar": base64.b64encode(a.tobytes()).decode()}]
        self._mati.discard(nama)
        self._simpan_tombol()
        self.catat("tombol diajarkan: " + nama)

    def lupakan(self, nama):
        self.tombol = [t for t in self.tombol if t["nama"] != nama]
        self._simpan_tombol()

    def _tombol_terlihat(self, layar):
        s = UKURAN_TOMBOL
        for t in self.tombol:
            if t["nama"] in self._mati:
                continue
            a = np.frombuffer(base64.b64decode(t["gambar"]), np.uint8).reshape(2 * s, 2 * s, 3)[::2, ::2]
            for dy in (0, -4, 4):
                for dx in (0, -4, 4):
                    x, y = t["x"] + dx, t["y"] + dy
                    b = layar[y - s:y + s, x - s:x + s][::2, ::2]
                    if np.abs(a.astype(np.int16) - b).mean() < 14:
                        return t
        return None

    def _tekan_tombol(self, t):
        kini = self.jam.time()
        r = [w for w in self._riwayat_tombol.get(t["nama"], []) if kini - w < 25] + [kini]
        self._riwayat_tombol[t["nama"]] = r
        if len(r) > 6:
            self._mati.add(t["nama"])
            self.catat(f"tombol {t['nama']} ditekan terus tapi tidak hilang, dimatikan dulu", True)
            return
        self.catat("tekan tombol: " + t["nama"])
        self.hp.ketuk(t["x"], t["y"])
        self.jam.sleep(1.0)

    # ---------- melayani ----------
    def _frame(self):
        a = self.hp.layar()
        if a.shape[:2] == (LEBAR, TINGGI):
            return None                     # layar tegak: game tidak di depan
        if a.shape[:2] != (TINGGI, LEBAR):
            raise HPError(f"resolusi {a.shape[1]}x{a.shape[0]}, bot ini dibuat untuk {LEBAR}x{TINGGI}")
        return a

    def _baca(self):
        a = self._frame()
        if a is None:
            return None, None
        p = self.pembaca.pesanan(a)
        if p is not None:
            self.terakhir = a
        return a, p

    @staticmethod
    def _tanda(pesanan):
        return [(b["nama"], b["jumlah"][1] if b["jumlah"] else None) for b in pesanan]

    def _ketuk_barang(self, slot):
        if self.cfg["mode"] == "seret":
            self.hp.seret(slot["x"], slot["y"], *self.cfg["titik_kresek"])
        else:
            self.hp.ketuk(slot["x"], slot["y"])

    def layani(self, layar, pesanan):
        # Baca dua kali sampai sama, supaya tidak salah baca saat kertas masih bergerak.
        for _ in range(6):
            self.jam.sleep(0.12)
            lama = [(b["nama"], b["jumlah"]) for b in pesanan]
            layar, pesanan = self._baca()
            if not pesanan:
                return
            if [(b["nama"], b["jumlah"]) for b in pesanan] == lama and \
                    all(b["jumlah"] or b["lengkap"] for b in pesanan):
                break
        else:
            self.status = "pesanan belum terbaca jelas"
            self.tangkap(layar, "pesanan-tak-terbaca")
            return

        tanda = self._tanda(pesanan)
        for b in pesanan:
            b["jumlah"] = b["jumlah"] or (1, 1)     # hijau tapi angkanya kabur: sudah lengkap
        self.catat("pesanan: " + ", ".join(f"{b['nama'] or '???'} {b['jumlah'][0]}/{b['jumlah'][1]}" for b in pesanan))
        rak = self.pembaca.rak(layar)
        slot = [self.pembaca.cari_di_rak(b, rak) for b in pesanan]
        ada = [b["jumlah"][0] for b in pesanan]
        minta = [b["jumlah"][1] for b in pesanan]
        gagal = [0] * len(ada)
        tunda = [0.0] * len(ada)            # baris yang macet dicoba lagi setelah waktu ini
        sudah_lapor = set()

        while self.jalan:
            kini = self.jam.time()
            sisa = [i for i in range(len(ada)) if ada[i] < minta[i]]
            if not sisa:
                break
            siap = [i for i in sisa if tunda[i] <= kini]
            if not siap:
                self.jam.sleep(0.4)
                hasil = self._cek(tanda, ada)
                if hasil is None:
                    break
                ada = hasil
                continue
            i = siap[0]
            nama = pesanan[i]["nama"] or "barang tak dikenal"
            if slot[i] is None:
                a, p = self._baca()
                if not p or self._tanda(p) != tanda:
                    break
                slot[i] = self.pembaca.cari_di_rak(p[i], self.pembaca.rak(a))
                if slot[i] is None:
                    if i not in sudah_lapor:
                        sudah_lapor.add(i)
                        self.catat(f"{nama} tidak ketemu di rak", True)
                        self.tangkap(a, "barang-tak-ketemu")
                    tunda[i] = self.jam.time() + self.cfg["jeda_coba_lagi_macet"]
                    continue
            self.status = f"ambil {nama} {ada[i] + 1}/{minta[i]}"
            self._ketuk_barang(slot[i])
            batas = self.jam.time() + self.cfg["tunggu_konfirmasi"]
            sebelum = ada[i]
            while True:
                hasil = self._cek(tanda, ada)
                if hasil is None or hasil[i] > sebelum or self.jam.time() >= batas:
                    break
                self.jam.sleep(0.05)
            if hasil is None:
                ada[i] += 1                 # ketukan terakhir melengkapi pesanan, kertas langsung ganti
                break
            ada = hasil
            if ada[i] > sebelum:
                gagal[i] = 0
                self.jam.sleep(self.cfg["jeda_antar_barang"])
                continue
            gagal[i] += 1
            if gagal[i] < self.cfg["maks_ulang"]:
                self.catat(f"ketukan {nama} belum masuk, ulang")
                continue
            gagal[i] = 0
            tunda[i] = self.jam.time() + self.cfg["jeda_coba_lagi_macet"]
            if i not in sudah_lapor:
                sudah_lapor.add(i)
                self.catat(f"{nama} tidak mau masuk, kemungkinan stok habis", True)
                self.tangkap(self.terakhir, "barang-macet")

        if not self.jalan:
            return
        if all(a >= m for a, m in zip(ada, minta)):
            self.selesai += 1
            self.catat(f"pesanan lengkap (total {self.selesai})")
            self._setelah_lengkap(tanda)
        else:
            self.gagal += 1
            self.catat(f"pembeli pergi / pesanan berubah sebelum lengkap (total {self.gagal})")

    def _cek(self, tanda, ada):
        """Jumlah terbaru tiap baris; None kalau pesanannya sudah berganti/hilang."""
        for _ in range(3):
            _, p = self._baca()
            if p and len(p) == len(tanda):
                cocok = True
                baru = list(ada)
                for i, (b, (nama, minta)) in enumerate(zip(p, tanda)):
                    if b["jumlah"] is None:
                        if b["lengkap"]:
                            baru[i] = max(baru[i], minta or 1)
                        continue            # kalau tidak hijau: sedang beranimasi
                    if (minta and b["jumlah"][1] != minta) or (b["nama"] and nama and b["nama"] != nama):
                        cocok = False
                    baru[i] = b["jumlah"][0]
                if cocok:
                    return baru
            self.jam.sleep(0.1)
        return None

    def _setelah_lengkap(self, tanda):
        """Tunggu kertas berganti. Kalau diam, rekam layarnya: itu langkah yang belum dikenal bot."""
        self.status = "menunggu pembayaran"
        mulai = self.jam.time()
        while self.jalan and self.jam.time() - mulai < 6:
            self.jam.sleep(0.4)
            a, p = self._baca()
            if a is None:
                return
            if p is None or self._tanda(p) != tanda:
                return                      # sudah dibayar, atau muncul popup
            t = self._tombol_terlihat(a)
            if t and self.hp.game_di_depan():
                self._tekan_tombol(t)
                return
            if self.jam.time() - mulai > 1.5:
                self.tangkap(a, "setelah-lengkap")
        self.catat("pesanan sudah lengkap tapi game menunggu sesuatu, cek HP", True)

    def langkah(self):
        """Satu putaran. Dipanggil terus oleh program utama."""
        if not self.jalan:
            self.status = "JEDA"
            self.jam.sleep(0.4)
            return
        if self.hp.game_di_depan() is False:
            self.status = "game tidak di depan, bot diam"
            self._asing_sejak = None
            self.jam.sleep(1.5)
            return
        a = self._frame()
        if a is None:
            self.status = "layar tegak, bot diam"
            self.jam.sleep(1.5)
            return
        # Minigame butuh cepat: cek dulu apakah masih di layar yang sama seperti tadi.
        if self._modul_akhir and self._modul_akhir.kenal(a):
            self.terakhir = a
            self._modul_akhir.kerja(a)
            return
        self._modul_akhir = None
        p = self.pembaca.pesanan(a)
        if p is None:
            for modul in self.modul:
                if modul.kenal(a):
                    self._asing_sejak = None
                    self._modul_akhir = modul
                    self.terakhir = a
                    modul.kerja(a)
                    return
        else:
            self.terakhir = a
        belum = p and any(not b["lengkap"] and (b["jumlah"] is None or b["jumlah"][0] < b["jumlah"][1]) for b in p)
        if belum:
            self._asing_sejak = None
            self.layani(a, p)
            return
        t = self._tombol_terlihat(a) if self.hp.game_di_depan() else None
        if t:
            self._asing_sejak = None
            self._tekan_tombol(t)
            return
        if p is None:
            self.status = "layar tidak dikenal"
            self.terakhir = a
            kini = self.jam.time()
            if self._asing_sejak is None:
                self._asing_sejak = [kini, False]
            lama = kini - self._asing_sejak[0]
            if lama > 1.5 and self.hp.game_di_depan():
                self.tangkap(a, "layar-asing")
            if lama > 12 and not self._asing_sejak[1]:
                self._asing_sejak[1] = True
                self.catat("ada layar yang belum dikenal bot, cek HP", True)
        else:
            self._asing_sejak = None
            self.status = "menunggu pembeli"
            if p == [] and self.belanja.perlu(a):
                self.belanja.kerja()
                return
        self.jam.sleep(self.cfg["jeda_nganggur"])

    def aman(self):
        """langkah() yang tidak bisa mematikan bot."""
        try:
            self.langkah()
            self._pesan_error = None
        except HPError as e:
            self.status = "gangguan: " + str(e)
            if str(e) != self._pesan_error:
                self._pesan_error = str(e)
                self.catat(self.status, True)
            self.jam.sleep(3)
