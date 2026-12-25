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

Volume Bawah 2x cepat = jeda / lanjut. Panel: http://127.0.0.1:8765

## Yang belum otomatis

Kembalian, hutang, QRIS, belanja stok, dan tutup warung. Layar yang belum dikenal
disimpan ke `/sdcard/WarungBot/` supaya bisa ditambahkan.

## Setelan

Buat `~/.warungbot/config.json` berisi yang mau diubah saja, contoh `{"jeda_antar_barang": 0.4}`.

| Kunci | Arti |
|---|---|
| `jeda_antar_barang` | Jeda setelah barang masuk (detik) |
| `tahan_ms` | Lama jari menekan. Naikkan ke 120 kalau ketukan sering tidak masuk |
| `tunggu_konfirmasi` | Batas menunggu angka naik sebelum ketuk ulang (detik) |
| `mode` | `klik` atau `seret` |

## Kalau game berubah

- Tata letak bergeser: blok TATA LETAK di `baca.py`.
- Barang baru: tambah nama di `dev/buat_template.py`, jalankan ulang.
- Alur melayani: `mesin.py`. Akses HP: `hp.py`.
- Tes: `python dev/tes.py <folder screenshot> nunito-700.ttf`
