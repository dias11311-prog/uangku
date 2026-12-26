"""Otak bot: baca pesanan, ketuk barang, pastikan angkanya naik, baru lanjut."""
import base64
import json
import os
import threading
import time

import numpy as np

from angkut import Angkut
from baca import LEBAR, TINGGI
from belanja import Belanja, StokKurang
from harian import Harian
from hp import HPError, png
from iklan import Iklan
from layar import Bawaan
from mancing import Mancing
from minigame import Adu, Bungkus, Kembalian, Popup
from laundry import Laundry
from lawan import Preman, Tebak
from sampingan import (Antar, Cuci, Energi, Gosok, Jalan, Kebun, Noda, Obrolan, Packing, Pel, Pilih, Rengginang,
                       Selipan)
from tampilan import BELUM_DIUKUR, Jari, Tampilan

class BelumDiukur:
    """Kebun di tampilan baru: letaknya belum pernah terekam, jadi bot tidak asal menekan.

    Layarnya disimpan supaya bisa dipelajari.
    """
    nama = "belum diukur"

    def __init__(self, mesin):
        self.m, self.kabar, self.foto = mesin, -1e9, -1e9

    def kenal(self, a):
        n = self.m.tampilan.nama(a)
        self.apa = n if n in BELUM_DIUKUR else None
        return self.apa is not None

    def kerja(self, a):
        m = self.m
        kini = m.jam.time()
        if kini - self.kabar > 600:
            m.catat(f"{self.apa}: tampilannya berubah dan belum dipelajari bot, kamu main dulu. Layarnya disimpan.", True)
            self.kabar = kini
        m.status = f"{self.apa}: kamu yang main, bot menyimpan layarnya"
        if kini - self.foto > 1.5:
            self.foto = kini
            m.tangkap(a, self.apa + "-baru")
        m.jam.sleep(0.3)


UKURAN_TOMBOL = 36     # setengah sisi potongan gambar tombol yang diajarkan
MAKS_TANGKAPAN = 40


class Mesin:
    def __init__(self, hp, pembaca, cfg, folder, jam=time):
        self.hp, self.pembaca, self.cfg, self.folder, self.jam = Jari(hp), pembaca, cfg, folder, jam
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
        self.tampilan = Tampilan(self.bawaan)
        self._asli = None                   # gambar layar sebelum dikembalikan ke letak lama
        self.konteks = None                 # layar terakhir yang dikenal: "warung", "luar", "mancing", "kerja"
        self.belanja = Belanja(self)
        self.harian = Harian(self)
        self.modul = [Popup(self), Kembalian(self), Bungkus(self), Adu(self), Mancing(self),
                      Pilih(self), Pel(self), Gosok(self), Kebun(self), Cuci(self), Noda(self), Packing(self), Antar(self), Angkut(self), Rengginang(self),
                      StokKurang(self), BelumDiukur(self), Preman(self), Tebak(self), Laundry(self), Selipan(self), Obrolan(self), Jalan(self)]
        self.energi = Energi(self)
        self.iklan = Iklan(self)
        self._modul_akhir = None
        self._cek_stok = 0.0
        self._slot_kosong = set()           # slot yang isinya bukan barang
        self.jeda = cfg["jeda_ketuk"]       # melambat sendiri kalau ada ketukan yang hilang
        try:
            with open(os.path.join(folder, "rak.json")) as f:
                self.peta = {n: tuple(t) for n, t in json.load(f).items()}
        except (OSError, ValueError, AttributeError, TypeError):
            self.peta = {}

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

    def tangkap(self, layar, alasan, paksa=False):
        """Simpan layar yang belum dikenal, tanpa duplikat, untuk memperbarui bot."""
        if self._asli and layar is self._asli[0]:
            layar = self._asli[1]
        kecil = layar[20::60, 20::60].astype(np.int16)
        if not paksa and any(np.abs(kecil - k).mean() < 14 for k in self._tangkap_kecil) or \
                len(self._tangkap_kecil) >= MAKS_TANGKAPAN:
            return
        self._tangkap_kecil.append(kecil)
        nama = time.strftime("%m%d-%H%M%S-") + alasan + ".png"
        # Menyimpan gambar bisa makan beberapa detik di HP, jangan sampai pembeli menunggu.
        threading.Thread(target=self._simpan_tangkapan, args=(nama, layar), daemon=True).start()
        self.catat("layar disimpan: " + nama)

    def _simpan_tangkapan(self, nama, layar):
        try:
            data = png(layar)
            with open(os.path.join(self.folder, "tangkapan", nama), "wb") as f:
                f.write(data)
            self.hp.simpan_publik(nama, data)
        except (OSError, HPError):
            pass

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

    # ---------- layar ----------
    def _frame(self, petak=None):
        """petak: bagian layar (letak lama) yang dibutuhkan, supaya minigame yang buru-buru lebih cepat."""
        a = self.hp.layar()
        self.hp.baru = None
        if a.shape[:2] == (LEBAR, TINGGI):
            return None                     # layar tegak: game tidak di depan
        if a.shape[:2] != (TINGGI, LEBAR):
            raise HPError(f"resolusi {a.shape[1]}x{a.shape[0]}, bot ini dibuat untuk {LEBAR}x{TINGGI}")
        nama = self.tampilan.nama(a)
        self.hp.baru = self._asli = None
        if nama and nama not in BELUM_DIUKUR:
            asli, a = a, self.tampilan.ke_lama(a, nama, petak)
            self.hp.baru, self._asli = nama, (a, asli)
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

    # ---------- posisi rak ----------
    def _ingat(self, nama, titik):
        self.peta = {n: t for n, t in self.peta.items() if t != titik}
        self.peta[nama] = titik
        with open(os.path.join(self.folder, "rak.json"), "w") as f:
            json.dump(self.peta, f)

    def _slot(self, baris, layar):
        nama = baris["nama"]
        if nama in self.peta:
            if self.pembaca.masih_cocok(nama, layar, self.peta[nama]):
                return self.peta[nama]
            del self.peta[nama]
        r = self.pembaca.cari_di_rak(baris, self.pembaca.rak(layar))
        if r is None:
            return None
        if nama:
            self._ingat(nama, (r["x"], r["y"]))
        return r["x"], r["y"]

    def _hafalkan_rak(self, layar):
        """Selagi menganggur, kenali satu slot yang belum dihafal. True kalau ada yang dikerjakan."""
        kenal = set(self.peta.values()) | self._slot_kosong
        for r in self.pembaca.rak(layar):
            t = (r["x"], r["y"])
            if t not in kenal:
                nama = self.pembaca.kenali_slot(r)
                if nama:
                    self._ingat(nama, t)
                else:
                    self._slot_kosong.add(t)
                return True
        return False

    # ---------- melayani ----------
    def _ketuk_barang(self, titik):
        """Ketuk sederet barang. False kalau pesanannya keburu ganti di tengah jalan."""
        if self.cfg["mode"] == "seret":
            for t in titik:
                self.hp.seret(*t, *self.cfg["titik_kresek"])
        else:
            self.hp.ketuk_banyak(titik, self.jeda)

    def layani(self, layar, pesanan):
        mulai, sebagian = self.jam.time(), False
        # Kalau ada yang belum jelas (kertas masih bergerak), baca ulang sampai dua kali sama.
        for _ in range(8):
            if all(b["lengkap"] or (b["nama"] and b["jumlah"]) for b in pesanan):
                break
            lama = [(b["nama"], b["jumlah"]) for b in pesanan]
            self.jam.sleep(0.08)
            layar, pesanan = self._baca()
            if not pesanan:
                return
            kini = [(b["nama"], b["jumlah"]) for b in pesanan]
            if kini == lama and all(b["jumlah"] or b["lengkap"] for b in pesanan):
                break
            # Kertasnya diam tapi satu-dua angka tertutup tulisan "+Rp5.000": kerjakan yang jelas dulu.
            jelas = [b for b in pesanan if b["nama"] and b["jumlah"] and b["jumlah"][0] < b["jumlah"][1]]
            if kini == lama and jelas:
                sebagian = True
                break
        else:
            self.status = "pesanan belum terbaca jelas"
            self.tangkap(layar, "pesanan-tak-terbaca")
            return

        tanda = self._tanda(pesanan)
        for b in pesanan:
            if sebagian and not (b["lengkap"] or (b["nama"] and b["jumlah"])):
                b["jumlah"] = (0, 0)                # belum terbaca: dikerjakan di putaran berikutnya
            b["jumlah"] = b["jumlah"] or (1, 1)     # hijau tapi angkanya kabur: sudah lengkap
        ada = [b["jumlah"][0] for b in pesanan]
        minta = [b["jumlah"][1] for b in pesanan]
        nama = [b["nama"] or "barang tak dikenal" for b in pesanan]
        self.catat("pesanan: " + ", ".join(f"{n} {a}/{m}" for n, a, m in zip(nama, ada, minta)))
        self.status = "melayani"
        slot = [self._slot(b, layar) if a < m else None for b, a, m in zip(pesanan, ada, minta)]
        gagal, tunda, sudah_lapor = [0] * len(ada), [0.0] * len(ada), set()
        pertama = None

        def macet(i, pesan, alasan):
            tunda[i] = self.jam.time() + self.cfg["jeda_coba_lagi_macet"]
            if i not in sudah_lapor:
                sudah_lapor.add(i)
                self.catat(pesan, True)
                self.tangkap(self.terakhir, alasan)

        while self.jalan and any(a < m for a, m in zip(ada, minta)):
            kini = self.jam.time()
            siap = [i for i in range(len(ada)) if ada[i] < minta[i] and tunda[i] <= kini]
            for i in [i for i in siap if slot[i] is None]:
                a, p = self._baca()
                if not p or self._tanda(p) != tanda:
                    break
                slot[i] = self._slot(p[i], a)
                if slot[i] is None:
                    macet(i, f"{nama[i]} tidak ketemu di rak", "barang-tak-ketemu")
            siap = [i for i in siap if slot[i] is not None]
            if not siap:
                self.jam.sleep(0.3)
                hasil = self._cek(tanda, ada)
                if hasil is None:
                    break
                ada = hasil
                continue

            # Barang berbeda diketuk bergantian, lebih jarang hilang daripada satu barang beruntun.
            kurang = {i: minta[i] - ada[i] for i in siap}
            antre = []
            while any(kurang.values()):
                for i in siap:
                    if kurang[i]:
                        kurang[i] -= 1
                        antre.append(slot[i])
            pertama = pertama or self.jam.time()
            sebelum = list(ada)
            for n in range(0, len(antre), 6):
                self._ketuk_barang(antre[n:n + 6])
                # Pesanan panjang: pastikan pembelinya masih sama sebelum lanjut.
                if n + 6 < len(antre) and self._cek(tanda, ada) is None:
                    break

            # Tunggu angkanya berhenti naik. Baru sesudah itu sisanya dianggap ketukan hilang,
            # supaya tidak kelebihan barang.
            batas = self.jam.time() + self.cfg["tunggu_konfirmasi"]
            while True:
                hasil = self._cek(tanda, ada)
                if hasil is None or all(hasil[i] >= minta[i] for i in siap):
                    break
                if hasil != ada:
                    ada, batas = hasil, self.jam.time() + self.cfg["tunggu_konfirmasi"]
                elif self.jam.time() >= batas:
                    break
                self.jam.sleep(0.03)
            if hasil is None:
                ada = list(minta) if len(siap) == sum(s < m for s, m in zip(sebelum, minta)) else ada
                break
            ada = hasil
            hilang = [i for i in siap if ada[i] < minta[i]]
            for i in hilang:
                gagal[i] = 0 if ada[i] > sebelum[i] else gagal[i] + 1
                if gagal[i] >= self.cfg["maks_ulang"]:
                    gagal[i] = 0
                    macet(i, f"{nama[i]} tidak mau masuk, kemungkinan stok habis", "barang-macet")
            if any(ada[i] > sebelum[i] for i in siap):
                # Ada yang masuk dan ada yang hilang = terlalu cepat untuk HP ini.
                if hilang:
                    self.jeda = min(self.jeda * 1.3, 0.45)
                    self.catat(f"ada ketukan hilang, jeda jadi {self.jeda:.2f} dtk")
                else:
                    self.jeda = max(self.jeda * 0.97, self.cfg["jeda_ketuk"])

        if not self.jalan:
            return
        if sebagian:
            return
        if all(a >= m for a, m in zip(ada, minta)):
            self.selesai += 1
            self.catat(f"pesanan lengkap dalam {self.jam.time() - mulai:.1f} dtk "
                       f"(mulai ketuk {(pertama or mulai) - mulai:.1f} dtk, total {self.selesai})")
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
            self.jam.sleep(0.05)
        return None

    def _setelah_lengkap(self, tanda):
        """Tunggu kertas berganti. Kalau diam, rekam layarnya: itu langkah yang belum dikenal bot."""
        self.status = "menunggu pembayaran"
        mulai = self.jam.time()
        while self.jalan and self.jam.time() - mulai < 6:
            self.jam.sleep(0.15)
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

    def _catat_konteks(self, modul):
        if modul.nama == "jalan":
            self.konteks = {"luar": "luar", "warung": "warung"}.get(modul.apa, self.konteks)
        elif modul.nama == "mancing" or modul.nama == "belum diukur":
            self.konteks = "mancing"
        elif modul.nama not in ("popup", "selipan", "obrolan"):
            self.konteks = "kerja"

    def langkah(self):
        """Satu putaran. Dipanggil terus oleh program utama."""
        if not self.jalan:
            self.status = "JEDA"
            self.hp.baru = None
            self.jam.sleep(0.4)
            return
        self.hp.baru = None                 # iklan dan tombol belajar memakai letak layar apa adanya
        if self.iklan.langkah():
            self._asing_sejak = self._modul_akhir = None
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
        if self.iklan.lihat(a):
            return
        # Lagi jalan: warga cuma sebentar di dekat kita, jadi jangan periksa layar lain dulu.
        jalan = self.modul[-1]
        if self._modul_akhir is None and jalan.lapang(a) and jalan.kenal(a):
            self._asing_sejak, self.terakhir, self.konteks = None, a, "luar"
            jalan.kerja(a)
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
                    # Popup dan dialog muncul di atas layar jalan, jadi modul itu tidak boleh menempel.
                    self._modul_akhir = None if modul.nama == "jalan" else modul
                    self.terakhir = a
                    self.iklan.kenal_game()
                    self._catat_konteks(modul)
                    modul.kerja(a)
                    return
        else:
            self.terakhir, self.konteks = a, "warung"
            self.iklan.kenal_game()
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
            if p == [] and self.jam.time() - self._cek_stok > 3:
                self._cek_stok = self.jam.time()
                if self.energi.perlu(a):
                    self.energi.kerja()
                    return
                if self.belanja.perlu(a):
                    self.belanja.kerja()
                    return
                if self._hafalkan_rak(a):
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
