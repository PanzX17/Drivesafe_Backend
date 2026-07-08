# DriveSafe: Sistem Anti-Microsleep & Pemantauan Pengemudi

DriveSafe adalah sistem purwarupa (prototype) pendeteksi microsleep berbasis web yang memanfaatkan Computer Vision (MediaPipe) dan IP Geolocation. Sistem ini dirancang untuk mencegah kecelakaan lalu lintas akibat pengemudi yang kelelahan atau tertidur.

## Konsep dan Arsitektur Aplikasi

Secara arsitektur konsep, DriveSafe dirancang dengan memisahkan peran antara **Pengemudi (Supir)** dan **Admin (Pemantau)**. 

### 1. Peran Supir (Frontend / Edge Device)
- **Kondisi Ideal**: Supir menggunakan aplikasi *mobile* khusus (seperti Flutter) yang dipasang di *dashboard* mobil.
- **Tugas**: 
  - Kamera HP akan menyorot wajah supir secara langsung.
  - Memproses *Eye Aspect Ratio (EAR)* secara real-time.
  - Jika terdeteksi *microsleep*, aplikasi HP akan membunyikan sirine sangat keras.
  - Jika kondisi darurat (microsleep berat), aplikasi akan mengirimkan lokasi GPS yang sangat presisi (menggunakan modul GPS bawaan HP) ke server Admin.
- **Simulasi di Prototype Ini**: Diimplementasikan pada rute `/supir` dengan antarmuka hitam pekat (agar tidak menyilaukan di malam hari), minimalis, tanpa tombol aneh, dan peringatan *fullscreen* agar sangat jelas.

### 2. Peran Admin (Backend / Command Center)
- **Kondisi Ideal**: Admin atau pengelola armada bus/truk berada di kantor memantau banyak supir sekaligus menggunakan Web Dashboard yang luas.
- **Tugas**:
  - Melihat *live feed* kamera dari mobil.
  - Memantau grafik statistik pengemudi secara *real-time*.
  - Melihat *Log* deteksi dan mencatat peringatan darurat.
  - (Fitur Pengembangan) Dapat menyalakan mikrofon dari kantor untuk berteriak membangunkan supir secara langsung (menggunakan WebRTC/WebSocket).
- **Simulasi di Prototype Ini**: Diimplementasikan pada Web Dashboard utama (`/kamera`, `/statistik`, `/log`) menggunakan framework Flask.

---

## Limitasi Prototipe & Rekomendasi Pengembangan

Karena ini adalah purwarupa skala tugas akhir/semester, terdapat beberapa limitasi yang patut dicatat dan direkomendasikan untuk pengembangan nyata selanjutnya:

### A. Kondisi Malam Hari (Low Light)
- **Masalah**: Kamera webcam laptop biasa sangat buruk dalam menangkap wajah di kondisi malam yang gelap. Jika menggunakan software pencerah layar (seperti Gamma correction), hasilnya sering kali *noise* dan memberatkan CPU.
- **Solusi Industri**: Kendaraan nyata menggunakan **Kamera Inframerah (IR Camera)** yang dapat melihat mata pengemudi dengan sangat jernih di dalam gelap tanpa menyilaukan mata. Algoritma MediaPipe juga dapat berjalan lancar dengan *feed* hitam-putih dari kamera IR.

### B. Akurasi Lokasi GPS
- **Masalah**: Pada prototipe Flask ini, lokasi didapatkan dari IP Geolocation (`ipinfo.io`) karena server berjalan di komputer. Akurasi lokasi ini sangat buruk (berupa lokasi penyedia layanan internet / ISP, bukan lokasi aktual laptop).
- **Solusi Industri**: Memanfaatkan **Browser Geolocation API** atau (yang paling disarankan) menggunakan **Aplikasi Mobile (Flutter)** yang memiliki akses langsung ke chip GPS fisik (*hardware*) di dalam HP pengemudi. Akurasi akan meningkat hingga hitungan meter.

### C. Kebutuhan Komputasi
- Menjalankan deteksi AI sekaligus memancarkan *video stream* (MJPEG) sangat menguras CPU jika tidak dioptimalkan. Pemindahan pemrosesan AI (MediaPipe) ke perangkat pengemudi (*edge computing* via Flutter) akan membuat server lebih ringan karena server hanya menerima log data, bukan memproses video.

---

## Cara Menjalankan Prototipe Flask

Pastikan Python sudah terinstall dan virtual environment aktif:

```bash
# Mengaktifkan virtual environment
.\.venv\Scripts\activate

# Menjalankan Server Flask
python app.py
```

- Buka **`http://localhost:5000`** untuk masuk ke antarmuka Admin (Kamera, Statistik, Log).
- Buka **`http://localhost:5000/supir`** untuk masuk ke simulasi Dashboard Supir yang dipasang di mobil.

---
*Dibangun menggunakan Python, Flask, MediaPipe Tasks API, SQLite, dan Chart.js.*
