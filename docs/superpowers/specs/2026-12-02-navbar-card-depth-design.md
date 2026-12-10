# Navbar and Card Depth Design

## Design Read

Reading this as: aplikasi klasifikasi tanaman untuk pengguna lapangan, dengan bahasa visual organik dan tenang, dial ENERGY 1 / RHYTHM 1 / MOTION 1.

## Tujuan

- Memisahkan navbar sticky dari konten dengan shadow berlapis yang lembut.
- Memberi feedback kedalaman pada panel/card saat hover tanpa membuat card statis terlihat seperti tombol.
- Menerapkan glass secara selektif hanya pada dua panel deteksi utama.
- Menjaga navbar terbaca dan tidak bertabrakan pada layar sempit.
- Memperbaiki token radius navigasi yang belum didefinisikan.

## Keputusan Visual

- **Navbar shadow:** shadow berlapis menandai navbar sebagai lapisan navigasi tetap.
- **Panel glass:** transparansi putih tinggi + blur ringan hanya pada `.panel-card`; batas dua elemen menjaga dosis glass.
- **Background wash:** satu wash hijau sangat lembut memberi konteks pada transparansi dan mengikat tampilan dengan identitas tanaman.
- **Hover:** perubahan shadow dan border saja, tanpa translate/scale, karena card bukan kontrol klik.
- **Mobile:** navbar membungkus menjadi dua baris; identitas/profil di atas dan navigasi selebar layar di bawah.
- **Motion:** transisi singkat dan dinonaktifkan saat `prefers-reduced-motion: reduce`.

## File

- `static/css/styles.css`
- `anti-slop/audit-001-2026-12-02.md` untuk laporan tindak lanjut.

## Verifikasi

- Periksa desktop dan mobile pada halaman deteksi serta riwayat.
- Pastikan tidak ada overflow horizontal.
- Pastikan navbar, link, upload, lightbox, prediksi, dan ekspor tetap berfungsi.
- Jalankan test backend, Ruff, basedpyright, dan pemeriksaan sintaks JavaScript.

