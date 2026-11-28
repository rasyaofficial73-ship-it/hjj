# LaporWarga — Ultimate Edition

Aplikasi web pengaduan masyarakat berbasis Flask, SQLite, HTML, CSS, dan JavaScript.

## Fitur
- Registrasi dan login warga
- Role warga dan administrator
- Pengiriman laporan dengan kategori, lokasi, deskripsi, dan foto
- Dashboard warga untuk memantau laporan sendiri
- Panel admin untuk mengelola status dan penilaian dampak
- Statistik laporan dan persentase dampak positif/negatif
- Pencarian laporan pada panel admin
- Detail laporan dan catatan tindak lanjut
- Tampilan responsif untuk desktop dan ponsel

## Menjalankan di VS Code
1. Ekstrak ZIP, lalu buka folder `LaporWarga_Ultimate` di VS Code.
2. Buka Terminal.
3. Buat virtual environment:
   `python -m venv .venv`
4. Aktifkan:
   PowerShell: `.\.venv\Scripts\Activate.ps1`
   CMD: `.venv\Scripts\activate.bat`
5. Install:
   `python -m pip install -r requirements.txt`
6. Jalankan:
   `python app.py`
7. Buka `http://127.0.0.1:5000`

## Akun admin demo
Email: `admin@laporwarga.local`
Password: `Admin123!`

Segera ubah kredensial demo dan SECRET_KEY sebelum aplikasi dipublikasikan ke internet.
Foto diunggah ke `static/uploads`. Database dibuat otomatis sebagai `laporwarga.db`.
Persentase dampak dihitung hanya dari laporan yang telah dinilai (Positif atau Negatif).
