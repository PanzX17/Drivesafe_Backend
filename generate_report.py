import os
import re
from docx import Document
from docx.shared import Pt, Inches

def create_report():
    doc = Document()

    # Ubah font default menjadi Times New Roman
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'
    font.size = Pt(12)

    # Path ke file markdown walkthrough
    md_path = r"C:\Users\LENOVO-PC\.gemini\antigravity-ide\brain\52700ace-969e-4189-81ba-4718ae45189a\walkthrough.md"
    
    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Heading 1
        if line.startswith('# '):
            heading = doc.add_heading(line[2:], level=1)
            heading.style.font.name = 'Times New Roman'
        # Heading 2
        elif line.startswith('## '):
            heading = doc.add_heading(line[3:], level=2)
            heading.style.font.name = 'Times New Roman'
        # Heading 3
        elif line.startswith('### '):
            heading = doc.add_heading(line[4:], level=3)
            heading.style.font.name = 'Times New Roman'
        # Gambar
        elif line.startswith('![') and '](' in line:
            match = re.search(r'\!\[.*?\]\((.*?)\)', line)
            if match:
                img_path = match.group(1)
                try:
                    doc.add_picture(img_path, width=Inches(6.0))
                except Exception as e:
                    doc.add_paragraph(f"[Gambar tidak dapat dimuat: {img_path}]")
        # List Bullet
        elif line.startswith('- ') or line.startswith('* '):
            text = line[2:].replace('**', '').replace('`', '')
            doc.add_paragraph(text, style='List Bullet')
        # List Number
        elif re.match(r'^\d+\.\s', line):
            text = line.split('.', 1)[1].strip().replace('**', '').replace('`', '')
            doc.add_paragraph(text, style='List Number')
        # Skip Code blocks marker
        elif line.startswith('```'):
            continue
        # Paragraf biasa
        else:
            text = line.replace('**', '').replace('`', '')
            doc.add_paragraph(text)

    # Simpan di folder proyek
    output_path = r"d:\.Kuliah\.SMT4\Kecerdasan Buatan\PROJEK_MICROSLEEP\Laporan_Progres_Mingguan.docx"
    doc.save(output_path)
    print(f"Berhasil membuat dokumen: {output_path}")

if __name__ == "__main__":
    create_report()
