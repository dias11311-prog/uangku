# WarungBot

Melayani pembeli otomatis di Warung Life Simulator. Untuk Android root + Termux, layar 2400x1080.

## Pasang

    curl -fsSL https://raw.githubusercontent.com/dias11311-prog/uangku/claude/funny-pasteur-8bhpkz/warungbot/pasang.sh | bash

Di game: Pengaturan, pilih cara melayani **Klik** (bukan Seret).

## Pakai

| Perintah | Fungsi |
|---|---|
| `warungbot cek` | Tes root dan baca layar, tidak mengetuk apa pun |
| `warungbot` | Jalankan. Berhenti: Ctrl+C |
| `warungbot update` | Ambil versi terbaru, setelan pribadi tetap |

Volume Atas 2x cepat = jeda / lanjut (ganti lewat `tombol_jeda`: `atas` / `bawah`). Panel: http://127.0.0.1:8765

## Kirim rekaman layar

`warungbot daftar`: cuplikan tiap 10 detik, 8 menit per gambar, di Pictures/daftar.

`warungbot video`: pilih rekaman, hasilnya potongan 3 menit di Movies/kecil.

## Yang otomatis

- Layani pembeli, termasuk pesanan dua kolom.
- Pembeli minta ngutang: selalu **Kasih utang**.
- Restock saat lingkaran stok merah: 15 barang, diskon 10% jadi 20, diskon 15% ke atas jadi 25.
  Paling banyak memakai 70% uang. Uang sedikit: tiap barang dapat 10 dulu.
- Minigame tip: Hitung Kembalian Kilat dan Bungkus Rapi.
- Adu Warung mode LATIHAN. Mode peringkat mati, nyalakan lewat `adu_peringkat`.
- Kerja sampingan: nasi kotak, bagi sembako, gosok sajadah, pel Wipol, dan kebun buah. Kamu yang
  jalan ke tempatnya, bot main begitu minigamenya terbuka, lalu menerima upah tanpa iklan.
- Energi 38% ke bawah selagi di warung: ngopi, lalu makan mi rebus.
- Tombol **Buka Warung** ditekan sendiri saat sudah jam buka.
- Mancing: mati. Nyalakan lewat `mancing`.

## Yang belum

Tutup warung, tidur, jalan-jalan, bayar utang lewat DANA, pulsa dan token. Layar yang belum dikenal
disimpan ke `/sdcard/WarungBot/` supaya bisa ditambahkan.

## Setelan

Buat `~/.warungbot/config.json` berisi yang mau diubah saja, contoh `{"jeda_ketuk": 0.2}`.

| Kunci | Arti |
|---|---|
| `jeda_ketuk` | Jeda antar ketukan (detik). Naik sendiri kalau ada ketukan hilang |
| `tahan_ms` | Lama jari menekan. Naikkan ke 120 kalau ketukan sering tidak masuk |
| `tunggu_konfirmasi` | Batas menunggu angka naik sebelum ketuk ulang (detik) |
| `restock` | `false` untuk mematikan belanja otomatis |
| `restock_batas` | Dianggap tipis kalau stok segini atau kurang (5) |
| `restock_jumlah`, `restock_diskon_kecil`, `restock_diskon_besar` | Jumlah beli (15, 20, 25) |
| `restock_maks_persen_uang` | Batas uang sekali belanja (70) |
| `utang`, `minigame` | `false` untuk tidak menekan popup itu |
| `adu_peringkat` | `true` supaya bot juga main di mode peringkat |
| `sampingan` | `false` untuk mematikan kerja sampingan |
| `sampingan_kelipatan` | Berhenti di sekian kali target (2 = bonus penuh) |
| `energi_min` | Ngopi/makan di energi segini. `0` = mati |
| `buka_warung` | `false` untuk tidak membuka warung sendiri |
| `mancing` | `true` supaya bot ikut memancing |
| `mancing_energi_min` | Berhenti mancing di energi segini (20) |
| `mancing_geser_detik` | Lemparan kejauhan: isi -0.1. Kurang jauh: 0.1 |
| `mode` | `klik` atau `seret` |

## Kalau game berubah

- Tata letak bergeser: blok TATA LETAK di `baca.py`.
- Barang baru: tambah nama di `dev/buat_template.py`, jalankan ulang.
- Alur melayani: `mesin.py`. Minigame: `minigame.py`, `mancing.py`, `sampingan.py`. Restock: `belanja.py`. Akses HP: `hp.py`.
- Tulisan tombol dan angka: `dev/panen.py`.
- Tes: `python dev/tes.py <folder screenshot> nunito-700.ttf`
