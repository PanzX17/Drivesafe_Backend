import json
import time
from flask import Flask, render_template, Response, jsonify, request
import database
from detector import MicrosleepDetector

import os
import shutil

# ==========================================
# FLASK APP CONFIGURATION
# ==========================================
app = Flask(__name__)

# Pindahkan file audio ke folder static/audio jika masih di luar
audio_dir = os.path.join(app.root_path, 'static', 'audio')
os.makedirs(audio_dir, exist_ok=True)
if os.path.exists(os.path.join(app.root_path, 'NOTIF_MENGANTUK.mp3')):
    shutil.move(os.path.join(app.root_path, 'NOTIF_MENGANTUK.mp3'), os.path.join(audio_dir, 'NOTIF_MENGANTUK.mp3'))
if os.path.exists(os.path.join(app.root_path, 'sirine.m4a')):
    shutil.move(os.path.join(app.root_path, 'sirine.m4a'), os.path.join(audio_dir, 'sirine.m4a'))

# Inisialisasi database
database.init_db()

# Inisialisasi detector (global singleton)
detector = None


def get_detector():
    """Lazy initialization untuk detector."""
    global detector
    if detector is None:
        detector = MicrosleepDetector(
            camera_index=0,
            ear_threshold=0.22,
            microsleep_time=2.0,
            severe_time=5.0
        )
    return detector


# ==========================================
# PAGE ROUTES
# ==========================================
@app.route('/')
def index():
    return render_template('kamera.html', active='kamera')


@app.route('/kamera')
def kamera():
    return render_template('kamera.html', active='kamera')


@app.route('/statistik')
def statistik():
    return render_template('statistik.html', active='statistik')


@app.route('/log')
def log_page():
    return render_template('log.html', active='log')


@app.route('/supir')
def supir_page():
    return render_template('supir.html', active='supir')


# ==========================================
# VIDEO STREAMING (MJPEG)
# ==========================================
def generate_frames():
    """Generator yang menghasilkan frame MJPEG untuk streaming."""
    det = get_detector()
    while True:
        jpeg_bytes, ear, status = det.process_frame()
        if jpeg_bytes is None:
            continue
        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' + jpeg_bytes + b'\r\n'
        )


@app.route('/video_feed')
def video_feed():
    """Route untuk MJPEG video stream."""
    return Response(
        generate_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


# ==========================================
# SERVER-SENT EVENTS (EAR DATA REAL-TIME)
# ==========================================
def generate_ear_events():
    """Generator SSE untuk data EAR real-time."""
    det = get_detector()
    while True:
        with det.lock:
            data = {
                'ear': round(det.current_ear, 4),
                'status': det.current_status,
                'severity': det.current_severity,
                'duration': round(det.current_duration, 1),
                'alarm': det.alarm_menyala,
                'threshold': det.ear_threshold,
                'timestamp': time.time()
            }
        yield f"data: {json.dumps(data)}\n\n"
        time.sleep(0.1)  # 10 updates per second


@app.route('/api/ear_data')
def ear_data():
    """SSE endpoint untuk data EAR real-time."""
    return Response(
        generate_ear_events(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no'
        }
    )


# ==========================================
# API ROUTES
# ==========================================
@app.route('/api/history')
def api_history():
    """Ambil riwayat deteksi microsleep."""
    limit = request.args.get('limit', 100, type=int)
    data = database.get_detection_history(limit)
    return jsonify(data)


@app.route('/api/emergency')
def api_emergency():
    """Ambil riwayat log darurat."""
    limit = request.args.get('limit', 50, type=int)
    data = database.get_emergency_history(limit)
    return jsonify(data)


@app.route('/api/emergency/resolve/<int:emergency_id>', methods=['POST'])
def api_resolve_emergency(emergency_id):
    """Tandai kejadian darurat sebagai resolved."""
    database.resolve_emergency(emergency_id)
    return jsonify({'success': True, 'message': f'Emergency #{emergency_id} resolved'})


@app.route('/api/flutter_frame', methods=['POST'])
def api_flutter_frame():
    """Endpoint untuk menerima gambar base64 dari HP Flutter."""
    try:
        data = request.json
        if not data or 'image' not in data:
            return jsonify({'error': 'No image provided'}), 400
            
        import base64
        image_bytes = base64.b64decode(data['image'])
        
        lat = data.get('latitude')
        lng = data.get('longitude')
        
        det = get_detector()
        status = det.process_external_frame(image_bytes, lat, lng)
        
        return jsonify(status)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats')
def api_stats():
    """Ambil statistik hari ini."""
    stats = database.get_today_stats()
    return jsonify(stats)


@app.route('/api/settings', methods=['POST'])
def api_settings():
    """Update threshold settings."""
    data = request.get_json()
    det = get_detector()
    det.update_settings(
        ear_threshold=data.get('ear_threshold'),
        microsleep_time=data.get('microsleep_time'),
        severe_time=data.get('severe_time')
    )
    return jsonify({
        'success': True,
        'ear_threshold': det.ear_threshold,
        'microsleep_time': det.microsleep_time,
        'severe_time': det.severe_time
    })


# ==========================================
# MAIN
# ==========================================
if __name__ == '__main__':
    print("=" * 50)
    print("  DRIVESAFE - MONITOR PENGEMUDI")
    print("  Buka browser: http://localhost:5000")
    print("=" * 50)
    try:
        app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
    finally:
        if detector:
            detector.cleanup()
