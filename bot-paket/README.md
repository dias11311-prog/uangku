# Bot pengingat paket data

Bot Telegram pribadi untuk mencatat paket data dan mengingatkan H-3, H-1, dan hari H (sekitar jam 08.00-09.00 WIB). Jalan di Google Apps Script, data disimpan di Google Sheet milikmu.

Bot **tidak** membaca sisa kuota dari operator. Yang dihitung hanya masa aktif yang kamu catat.

## Pasang

1. Di Telegram, buka **@BotFather**, kirim `/newbot`, ikuti langkahnya, lalu salin token yang diberikan. Token ini setara password: jangan dibagikan atau di-commit.
2. Buat spreadsheet kosong di Google Sheets, lalu buka **Ekstensi → Apps Script**.
3. Hapus isi `Code.gs`, tempel seluruh isi file [`Code.gs`](Code.gs), lalu simpan.
4. Buka **Setelan Project** (ikon gerigi) → **Properti Skrip** → tambah properti `TOKEN` berisi token dari BotFather.
5. Kembali ke editor, pilih fungsi `setup`, klik **Jalankan**, lalu beri izin. Google biasanya memperingatkan bahwa aplikasi belum diverifikasi, karena skrip ini buatanmu sendiri. Pilih **Lanjutan** → **Buka project**.
6. Log menampilkan kode. Kirim `/start KODE` ke botmu dan tunggu sekitar 1 menit.

Setelah terhubung, bot mengabaikan pesan dari akun lain.

## Pakai

| Kirim | Hasil |
|---|---|
| `tsel 25GB 28 hari 75rb` | Catat paket, habis 28 hari dari hari ini |
| `xl modem 10GB sampai 20/1 50rb` | Catat paket dengan nama dan tanggal habis |
| `/cek` | Semua paket, yang paling cepat habis di atas |
| `/hapus 2` | Hapus paket nomor 2 |

"1 bulan" dihitung 30 hari. Cara operator menghitung hari terakhir bisa berbeda, jadi `sampai tgl/bln` lebih akurat.

## Kalau bermasalah

- **Bot diam:** buka **Eksekusi** di Apps Script dan lihat pesan errornya. Balasan memang bisa telat sekitar 1 menit.
- **Ganti akun Telegram:** hapus properti `CHAT_ID`, lalu jalankan `setup` lagi.
- **Token bocor:** kirim `/revoke` ke @BotFather, lalu ganti isi `TOKEN`.
