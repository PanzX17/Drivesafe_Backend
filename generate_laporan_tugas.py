import os
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

def create_report():
    doc = Document()

    # Set Default Font
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'
    font.size = Pt(12)
    
    # Judul
    title = doc.add_heading('Laporan Progress Proyek Akhir', level=1)
    title.style.font.name = 'Times New Roman'
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph()

    # 1. Identitas Mahasiswa
    h1 = doc.add_heading('1. Identitas Mahasiswa', level=2)
    h1.style.font.name = 'Times New Roman'
    doc.add_paragraph("Nama\t: [Nama Anda]")
    doc.add_paragraph("NIM\t: [NIM Anda]")
    doc.add_paragraph("Kelas\t: [Kelas Anda]")
    doc.add_paragraph()

    # 2. Topik dan Studi Kasus
    h2 = doc.add_heading('2. Topik dan Studi Kasus yang Dipilih', level=2)
    h2.style.font.name = 'Times New Roman'
    doc.add_paragraph("Topik: Deteksi Objek / Computer Vision", style='List Bullet')
    doc.add_paragraph("Studi Kasus: Sistem Deteksi Microsleep (DriveSafe) pada Pengemudi Menggunakan Algoritma MediaPipe Face Landmarker dan Pengukuran Eye Aspect Ratio (EAR).", style='List Bullet')
    doc.add_paragraph()

    # 3. Uraian Progress
    h3 = doc.add_heading('3. Uraian Progress yang Telah Dikerjakan', level=2)
    h3.style.font.name = 'Times New Roman'
    doc.add_paragraph("Sistem telah berhasil dibangun dalam bentuk purwarupa (prototype) berbasis Web Dashboard menggunakan Flask dan Python. Adapun progress teknis yang telah diselesaikan:")
    
    progress_items = [
        "Mengimplementasikan deteksi wajah dan mata presisi menggunakan algoritma MediaPipe Tasks API.",
        "Membangun logika kalkulasi Eye Aspect Ratio (EAR) secara real-time.",
        "Memisahkan antarmuka sistem menjadi dua peran: Pengemudi (Supir) dan Pemantau (Admin).",
        "Membuat sistem peringatan bertingkat (Aman, Mengantuk, Microsleep, dan Microsleep Berat).",
        "Mengintegrasikan Web Audio API untuk membunyikan alarm keras secara otomatis di perangkat supir saat tertidur.",
        "Mengimplementasikan sistem pengiriman koordinat GPS darurat ketika terdeteksi kondisi microsleep berat (>5 detik).",
        "Menyimpan log histori deteksi (tanggal, durasi, nilai rata-rata EAR) ke dalam database SQLite.",
        "Mengoptimalkan performa deteksi AI dengan Background Thread, sehingga FPS dan akurasi tetap tinggi tanpa dipengaruhi delay web browser."
    ]
    for item in progress_items:
        doc.add_paragraph(item, style='List Bullet')
    doc.add_paragraph()

    # 4. Bagian yang Belum dan Akan Dikerjakan
    h4 = doc.add_heading('4. Bagian yang Belum dan Akan Dikerjakan (Jika Ada)', level=2)
    h4.style.font.name = 'Times New Roman'
    doc.add_paragraph("Adapun bagian yang direncanakan untuk pengembangan atau penyempurnaan selanjutnya:")
    
    future_items = [
        "Mengonversi halaman antarmuka Pengemudi (Supir) menjadi aplikasi mobile mandiri (misalnya menggunakan Flutter) agar dapat memanfaatkan hardware smartphone secara maksimal (seperti hardware GPS yang jauh lebih akurat dibandingkan IP Geolocation).",
        "Mengkaji skenario penggantian webcam standar dengan Kamera Inframerah (IR Camera) agar deteksi MediaPipe tetap bekerja optimal pada malam hari (low-light) tanpa perlu menyalakan lampu kabin yang menyilaukan mata supir.",
        "Menyempurnakan antarmuka UI/UX untuk halaman Log dan Statistik."
    ]
    for item in future_items:
        doc.add_paragraph(item, style='List Bullet')
    doc.add_paragraph()

    # 5. Bukti Progress
    h5 = doc.add_heading('5. Bukti Progress', level=2)
    h5.style.font.name = 'Times New Roman'
    doc.add_paragraph("Berikut adalah tangkapan layar (screenshot) dari sistem web dashboard yang telah dikerjakan:")

    # Define paths
    base_dir = r"C:\Users\LENOVO-PC\.gemini\antigravity-ide\brain\52700ace-969e-4189-81ba-4718ae45189a"
    images = [
        ("Antarmuka Admin - Mode Kamera Langsung (Pemantauan)", "kamera_langsung_page_1782447034360.png"),
        ("Antarmuka Admin - Mode Statistik & Grafik Deteksi", "statistik_page_1782447044985.png"),
        ("Antarmuka Admin - Log Riwayat Kejadian Microsleep", "log_page_riwayat_deteksi_1782447053270.png"),
        ("Antarmuka Supir - Tampilan Minimalis dan Peringatan Bahaya", "media__1782450085569.png") # Supir UI screenshot from recent user chat
    ]

    for title, img_filename in images:
        img_path = os.path.join(base_dir, img_filename)
        doc.add_paragraph(title, style='List Bullet')
        if os.path.exists(img_path):
            try:
                doc.add_picture(img_path, width=Inches(6.0))
            except Exception as e:
                doc.add_paragraph(f"[Gagal menyisipkan gambar {img_filename}]")
        else:
            doc.add_paragraph(f"[Gambar tidak ditemukan: {img_path}]")
        doc.add_paragraph() # spacing

    # Simpan
    output_path = r"d:\.Kuliah\.SMT4\Kecerdasan Buatan\PROJEK_MICROSLEEP\Laporan_Progress_Terformat.docx"
    doc.save(output_path)
    print(f"Berhasil: {output_path}")

if __name__ == "__main__":
    create_report()
