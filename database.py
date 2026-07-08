import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'microsleep.db')


def get_connection():
    """Buat koneksi ke SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    """Inisialisasi tabel database jika belum ada."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS detection_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            duration REAL,
            avg_ear REAL,
            severity TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS emergency_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            duration REAL,
            latitude REAL,
            longitude REAL,
            city TEXT,
            region TEXT,
            status TEXT DEFAULT 'unresolved'
        )
    ''')

    conn.commit()
    conn.close()
    print("[DB] Database siap.")


def log_detection(duration, avg_ear, severity):
    """Simpan kejadian deteksi microsleep ke database."""
    conn = get_connection()
    conn.execute(
        'INSERT INTO detection_log (duration, avg_ear, severity) VALUES (?, ?, ?)',
        (round(duration, 2), round(avg_ear, 4), severity)
    )
    conn.commit()
    conn.close()


def log_emergency(duration, latitude, longitude, city, region):
    """Simpan kejadian darurat (microsleep berat + GPS) ke database."""
    conn = get_connection()
    conn.execute(
        'INSERT INTO emergency_log (duration, latitude, longitude, city, region) VALUES (?, ?, ?, ?, ?)',
        (round(duration, 2), latitude, longitude, city, region)
    )
    conn.commit()
    conn.close()


def get_detection_history(limit=100):
    """Ambil riwayat deteksi microsleep."""
    conn = get_connection()
    rows = conn.execute(
        'SELECT * FROM detection_log ORDER BY timestamp DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_emergency_history(limit=50):
    """Ambil riwayat log darurat."""
    conn = get_connection()
    rows = conn.execute(
        'SELECT * FROM emergency_log ORDER BY timestamp DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def resolve_emergency(emergency_id):
    """Tandai kejadian darurat sebagai 'resolved'."""
    conn = get_connection()
    conn.execute(
        'UPDATE emergency_log SET status = ? WHERE id = ?',
        ('resolved', emergency_id)
    )
    conn.commit()
    conn.close()


def get_today_stats():
    """Ambil statistik deteksi hari ini."""
    conn = get_connection()
    today = datetime.now().strftime('%Y-%m-%d')

    total = conn.execute(
        "SELECT COUNT(*) as count FROM detection_log WHERE date(timestamp) = ?", (today,)
    ).fetchone()['count']

    avg_ear = conn.execute(
        "SELECT AVG(avg_ear) as avg FROM detection_log WHERE date(timestamp) = ?", (today,)
    ).fetchone()['avg']

    max_dur = conn.execute(
        "SELECT MAX(duration) as max FROM detection_log WHERE date(timestamp) = ?", (today,)
    ).fetchone()['max']

    emergencies = conn.execute(
        "SELECT COUNT(*) as count FROM emergency_log WHERE date(timestamp) = ? AND status = 'unresolved'",
        (today,)
    ).fetchone()['count']

    conn.close()

    return {
        'total_detections': total or 0,
        'avg_ear': round(avg_ear, 4) if avg_ear else 0,
        'max_duration': round(max_dur, 2) if max_dur else 0,
        'active_emergencies': emergencies or 0
    }
