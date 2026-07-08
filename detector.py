import cv2
import math
import time
import os
import threading
import requests
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import database

# ==========================================
# INDEX LANDMARK MATA (MediaPipe Face Mesh)
# ==========================================
MATA_KANAN = [33, 160, 158, 133, 153, 144]
MATA_KIRI = [362, 385, 387, 263, 373, 380]

# Path ke model
MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'face_landmarker.task')


def hitung_jarak(p1, p2):
    """Hitung jarak Euclidean antara dua titik."""
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])


def hitung_ear(mata_index, landmarks, w, h):
    """Hitung Eye Aspect Ratio (EAR) untuk satu mata."""
    titik = []
    for i in mata_index:
        x = int(landmarks[i].x * w)
        y = int(landmarks[i].y * h)
        titik.append((x, y))

    v1 = hitung_jarak(titik[1], titik[5])
    v2 = hitung_jarak(titik[2], titik[4])
    h1 = hitung_jarak(titik[0], titik[3])

    if h1 == 0:
        return 0.0, titik

    ear = (v1 + v2) / (2.0 * h1)
    return ear, titik


class MicrosleepDetector:
    """Kelas utama untuk deteksi microsleep menggunakan MediaPipe FaceLandmarker."""

    def __init__(self, camera_index=0, ear_threshold=0.22, microsleep_time=2.0, severe_time=5.0):
        self.camera_index = camera_index
        self.ear_threshold = ear_threshold
        self.microsleep_time = microsleep_time
        self.severe_time = severe_time

        # State tracking
        self.waktu_mulai_tidur = 0
        self.status_tidur = False
        self.alarm_menyala = False
        self.current_ear = 0.0
        self.current_status = "AMAN"
        self.current_severity = "safe"
        self.current_duration = 0.0
        
        # Waktu terakhir Flutter mengirim data
        self.external_active_until = 0

        # Untuk mencegah log duplikat
        self._logged_microsleep = False
        self._logged_severe = False
        self._last_ear_values = []

        # GPS cache
        self._gps_cache = None
        self._gps_cache_time = 0

        # Lock untuk thread safety
        self.lock = threading.Lock()

        # Inisialisasi MediaPipe FaceLandmarker
        print("[DETECTOR] Memuat MediaPipe Face Landmarker...")
        base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
        options = vision.FaceLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,
            num_faces=1
        )
        self.landmarker = vision.FaceLandmarker.create_from_options(options)

        # Inisialisasi kamera
        self.cap = cv2.VideoCapture(self.camera_index)
            
        if not self.cap.isOpened():
            raise RuntimeError(f"Tidak bisa membuka kamera index {self.camera_index}")

        print("[DETECTOR] Sistem siap.")

    def get_gps_location(self):
        """Dapatkan lokasi GPS. Jika HP aktif, pakai GPS HP. Jika tidak, pakai IP."""
        # Gunakan GPS HP jika aktif
        if time.time() < getattr(self, 'external_active_until', 0) and hasattr(self, 'external_gps'):
            if self.external_gps['latitude'] != 0.0 and self.external_gps['longitude'] != 0.0:
                return self.external_gps

        # Fallback ke IP Geolocation jika HP tidak aktif atau GPS belum dapat
        now = time.time()
        # Pakai cache kalau masih fresh (5 menit)
        if self._gps_cache and (now - self._gps_cache_time) < 300:
            return self._gps_cache

        try:
            resp = requests.get('https://ipinfo.io/json', timeout=5)
            data = resp.json()
            loc = data.get('loc', '0,0').split(',')
            result = {
                'latitude': float(loc[0]),
                'longitude': float(loc[1]),
                'city': data.get('city', 'Unknown'),
                'region': data.get('region', 'Unknown')
            }
            self._gps_cache = result
            self._gps_cache_time = now
            return result
        except Exception as e:
            print(f"[GPS] Gagal mendapatkan lokasi: {e}")
            return {
                'latitude': 0.0,
                'longitude': 0.0,
                'city': 'Tidak tersedia',
                'region': 'Tidak tersedia'
            }

    def process_frame(self):
        """Baca dan proses satu frame dari kamera laptop (jika HP tidak aktif)."""
        # Jika Flutter (HP) sedang aktif mengirim data (dalam 5 detik terakhir), 
        # kita hentikan pembacaan kamera laptop agar PC tidak ngelag.
        if time.time() < self.external_active_until:
            time.sleep(0.1) # Kurangi beban CPU
            if hasattr(self, 'current_jpeg_external') and self.current_jpeg_external:
                return self.current_jpeg_external, self.current_ear, self._get_status_dict()
            else:
                return None, None, None

        success, frame = self.cap.read()
        if not success:
            return None, None, None

        frame = cv2.flip(frame, 1)
        return self._analyze_frame(frame)

    def process_external_frame(self, image_bytes, lat=None, lng=None):
        """Menerima gambar dan GPS dari Flutter, memprosesnya, dan mengembalikan status."""
        import numpy as np
        nparr = np.frombuffer(image_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if frame is None:
            return self._get_status_dict()

        # Tandai bahwa Flutter sedang aktif (PC akan istirahat 5 detik)
        self.external_active_until = time.time() + 5.0
        
        # Simpan GPS dari HP
        if lat is not None and lng is not None:
            self.external_gps = {
                'latitude': lat,
                'longitude': lng,
                'city': 'Mobile GPS',
                'region': 'Live'
            }
        
        # Analisis frame dari HP
        jpeg_bytes, ear, status = self._analyze_frame(frame)
        
        # Simpan untuk ditampilkan di dashboard admin
        self.current_jpeg_external = jpeg_bytes
        
        return status

    def _get_status_dict(self):
        return {
            'status': self.current_status,
            'severity': self.current_severity,
            'ear': round(self.current_ear, 4),
            'duration': round(self.current_duration, 1),
            'alarm': self.alarm_menyala,
            'timestamp': time.time()
        }

    def _analyze_frame(self, frame):
        """Logika inti deteksi wajah dan EAR (bisa dipakai laptop maupun HP)."""
        h, w, c = frame.shape

        imgRGB = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=imgRGB)
        frame_timestamp_ms = int(time.time() * 1000)

        try:
            results = self.landmarker.detect_for_video(mp_image, frame_timestamp_ms)
        except Exception:
            results = None

        status_teks = "MATA TERBUKA - AMAN"
        warna_status = (0, 255, 0)
        ear_value = 0.0

        with self.lock:
            if results and results.face_landmarks:
                for face_landmarks in results.face_landmarks:
                    ear_kanan, titik_kanan = hitung_ear(MATA_KANAN, face_landmarks, w, h)
                    ear_kiri, titik_kiri = hitung_ear(MATA_KIRI, face_landmarks, w, h)
                    rata_ear = (ear_kanan + ear_kiri) / 2.0
                    ear_value = rata_ear

                    # Gambar titik mata
                    for titik in titik_kanan + titik_kiri:
                        cv2.circle(frame, titik, 2, (0, 255, 255), -1)

                    # Track EAR untuk rata-rata
                    self._last_ear_values.append(rata_ear)
                    if len(self._last_ear_values) > 30:
                        self._last_ear_values.pop(0)

                    if rata_ear < self.ear_threshold:
                        if not self.status_tidur:
                            self.waktu_mulai_tidur = time.time()
                            self.status_tidur = True
                            self._logged_microsleep = False
                            self._logged_severe = False

                        durasi_tidur = time.time() - self.waktu_mulai_tidur
                        self.current_duration = durasi_tidur

                        if durasi_tidur >= self.severe_time:
                            # === MICROSLEEP BERAT ===
                            self.alarm_menyala = True
                            self.current_status = "MICROSLEEP BERAT"
                            self.current_severity = "critical"
                            status_teks = f"BAHAYA BERAT! ({durasi_tidur:.1f}s)"
                            warna_status = (0, 0, 255)

                            # Log ke database (sekali saja)
                            if not self._logged_severe:
                                avg = sum(self._last_ear_values) / len(self._last_ear_values)
                                database.log_detection(durasi_tidur, avg, 'critical')

                                # Auto-kirim GPS!
                                gps = self.get_gps_location()
                                database.log_emergency(
                                    durasi_tidur,
                                    gps['latitude'], gps['longitude'],
                                    gps['city'], gps['region']
                                )
                                print(f"[EMERGENCY] GPS dikirim: {gps['city']}, {gps['region']}")
                                self._logged_severe = True

                        elif durasi_tidur >= self.microsleep_time:
                            # === MICROSLEEP ===
                            self.alarm_menyala = True
                            self.current_status = "MICROSLEEP"
                            self.current_severity = "danger"
                            status_teks = f"BAHAYA! MICROSLEEP ({durasi_tidur:.1f}s)"
                            warna_status = (0, 0, 255)

                            if not self._logged_microsleep:
                                avg = sum(self._last_ear_values) / len(self._last_ear_values)
                                database.log_detection(durasi_tidur, avg, 'danger')
                                self._logged_microsleep = True

                        elif durasi_tidur >= 0.8:
                            # === MENGANTUK ===
                            self.current_status = "MENGANTUK"
                            self.current_severity = "warning"
                            status_teks = f"MENGANTUK! ({durasi_tidur:.1f}s)"
                            warna_status = (0, 165, 255)
                            
                        else:
                            # === BERKEDIP NORMAL ===
                            self.current_status = "BERKEDIP"
                            self.current_severity = "safe"
                            status_teks = "BERKEDIP NORMAL"
                            warna_status = (0, 255, 0)

                    else:
                        # === MATA TERBUKA ===
                        if self.status_tidur and self.current_duration >= self.microsleep_time:
                            # Log durasi akhir kalau belum
                            if not self._logged_microsleep:
                                avg = sum(self._last_ear_values) / len(self._last_ear_values)
                                severity = 'critical' if self.current_duration >= self.severe_time else 'danger'
                                database.log_detection(self.current_duration, avg, severity)

                        self.status_tidur = False
                        self.alarm_menyala = False
                        self.waktu_mulai_tidur = 0
                        self.current_duration = 0.0
                        self.current_status = "AMAN"
                        self.current_severity = "safe"

                    cv2.putText(frame, f"EAR: {rata_ear:.2f}", (w - 150, 30),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            else:
                # Tidak ada wajah terdeteksi
                self.current_status = "TIDAK ADA WAJAH"
                self.current_severity = "noface"
                status_teks = "TIDAK ADA WAJAH TERDETEKSI"
                warna_status = (128, 128, 128)

            self.current_ear = ear_value

        # Overlay alarm border
        if self.alarm_menyala:
            cv2.rectangle(frame, (0, 0), (w, h), (0, 0, 255), 10)

        # Status bar bawah
        cv2.rectangle(frame, (0, h - 50), (w, h), (0, 0, 0), -1)
        cv2.putText(frame, status_teks, (20, h - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, warna_status, 3)

        # Encode ke JPEG
        ret, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if not ret:
            return None, None, None

        return jpeg.tobytes(), ear_value, self._get_status_dict()

    def update_settings(self, ear_threshold=None, microsleep_time=None, severe_time=None):
        """Update konfigurasi threshold."""
        with self.lock:
            if ear_threshold is not None:
                self.ear_threshold = ear_threshold
            if microsleep_time is not None:
                self.microsleep_time = microsleep_time
            if severe_time is not None:
                self.severe_time = severe_time
        print(f"[SETTINGS] EAR={self.ear_threshold}, Microsleep={self.microsleep_time}s, Severe={self.severe_time}s")

    def cleanup(self):
        """Release semua resource."""
        if hasattr(self, 'cap') and self.cap:
            self.cap.release()
        if hasattr(self, 'landmarker') and self.landmarker:
            self.landmarker.close()
        print("[DETECTOR] Resource di-release.")
