# Web Error Hardening Plan

1. Tambahkan test gagal untuk endpoint `/users`, validasi upload, ekspor CSV, constructor model, dan hashing password.
2. Ganti `controllers/user_controler.py` menjadi `controllers/user_controller.py`; perbaiki import dan validasi API pada `routes/main_routes.py`.
3. Tambahkan constructor eksplisit pada `database/table/user.py` dan `database/table/riwayat.py`; hash password di controller user.
4. Perketat anotasi dan pemeriksaan nilai pada `controllers/prediction_controller.py` dan `controllers/riwayat_controller.py`.
5. Hubungkan ekspor CSV pada route/template dan perbaiki state upload pada `static/js/script.js`.
6. Jalankan test, basedpyright, Ruff, dan smoke import Flask; perbaiki hanya temuan dalam cakupan desain.
7. Review kesesuaian desain dan kualitas kode sebelum penyerahan.

