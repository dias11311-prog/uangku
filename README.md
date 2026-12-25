# Uangku

Aplikasi pencatat keuangan pribadi (PWA). Catat pemasukan & pengeluaran dengan pilih-pilih, atur jatah dari gajian ke gajian, kelebihannya otomatis jadi tabungan.

- Data tersimpan hanya di perangkat (localStorage). Gunakan menu **Atur → Backup data** secara rutin.
- Install: buka link di Chrome (Android) → menu ⋮ → *Tambahkan ke layar utama* / *Install aplikasi*. Di iPhone: Safari → Share → *Add to Home Screen*.

## Berkas (`/berkas/`)

Aplikasi terpisah untuk kompres PDF/gambar ke ukuran tertentu, menggabungkan PDF dan foto jadi satu PDF, dan mengubah foto jadi PDF. Semua diproses di perangkat, tidak ada file yang di-upload. Library: [pdf-lib](https://github.com/Hopding/pdf-lib) (MIT) dan [libheif-js](https://github.com/catdad-experiments/libheif-js) (LGPL, hanya dimuat saat membuka HEIC).
