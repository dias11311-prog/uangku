> **Pindah.** Kode terbaru ada di https://github.com/dias11311-prog/warungbot. Salinan di sini berhenti di VERSI 17;
> `pasang.sh` di sini cuma mengarahkan pemasangan lama ke repo baru.

# WarungBot

Melayani pembeli otomatis di Warung Life Simulator. Untuk Android root + Termux, layar 2400x1080.

## Pasang

    curl -fsSL https://raw.githubusercontent.com/dias11311-prog/warungbot/main/pasang.sh | bash

Di game: Pengaturan, pilih cara melayani **Klik** (bukan Seret).

## Pakai

| Perintah | Fungsi |
|---|---|
| `warungbot cek` | Tes root dan baca layar, tidak mengetuk apa pun |
| `warungbot` | Jalankan. Berhenti: Ctrl+C |
| `warungbot update` | Ambil versi terbaru, setelan pribadi tetap |

Volume Atas 2x cepat = jeda / lanjut (ganti lewat `tombol_jeda`: `atas` / `bawah`). Panel: http://127.0.0.1:8765

Di panel ada saklar per fitur, saklar per minigame, target stok, dan batas energi. Semuanya langsung berlaku dan tetap
tersimpan setelah update. Yang dimatikan tidak disentuh bot, kamu yang main. Supaya ada ikonnya di layar utama: buka panel
di Chrome, menu titik tiga, **Tambahkan ke layar utama**. Menyalakan bot dari mati tetap lewat Termux.

## Kirim rekaman layar

`warungbot daftar`: cuplikan tiap 10 detik, 8 menit per gambar, di Pictures/daftar.

`warungbot video`: pilih rekaman, hasilnya potongan 3 menit di Movies/kecil.

## Yang otomatis

- Layani pembeli, termasuk pesanan dua kolom.
- Pembeli minta ngutang: tombol biru **CICIL 0%** (DANA) kalau ada, kalau tidak **Kasih utang** di buku.
- Restock begitu ada satu lingkaran stok merah: SEMUA barang diisi sampai TOTAL stoknya 15, jadi yang dibeli
  cuma kekurangannya (stok 8 beli 7). Promo 15% ke atas sampai total 20.
  Daftar belanja selalu digulung ke paling atas, sebelum mengisi keranjang dan sebelum checkout.
  Barang yang sedang diantar kurir tidak dibeli lagi (paling lama `restock_tunggu_kurir` detik); barang merah lain tetap dibeli.
  Tidak ada batas berapa kali restock sehari. Kalau gagal, dicoba lagi 40 detik kemudian, lalu makin jarang.
  Paling banyak memakai 90% uang. Uang sedikit: tiap barang dapat 10 dulu.
- Pembeli datang soal utang: selalu **Tagih penuh**.
- Preman minta uang keamanan: selalu **Saya akan lawan!**, lalu bot yang menangkis dan memukul. Menang memakan banyak energi.
- Minigame tip: Hitung Kembalian Kilat, Bungkus Rapi, dan Tebak Pesanan Langganan.
- Adu Warung mode LATIHAN. Mode peringkat mati, nyalakan lewat `adu_peringkat`.
- Popup "Stok belum cukup": bot belanja lewat HP, lalu menunggu kurir.
- Kerja sampingan: nasi kotak, bikin rengginang, bagi sembako, gosok sajadah, pel Wipol, cuci piring, telusuri noda, packing pesanan, antar pesanan, angkut material, laundry Mba Giska, panen padi, dan kebun buah.
  Panen padi: yang kuning disabet, garisnya diputus di padi hijau (-1). Kebun: berhenti sendiri kalau tasnya penuh.
  Angkut material: ketukannya ditulis langsung ke layar sentuh supaya telatnya tetap. Kalau tidak sampai ke game,
  bot kembali ke cara biasa. Tiap sak dicatat di panel: `semen jatuh +8 piksel dari tengah`.
  Daftar yang urutannya berubah-ubah dibaca ulang tiap langkah. Hanya yang gratis hari itu; kalau pilihannya
  bukan soal kerja (misalnya ajakan Jumatan), kamu yang pilih. Upahnya kamu yang pilih: terima biasa atau tonton iklan untuk 2x.
- Jalan TIDAK otomatis: kamu yang menggerakkan Pak Misran, menekan "Ikuti", keluar-masuk warung, dan tidur.
- Sapa warga: begitu tombol "Sapa" muncul langsung ditekan. Yang sudah diajak ngobrol tidak disapa lagi
  sampai tanggal game berganti, juga setelah bot dimatikan lalu dinyalakan lagi.
- Iklan yang kamu buka sendiri (misalnya "Potongan harga"): ditunggu sampai garis biru di bawah penuh,
  lalu X aslinya dipencet. Kalau terlempar ke Play Store, bot pencet kembali. X palsu yang digambar di dalam
  iklan dilewati. Tanda skip (segitiga + garis, kadang bertulisan "Buka toko") juga dipencet, di kiri maupun
  kanan. Bot tidak memulai iklan dan tidak memencet "Instal". X yang bentuknya belum dikenal disimpan sebagai `iklan-tanpa-x`.
- Sewa kios: pilih bayar nanti (tanpa denda) lalu kirim notifikasi.
- Energi 38% ke bawah selagi di warung: ngopi, lalu makan mi rebus.
- Tombol **Buka Warung** ditekan sendiri saat sudah jam buka.
- Mancing. Bulatan emas/kuning/pink di air diincar duluan, kalau tidak ada baru bayangan hitam.
  Yang emas belum pernah diuji dengan layar asli; layarnya disimpan sebagai `mancing-emas`.
  Selagi membidik, bot membaca letak cincinnya, menggeser jari sampai lurus ke bulatan, lalu melepas saat jaraknya pas.
  Kalau semua bulatan di luar jangkauan, ditunggu dulu supaya energinya tidak terbuang.
  Begitu tulisan ketuk muncul langsung ditekan. "Lanjut" di hasil mancing tidak pernah ditekan bot.
  Di tampilan baru, layar bidiknya sudah diukur; layar gigit dan tarik dihitung dari letak lama dan disimpan sebagai
  `mancing-gigit` / `mancing-tarik` supaya bisa dicek.

## Yang belum

Misi utama (kirim uang), cerita warga, bayar utang lewat DANA, pulsa dan token. Layar yang belum dikenal
disimpan ke `/sdcard/WarungBot/` supaya bisa ditambahkan.

## Setelan

Paling gampang lewat panel. Untuk yang tidak ada di panel, buat `~/.warungbot/config.json` berisi yang mau diubah saja, contoh `{"jeda_ketuk": 0.2}`.

| Kunci | Arti |
|---|---|
| `jeda_ketuk` | Jeda antar ketukan (detik). Naik sendiri kalau ada ketukan hilang |
| `tahan_ms` | Lama jari menekan. Naikkan ke 120 kalau ketukan sering tidak masuk |
| `tunggu_konfirmasi` | Batas menunggu angka naik sebelum ketuk ulang (detik) |
| `restock` | `false` untuk mematikan belanja otomatis |
| `restock_batas` | Dianggap tipis kalau stok segini atau kurang (5) |
| `restock_jumlah`, `restock_diskon_kecil`, `restock_diskon_besar` | Stok yang dituju (15, promo 10%: 15, promo 15% ke atas: 20) |
| `restock_maks_persen_uang` | Batas uang sekali belanja (90) |
| `utang`, `minigame` | `false` untuk tidak menekan popup itu |
| `tagih_penuh` | `false` supaya kamu sendiri yang memilih tagih atau ikhlaskan |
| `lawan_preman` | `false` supaya bot tidak melawan preman |
| `iklan_tutup` | `false` untuk tidak menutup iklan |
| `utang_dana` | `false` supaya utang selalu dicatat di buku |
| `adu_peringkat` | `true` supaya bot juga main di mode peringkat |
| `adu_jeda` | Jeda antar ketukan di Adu Warung (0.35 detik) |
| `melayani` | `false` supaya bot tidak melayani pembeli |
| `game_mati` | Minigame yang tidak dimainkan bot, contoh `["angkut"]` |
| `sampingan` | `false` untuk mematikan kerja sampingan |
| `sampingan_kelipatan` | Berhenti di sekian kali target (2 = bonus penuh) |
| `upah_otomatis` | `true` supaya bot langsung menerima upah biasa |
| `energi_min` | Ngopi/makan di energi segini. `0` = mati |
| `jam_tutup` | Lewat jam ini tombol Buka Warung tidak ditekan (18.30) |
| `energi_min_kerja` | Tawaran kerja ditolak di bawah energi segini (20) |
| `sapa_warga` | `false` untuk tidak menyapa warga |
| `buka_warung` | `false` untuk tidak membuka warung sendiri |
| `mancing` | `false` supaya bot tidak ikut memancing |
| `mancing_energi_min` | Berhenti mancing di energi segini (20) |
| `mancing_geser_detik` | Lemparan kejauhan: isi -0.1. Kurang jauh: 0.1 |
| `mode` | `klik` atau `seret` |

## Kalau game berubah

- Tata letak bergeser: blok TATA LETAK di `baca.py`.
- Minigame pindah letak: `tampilan.py` (gambar baru dipetakan ke letak lama, ketukan dibalik), judulnya `dev/judul_baru.py`.
- Barang baru: tambah nama di `dev/buat_template.py`, jalankan ulang.
- Alur melayani: `mesin.py`. Minigame: `minigame.py`, `mancing.py`, `sampingan.py`, `angkut.py`, `lawan.py` (preman dan tebak pesanan), `laundry.py`, `padi.py`. Sapa warga: `harian.py`. Restock: `belanja.py`. Iklan: `iklan.py`. Akses HP: `hp.py`.
- Tulisan tombol dan angka: `dev/panen.py`.
- Tes: `python dev/tes.py <folder screenshot> nunito-700.ttf`
