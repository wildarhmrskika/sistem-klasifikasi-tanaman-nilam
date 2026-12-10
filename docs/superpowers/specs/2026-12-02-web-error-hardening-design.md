# Web Error Hardening Design

## Tujuan

Menghilangkan error runtime, error basedpyright, dan lint yang relevan; memperketat validasi upload/user; serta memastikan kontrol UI yang terlihat memiliki fungsi nyata.

## Cakupan

- Konsistenkan nama `user_controller` dan pulihkan endpoint `/users`.
- Tambahkan constructor/model typing yang eksplisit tanpa migrasi skema database.
- Simpan password baru sebagai hash Werkzeug dan sediakan verifikasi password.
- Validasi JSON endpoint user dan filename upload sebelum diteruskan ke controller.
- Bedakan gambar tidak valid (400) dari kegagalan server/model (500), dengan logging untuk kegagalan internal.
- Rapikan tipe controller prediksi agar cocok dengan Keras 3 dan NumPy.
- Perbaiki state upload JavaScript untuk file tidak valid dan respons label yang tidak dikenal.
- Jadikan tombol ekspor riwayat sebagai unduhan CSV nyata.
- Rapikan import/lint yang terkait dengan perubahan.

## Batasan

- Tidak mengubah arsitektur ke app factory atau SQLAlchemy typed mapping penuh.
- Tidak mengubah urutan kelas model, preprocessing, atau isi model `.h5`.
- Tidak menambahkan sistem login; hashing hanya mengamankan password yang disimpan endpoint user saat ini.
- Tidak mengubah desain visual di luar elemen yang perlu dibuat fungsional.

## Verifikasi

- Test route mereproduksi endpoint user, upload, dan ekspor.
- Test model memverifikasi constructor dan hash password.
- Basedpyright dijalankan pada seluruh kode Python dengan interpreter `venv`.
- Ruff dijalankan pada proyek, tanpa memindai `venv`.
- Aplikasi diimpor dan route map diperiksa tanpa menjalankan server permanen.

