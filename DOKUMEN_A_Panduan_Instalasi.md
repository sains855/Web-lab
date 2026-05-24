# DOKUMEN A — Panduan Instalasi & Alur Kerja
## Aplikasi Manajemen Tugas Mahasiswa (EduTask)

---

> ⚠️ **PERINGATAN KERAS:** Aplikasi ini mengandung celah keamanan yang **disengaja** untuk tujuan edukasi penetration testing. **JANGAN** deploy di server publik atau lingkungan produksi. Gunakan **hanya** di jaringan lokal / lab yang terisolasi.

---

## 1. Struktur Proyek

```
tugas_app/
├── app.py                    ← Aplikasi Flask utama
├── requirements.txt          ← Dependensi Python
├── database.db               ← SQLite (dibuat otomatis saat run)
├── uploads/
│   └── submissions/          ← File upload mahasiswa
└── templates/
    ├── base.html             ← Template induk
    ├── login.html            ← Halaman login
    ├── dosen_dashboard.html  ← Dashboard dosen
    ├── new_assignment.html   ← Form buat tugas baru
    ├── view_submissions.html ← Daftar kiriman mahasiswa
    ├── mahasiswa_dashboard.html ← Dashboard mahasiswa
    ├── submit_assignment.html   ← Form upload jawaban
    ├── my_grades.html           ← Daftar nilai mahasiswa
    └── view_grade.html          ← Detail nilai (IDOR)
```

---

## 2. Prasyarat Sistem

| Kebutuhan | Versi Minimum |
|-----------|--------------|
| Python    | 3.8+         |
| pip       | 21+          |
| Browser   | Chrome/Firefox terbaru |
| OS        | Windows 10 / macOS 12 / Linux Ubuntu 20.04+ |

---

## 3. Instalasi

### Langkah 1 — Clone / Ekstrak Proyek

```bash
# Jika dari ZIP, ekstrak ke folder pilihan
unzip tugas_app.zip -d ~/lab/tugas_app
cd ~/lab/tugas_app
```

### Langkah 2 — Buat Virtual Environment (Direkomendasikan)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### Langkah 3 — Install Dependensi

```bash
pip install -r requirements.txt
```

Output yang diharapkan:
```
Successfully installed Flask-3.0.3 ...
```

### Langkah 4 — Jalankan Aplikasi

```bash
python app.py
```

Output yang diharapkan:
```
 * Running on http://0.0.0.0:5000
 * Debug mode: on
```

### Langkah 5 — Akses Aplikasi

Buka browser dan navigasi ke:
```
http://localhost:5000
```

Database SQLite (`database.db`) dan folder `uploads/` akan dibuat otomatis pada run pertama, beserta data seed (akun demo dan 3 tugas awal).

---

## 4. Akun Demo

### Akun Dosen

| Username | Password  | Nama Lengkap     |
|----------|-----------|-----------------|
| dosen1   | dosen123  | Dr. Budi Santoso |
| dosen2   | dosen456  | Prof. Sari Dewi  |

### Akun Mahasiswa

| Username | Password      | Nama Lengkap   |
|----------|--------------|----------------|
| mhs001   | mahasiswa123 | Andi Pratama   |
| mhs002   | mahasiswa456 | Bella Kurnia   |
| mhs003   | mahasiswa789 | Candra Wijaya  |

---

## 5. Alur Kerja (User Flow)

### 5.1 Alur Dosen

```
[Login sebagai dosen1]
       │
       ▼
[Dashboard Dosen]
  ├── Lihat statistik (jumlah tugas, kiriman, nilai)
  ├── Klik "Buat Tugas Baru"
  │     └── Isi judul, deskripsi, deadline → Simpan
  └── Klik "Lihat Kiriman" pada tugas yang ada
        └── Lihat daftar mahasiswa + file kiriman
              └── Isi kolom "Nilai" dan "Feedback" → Simpan
```

**Langkah Dosen secara Detail:**

1. Buka `http://localhost:5000` → halaman login otomatis muncul.
2. Masukkan `dosen1` / `dosen123` → klik **Masuk**.
3. Anda berada di **Dashboard Dosen** dengan ringkasan statistik.
4. Klik **+ Buat Tugas Baru** di navbar atau dashboard.
5. Isi form: judul, deskripsi instruksi, dan tanggal deadline.
6. Klik **Simpan Tugas** → tugas muncul di daftar.
7. Setelah mahasiswa mengirim, klik **Lihat Kiriman** pada baris tugas.
8. Di tabel kiriman, masukkan nilai (contoh: `A`, `85`, `B+`) dan feedback opsional.
9. Klik **Simpan** untuk masing-masing mahasiswa.

---

### 5.2 Alur Mahasiswa

```
[Login sebagai mhs001]
       │
       ▼
[Dashboard Mahasiswa]
  ├── Lihat daftar tugas yang tersedia
  ├── Klik "Upload Jawaban" pada tugas
  │     └── Pilih file → Kirim
  └── Klik "Lihat Semua Nilai Saya"
        └── Tabel submission → Klik "Lihat Detail"
              └── Halaman detail nilai & feedback
```

**Langkah Mahasiswa secara Detail:**

1. Buka `http://localhost:5000` → halaman login.
2. Masukkan `mhs001` / `mahasiswa123` → klik **Masuk**.
3. Dashboard menampilkan semua tugas yang tersedia beserta status pengiriman.
4. Klik **Upload Jawaban** pada tugas yang belum dikirim.
5. Pilih file dari komputer → klik **Kirim Jawaban**.
6. Status berubah menjadi ✓ Terkirim.
7. Klik **Lihat Semua Nilai Saya** untuk melihat riwayat dan nilai.
8. Klik **Lihat Detail** pada baris tertentu untuk melihat nilai & feedback dosen.

---

## 6. Menghapus Data & Reset

Untuk mereset aplikasi ke kondisi awal:

```bash
# Hapus database dan file upload
rm database.db
rm -rf uploads/submissions/*

# Jalankan ulang — database di-seed otomatis
python app.py
```

---

## 7. Konfigurasi Lanjutan (Opsional)

Variabel yang dapat diubah di bagian atas `app.py`:

| Variabel | Default | Deskripsi |
|----------|---------|-----------|
| `app.secret_key` | `supersecretkey123` | Kunci enkripsi sesi Flask |
| `UPLOAD_FOLDER` | `uploads/submissions/` | Direktori penyimpanan file |
| Port | `5000` | Ubah di `app.run(port=XXXX)` |

---

## 8. Teknologi yang Digunakan

- **Backend:** Python 3 + Flask 3.0
- **Database:** SQLite 3 (via modul `sqlite3` bawaan Python)
- **Frontend:** HTML5 + CSS3 (tanpa framework eksternal)
- **Font:** Sora + JetBrains Mono (Google Fonts)
- **Autentikasi:** Flask Session (cookie-based)

---

*Dokumen A — Revisi 1.0 | EduTask Lab Edition*
