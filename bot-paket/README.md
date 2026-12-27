# Bot pengingat paket data

Bot Telegram pribadi untuk mencatat paket data dan mengingatkan H-2 dan H-1 (sekitar jam 08.00-09.00 WIB). Jalan di Google Apps Script, data disimpan di Properti Skrip project itu.

**Cek Kuota** baru mendukung XL dan Axis. Datanya dari server pihak ketiga tidak resmi (`API_KUOTA` di `Code.gs`), jadi nomor yang dicek dikirim ke sana dan layanannya bisa mati kapan saja. Bot tidak pernah meminta OTP, PIN, atau password.

## Pasang

1. Di Telegram, buka **@BotFather**, kirim `/newbot`, ikuti langkahnya, lalu salin token yang diberikan. Token ini setara password: jangan dibagikan atau di-commit.
2. Buka <https://script.new>, hapus isinya, tempel seluruh isi [`Code.gs`](Code.gs), lalu simpan. Di HP, pakai Chrome dengan **Situs desktop** aktif.
3. Klik **Terapkan → Deployment baru**, pilih jenis **Aplikasi web**. Jalankan sebagai: **Saya**. Yang memiliki akses: **Siapa saja**. Klik **Terapkan**, lalu beri izin. Google biasanya memperingatkan bahwa aplikasi belum diverifikasi, karena skrip ini buatanmu sendiri. Pilih **Lanjutan** → **Buka project**.
4. Buka URL aplikasi web (berakhiran `/exec`), tempel token, pencet **Pasang bot**, lalu **Buka bot** dan **Mulai**.

Webhook dan jadwal pengingat dibuat otomatis. Jangan bagikan URL `/exec`. "Siapa saja" diperlukan supaya Telegram bisa mengirim pesan ke skrip; pesan tanpa kunci rahasia diabaikan.

Setelah terhubung, bot mengabaikan pesan dari akun lain.

## Pakai

| Tombol | Hasil |
|---|---|
| 📊 Cek Kuota | Ketik nomor XL/Axis, sisa kuotanya tampil di chat. Nomor yang berhasil dicek jadi tombol |
| 📱 Info Status | Semua paket yang dicatat dan sisa harinya, plus tombol hapus |
| ➕ Tambah Paket | Pilih operator, pilih masa aktif, langsung tersimpan |

Kalau mau lengkap dengan nama, kuota, dan harga, ketik langsung: `xl modem 10GB sampai 20/1 50rb`.

"1 bulan" dihitung 30 hari. Cara operator menghitung hari terakhir bisa berbeda, jadi `sampai tgl/bln` lebih akurat.

## Kalau bermasalah

- **Bot diam:** jalankan fungsi `periksaWebhook` dan lihat lognya, atau buka **Eksekusi** untuk pesan error.
- **Habis mengubah kode:** buka **Terapkan → Kelola deployment → Edit**, pilih **Versi baru**. Tanpa ini bot tetap memakai kode lama.
- **Pasang ulang, ganti akun, atau token bocor:** kalau bocor, kirim `/revoke` ke @BotFather dulu. Lalu di **Setelan Project → Properti Skrip**, hapus `TOKEN` (dan `CHAT_ID` kalau ganti akun), dan buka lagi URL `/exec`.
