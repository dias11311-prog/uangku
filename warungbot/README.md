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
- Restock begitu ada satu lingkaran stok merah: SEMUA barang dibuat minimal 15, diskon 10% sampai 20,
  diskon 15% ke atas sampai 25.
  Paling banyak memakai 70% uang. Uang sedikit: tiap barang dapat 10 dulu.
- Minigame tip: Hitung Kembalian Kilat dan Bungkus Rapi.
- Adu Warung mode LATIHAN. Mode peringkat mati, nyalakan lewat `adu_peringkat`.
- Kerja sampingan: nasi kotak, bagi sembako, gosok sajadah, pel Wipol, cuci piring, telusuri noda, dan kebun buah.
  Hanya yang gratis hari itu, upahnya diterima tanpa iklan.
- Sehari penuh: ikut kerja sampingan lewat tombol "Ikuti", ke warung 08.10, tutup 18.30, kerja malam
  jam 19.00, pulang, tidur. Jumat tidak ke warung. Joystick hanya menyusuri trotoar.
  Mati/nyala: `warungbot jalan-mati`, `warungbot jalan-nyala`.
- Jam kerja sampingan dicatat dari daftar di kanan atas. Kalau sudah jamnya selagi jaga warung, bot
  izin keluar warung, kerja, lalu balik jualan.
- Sapa warga yang ketemu di jalan, masing-masing sekali sehari. Berlaku juga waktu kamu yang jalan
  (`warungbot jalan-mati`).
- Sewa kios: pilih bayar nanti (tanpa denda) lalu kirim notifikasi.
- Energi 38% ke bawah selagi di warung: ngopi, lalu makan mi rebus.
- Tombol **Buka Warung** ditekan sendiri saat sudah jam buka.
- Mancing: mati. Nyalakan lewat `mancing`.

## Yang belum

Misi utama (kirim uang), cerita warga, menyeberang ke sawah, bayar utang lewat DANA, pulsa dan token. Layar yang belum dikenal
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
| `restock_jumlah`, `restock_diskon_kecil`, `restock_diskon_besar` | Stok yang dituju (15, 20, 25) |
| `restock_maks_persen_uang` | Batas uang sekali belanja (70) |
| `utang`, `minigame` | `false` untuk tidak menekan popup itu |
| `adu_peringkat` | `true` supaya bot juga main di mode peringkat |
| `sampingan` | `false` untuk mematikan kerja sampingan |
| `sampingan_kelipatan` | Berhenti di sekian kali target (2 = bonus penuh) |
| `energi_min` | Ngopi/makan di energi segini. `0` = mati |
| `auto_harian` | `false` untuk mematikan jalan otomatis |
| `jam_berangkat`, `jam_tutup`, `jam_pulang` | Jadwal, contoh `"18.30"` |
| `jam_kerja_terakhir` | Lewat jam ini tidak mulai kerja malam (19.10) |
| `izin_kerja`, `jam_izin_terakhir` | Boleh keluar warung untuk kerja sampingan, paling telat jam segini (16.00) |
| `energi_min_kerja` | Kerja sampingan dilewati di bawah energi segini (30) |
| `sapa_warga` | `false` untuk tidak menyapa warga |
| `energi_min_susur` | Mondar-mandir mencari warga hanya di atas energi segini (55) |
| `buka_warung` | `false` untuk tidak membuka warung sendiri |
| `mancing` | `true` supaya bot ikut memancing |
| `mancing_energi_min` | Berhenti mancing di energi segini (20) |
| `mancing_geser_detik` | Lemparan kejauhan: isi -0.1. Kurang jauh: 0.1 |
| `mode` | `klik` atau `seret` |

## Kalau game berubah

- Tata letak bergeser: blok TATA LETAK di `baca.py`.
- Barang baru: tambah nama di `dev/buat_template.py`, jalankan ulang.
- Alur melayani: `mesin.py`. Minigame: `minigame.py`, `mancing.py`, `sampingan.py`. Jadwal dan jalan: `harian.py`. Restock: `belanja.py`. Akses HP: `hp.py`.
- Tulisan tombol dan angka: `dev/panen.py`.
- Tes: `python dev/tes.py <folder screenshot> nunito-700.ttf`
