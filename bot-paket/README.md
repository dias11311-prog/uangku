# Bot pengingat paket data

Bot Telegram pribadi untuk mencatat paket data dan mengingatkan H-2 dan H-1 (sekitar jam 08.00-09.00 WIB). Jalan di Google Apps Script, data disimpan di Google Sheet milikmu.

Bot **tidak** membaca sisa kuota sendiri. Tombol **Cek Kuota** membuka bot pihak ketiga (daftarnya di `BOT_KUOTA` dalam `Code.gs`). Jangan pernah memberi OTP, PIN, atau password ke bot itu.

## Pasang

1. Di Telegram, buka **@BotFather**, kirim `/newbot`, ikuti langkahnya, lalu salin token yang diberikan. Token ini setara password: jangan dibagikan atau di-commit.
2. Buat spreadsheet kosong di Google Sheets, lalu buka **Ekstensi → Apps Script**.
3. Hapus isi `Code.gs`, tempel seluruh isi file [`Code.gs`](Code.gs), lalu simpan.
4. Buka **Setelan Project** (ikon gerigi) → **Properti Skrip** → tambah properti `TOKEN` berisi token dari BotFather.
5. Klik **Terapkan → Deployment baru**, pilih jenis **Aplikasi web**. Jalankan sebagai: **Saya**. Yang memiliki akses: **Siapa saja**. Klik **Terapkan**, lalu beri izin. Google biasanya memperingatkan bahwa aplikasi belum diverifikasi, karena skrip ini buatanmu sendiri. Pilih **Lanjutan** → **Buka project**.
6. Salin URL aplikasi web (berakhiran `/exec`), lalu simpan di Properti Skrip dengan nama `WEB_URL`.
7. Di editor, pilih fungsi `setup`, lalu klik **Jalankan**.
8. Log menampilkan kode. Kirim `/start KODE` ke botmu.

"Siapa saja" diperlukan supaya Telegram bisa mengirim pesan ke skrip. Permintaan tanpa kunci rahasia yang dibuat `setup` diabaikan.

Setelah terhubung, bot mengabaikan pesan dari akun lain.

## Pakai

| Tombol | Hasil |
|---|---|
| 📊 Cek Kuota | Pilih operator, lalu bot pengecek kuotanya terbuka |
| 📱 Info Status | Semua paket yang dicatat dan sisa harinya, plus tombol hapus |
| ➕ Tambah Paket | Pilih operator, pilih masa aktif, langsung tersimpan |

Kalau mau lengkap dengan nama, kuota, dan harga, ketik langsung: `xl modem 10GB sampai 20/1 50rb`.

"1 bulan" dihitung 30 hari. Cara operator menghitung hari terakhir bisa berbeda, jadi `sampai tgl/bln` lebih akurat.

## Kalau bermasalah

- **Bot diam:** jalankan fungsi `periksaWebhook` dan lihat lognya, atau buka **Eksekusi** untuk pesan error.
- **Habis mengubah kode:** buka **Terapkan → Kelola deployment → Edit**, pilih **Versi baru**. Tanpa ini bot tetap memakai kode lama.
- **Ganti akun Telegram:** hapus properti `CHAT_ID`, lalu jalankan `setup` lagi.
- **Token bocor:** kirim `/revoke` ke @BotFather, lalu ganti isi `TOKEN`.
