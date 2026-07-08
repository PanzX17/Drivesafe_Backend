import cv2
import time
import math
import winsound 
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# ==========================================
# 1. KONFIGURASI SISTEM ANTI-MICROSLEEP
# ==========================================
CAMERA_INDEX = 0  
EAR_THRESHOLD = 0.22      
MICROSLEEP_TIME = 2.0     

MATA_KANAN = [33, 160, 158, 133, 153, 144]
MATA_KIRI = [362, 385, 387, 263, 373, 380]

# ==========================================
# 2. FUNGSI MATEMATIKA EAR
# ==========================================
def hitung_jarak(p1, p2):
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])

def hitung_ear(mata_index, landmarks, w, h):
    titik = []
    for i in mata_index:
        x = int(landmarks[i].x * w)
        y = int(landmarks[i].y * h)
        titik.append((x, y))
    
    v1 = hitung_jarak(titik[1], titik[5])
    v2 = hitung_jarak(titik[2], titik[4])
    h1 = hitung_jarak(titik[0], titik[3])
    
    ear = (v1 + v2) / (2.0 * h1)
    return ear, titik

# ==========================================
# 3. INISIALISASI MODEL & KAMERA
# ==========================================
print("Memuat MediaPipe Face Landmarker...")

base_options = python.BaseOptions(model_asset_path='face_landmarker.task')
options = vision.FaceLandmarkerOptions(
    base_options=base_options,
    running_mode=vision.RunningMode.VIDEO,
    num_faces=1
)

landmarker = vision.FaceLandmarker.create_from_options(options)

cap = cv2.VideoCapture(CAMERA_INDEX)

waktu_mulai_tidur = 0
status_tidur = False
alarm_menyala = False

print("Sistem Siaga... Tekan 'q' untuk keluar.")

# ==========================================
# 4. LOOPING UTAMA (DETEKSI)
# ==========================================
frame_count = 0
while True:
    success, frame = cap.read()
    if not success:
        print("Kamera tidak terbaca!")
        break

    frame = cv2.flip(frame, 1)
    h, w, c = frame.shape
    
    imgRGB = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    # Buat MediaPipe Image dan deteksi dengan timestamp
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=imgRGB)
    frame_timestamp_ms = int(time.time() * 1000)
    results = landmarker.detect_for_video(mp_image, frame_timestamp_ms)

    status_teks = "MATA TERBUKA - AMAN"
    warna_status = (0, 255, 0) 
    
    if results.face_landmarks:
        for face_landmarks in results.face_landmarks:
            
            ear_kanan, titik_kanan = hitung_ear(MATA_KANAN, face_landmarks, w, h)
            ear_kiri, titik_kiri = hitung_ear(MATA_KIRI, face_landmarks, w, h)
            rata_ear = (ear_kanan + ear_kiri) / 2.0
            
            for titik in titik_kanan + titik_kiri:
                cv2.circle(frame, titik, 2, (0, 255, 255), -1)

            if rata_ear < EAR_THRESHOLD:
                if not status_tidur:
                    waktu_mulai_tidur = time.time() 
                    status_tidur = True
                
                durasi_tidur = time.time() - waktu_mulai_tidur
                status_teks = f"MENGANTUK! ({durasi_tidur:.1f}s)"
                warna_status = (0, 165, 255) 
                
                if durasi_tidur >= MICROSLEEP_TIME:
                    alarm_menyala = True
                    status_teks = "BAHAYA! MICROSLEEP TERDETEKSI!"
                    warna_status = (0, 0, 255) 
                    winsound.Beep(2500, 300) 
            else:
                status_tidur = False
                alarm_menyala = False
                waktu_mulai_tidur = 0
            
            cv2.putText(frame, f"EAR: {rata_ear:.2f}", (w - 150, 30), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

    if alarm_menyala:
        cv2.rectangle(frame, (0, 0), (w, h), (0, 0, 255), 10)
    
    cv2.rectangle(frame, (0, h - 50), (w, h), (0, 0, 0), -1)
    cv2.putText(frame, status_teks, (20, h - 15), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, warna_status, 3)

    cv2.imshow("Sistem Anti-Microsleep", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

landmarker.close()
cap.release()
cv2.destroyAllWindows()