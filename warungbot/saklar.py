"""Saklar dan angka yang bisa diubah dari panel. Yang diubah disimpan di ~/.warungbot/config.json."""
import json
import os
import re
import threading

# (judul, [(kunci, nama, keterangan)])
FITUR = [
    ("Warung", [
        ("melayani", "Melayani pembeli", "Ketuk barang sesuai kertas pesanan"),
        ("buka_warung", "Buka warung sendiri", "Tekan Buka Warung sebelum jam tutup"),
        ("restock", "Restock lewat HP", "Belanja kalau ada stok merah"),
        ("utang", "Kasih utang", "Mati: kamu yang pilih di popupnya"),
        ("utang_dana", "Utang lewat DANA", "Cicil 0% didahulukan daripada buku utang"),
        ("tagih_penuh", "Tagih utang penuh", "Mati: kamu yang pilih di popupnya"),
        ("lawan_preman", "Lawan preman", "Terima tantangan dan mainkan"),
        ("minigame", "Terima ajakan main", "Tekan Main! kalau pembeli mengajak"),
    ]),
    ("Luar warung", [
        ("sapa_warga", "Sapa warga", "Satu kali per orang per hari"),
        ("mancing", "Mancing", "Lempar, tarik, angkat. Lanjut tetap kamu yang tekan"),
        ("sampingan", "Kerja sampingan", "Mati: semua di daftar kerja sampingan ikut mati"),
        ("upah_otomatis", "Terima upah biasa sendiri", "Mati: kamu bisa pilih 2x lewat iklan"),
        ("iklan_tutup", "Tutup iklan", "Lewati dan tekan X setelah iklan selesai"),
    ]),
]
KERJA = [("nasi kotak", "Nasi kotak"), ("sembako", "Bagi sembako"), ("rengginang", "Bikin rengginang"),
         ("packing", "Packing pesanan"), ("antar", "Antar pesanan"), ("angkut", "Angkut material"),
         ("panen padi", "Panen padi"), ("laundry", "Laundry"), ("masjid", "Gosok sajadah"), ("wipol", "Pel masjid"),
         ("sunlight", "Cuci piring"), ("telusuri", "Telusuri noda"), ("kebun", "Kebun buah")]
WARUNG = [("kembalian", "Hitung kembalian"), ("bungkus", "Bungkus rapi"), ("tebak", "Tebak pesanan"),
          ("adu", "Adu warung, latihan")]
# (kunci, nama, satuan, paling kecil, paling besar)
ANGKA = [
    ("restock_jumlah", "Stok yang dituju", "barang", 5, 60),
    ("restock_diskon_kecil", "Saat promo 10%", "barang", 5, 60),
    ("restock_diskon_besar", "Saat promo 15% ke atas", "barang", 5, 60),
    ("restock_maks_persen_uang", "Uang yang boleh dipakai", "%", 10, 100),
    ("energi_min", "Ngopi atau makan di energi", "%, 0 = mati", 0, 90),
    ("energi_min_kerja", "Tolak kerja di bawah energi", "%", 0, 90),
    ("mancing_energi_min", "Berhenti mancing di energi", "%", 0, 90),
    ("jam_tutup", "Jangan buka warung lewat jam", "", None, None),
]
BOLEH = {k for _, isi in FITUR for k, _, _ in isi}
GAME = dict(KERJA + WARUNG)
_kunci = threading.Lock()


def keadaan(cfg):
    """Untuk panel: isi semua saklar dan angka sekarang."""
    mati = cfg.get("game_mati", [])
    return {**{k: bool(cfg[k]) for k in BOLEH}, **{"game:" + g: g not in mati for g in GAME},
            **{k: cfg[k] for k, *_ in ANGKA}}


def daftar():
    game = lambda isi: [("game:" + k, n, "") for k, n in isi]
    return {"fitur": FITUR + [("Kerja sampingan", game(KERJA)), ("Minigame warung", game(WARUNG))], "angka": ANGKA}


def atur(cfg, folder, kunci, nilai):
    """Ubah satu setelan: langsung berlaku dan tersimpan. ValueError kalau tidak masuk akal. Hasil: kalimat catatan."""
    with _kunci:
        if kunci in BOLEH or kunci[:5] == "game:" and kunci[5:] in GAME:
            if not isinstance(nilai, bool):
                raise ValueError(kunci)
            nama = next((n for _, isi in FITUR for k, n, _ in isi if k == kunci), None) or GAME[kunci[5:]]
            teks = f"{nama}: {'NYALA' if nilai else 'MATI'}"
            if kunci[:5] == "game:":
                mati = [g for g in cfg.get("game_mati", []) if g != kunci[5:]]
                kunci, nilai = "game_mati", mati if nilai else mati + [kunci[5:]]
        else:
            nama, satuan, kecil, besar = next((a[1:] for a in ANGKA if a[0] == kunci), (None,) * 4)
            if nama is None:
                raise ValueError(kunci)
            if kecil is None:
                c = re.fullmatch(r"([01]?\d|2[0-3])[.:]([0-5]\d)", str(nilai))
                if not c:
                    raise ValueError(kunci)
                nilai = f"{int(c[1]):02d}.{c[2]}"
            elif isinstance(nilai, bool) or not isinstance(nilai, int) or not kecil <= nilai <= besar:
                raise ValueError(kunci)
            teks = f"{nama}: {nilai}"
        berkas = os.path.join(folder, "config.json")
        pribadi = {}
        if os.path.exists(berkas):
            with open(berkas) as f:
                pribadi = json.load(f)
        pribadi[kunci] = nilai
        with open(berkas + ".baru", "w") as f:
            json.dump(pribadi, f, indent=1)
        os.replace(berkas + ".baru", berkas)
        cfg[kunci] = nilai
    return teks
