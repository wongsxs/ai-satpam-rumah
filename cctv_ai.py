"""
CCTV AI Deteksi Maling + Alarm Sirine ESP32 + Notif Foto Telegram (Part 3)
Menggunakan model bawaan YOLOv8n (otomatis ter-download, tanpa perlu best.pt).
"""

import os
import time
from datetime import datetime
from urllib.request import urlopen

import cv2
import requests
from dotenv import load_dotenv
from ultralytics import YOLO

load_dotenv()

# ================= KONFIGURASI =================
RTSP_URL = os.getenv("RTSP_URL", "0")  # "0" untuk webcam, atau URL rtsp://...
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
ESP32_SIRINE_URL = os.getenv("ESP32_SIRINE_URL", "")  # contoh: http://192.168.1.50/alarm?on=1

CONFIDENCE_MIN = float(os.getenv("CONFIDENCE_MIN", "0.60"))
COOLDOWN_SECONDS = int(os.getenv("COOLDOWN_SECONDS", "15"))

# Jadwal jam jaga aktif (default 22:00 - 05:00). Set NIGHT_ONLY=false untuk tes 24 jam.
NIGHT_ONLY = os.getenv("NIGHT_ONLY", "false").lower() == "true"
NIGHT_START_HOUR = int(os.getenv("NIGHT_START_HOUR", "22"))
NIGHT_END_HOUR = int(os.getenv("NIGHT_END_HOUR", "5"))

# Zona terlarang dalam rasio layar (x1, y1, x2, y2) -> 0.0 s/d 1.0
# Default: area tengah-bawah (misal pagar / pintu depan)
ROI_BOX = (0.15, 0.25, 0.85, 0.95)
# ===============================================


def is_guard_time() -> bool:
    """Cek apakah sekarang masuk jam jaga malam."""
    if not NIGHT_ONLY:
        return True
    hour = datetime.now().hour
    if NIGHT_START_HOUR > NIGHT_END_HOUR:
        return hour >= NIGHT_START_HOUR or hour < NIGHT_END_HOUR
    return NIGHT_START_HOUR <= hour < NIGHT_END_HOUR


def inside_roi(box_xyxy, frame_w: int, frame_h: int) -> bool:
    """Cek apakah titik tengah kaki/badan orang masuk zona terlarang."""
    x1, y1, x2, y2 = box_xyxy
    cx = (x1 + x2) / 2
    cy = y2 * 0.85 + y1 * 0.15  # fokus area kaki/bawah agar akurat di pagar/pintu
    rx1, ry1, rx2, ry2 = (
        ROI_BOX[0] * frame_w,
        ROI_BOX[1] * frame_h,
        ROI_BOX[2] * frame_w,
        ROI_BOX[3] * frame_h,
    )
    return rx1 <= cx <= rx2 and ry1 <= cy <= ry2


def send_telegram_photo(frame, caption: str) -> None:
    """Kirim tangkapan layar ke Telegram tanpa menyimpan file sampah permanen."""
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("[SKIP] TELEGRAM_TOKEN / TELEGRAM_CHAT_ID belum diisi di .env")
        return
    ok, encoded = cv2.imencode(".jpg", frame)
    if not ok:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
    try:
        resp = requests.post(
            url,
            data={"chat_id": TELEGRAM_CHAT_ID, "caption": caption},
            files={"photo": ("alert.jpg", encoded.tobytes(), "image/jpeg")},
            timeout=8,
        )
        print(f"[TELEGRAM] status={resp.status_code}")
    except requests.RequestException as err:
        print(f"[TELEGRAM ERROR] {err}")


def trigger_esp32_sirine() -> None:
    """Tembak endpoint HTTP ESP32 agar sirine bunyi."""
    if not ESP32_SIRINE_URL:
        return
    try:
        with urlopen(ESP32_SIRINE_URL, timeout=3) as resp:
            print(f"[ESP32] Sirine aktif! status={resp.status}")
    except Exception as err:
        print(f"[ESP32 ERROR] {err}")


def main() -> None:
    source = int(RTSP_URL) if RTSP_URL.isdigit() else RTSP_URL
    print(f"[INIT] Memuat YOLOv8n (otomatis download jika belum ada)...")
    model = YOLO("yolov8n.pt")  # Class 0 = 'person' (kucing=15 otomatis terabaikan)

    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise RuntimeError(f"Gagal membuka kamera / RTSP: {RTSP_URL}")

    last_alert_ts = 0.0
    print("[READY] CCTV AI aktif! Tekan 'q' untuk keluar.")

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("[WARN] Stream terputus, mencoba ulang dalam 2 detik...")
                time.sleep(2)
                cap.release()
                cap = cv2.VideoCapture(source)
                continue

            h, w = frame.shape[:2]
            rx1, ry1, rx2, ry2 = (
                int(ROI_BOX[0] * w),
                int(ROI_BOX[1] * h),
                int(ROI_BOX[2] * w),
                int(ROI_BOX[3] * h),
            )
            cv2.rectangle(frame, (rx1, ry1), (rx2, ry2), (0, 200, 255), 2)
            cv2.putText(
                frame,
                "ZONA TERLARANG",
                (rx1 + 8, ry1 + 26),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 200, 255),
                2,
            )

            # Filter classes=[0] -> HANYA deteksi manusia ('person'), kucing/anjing diabaikan!
            results = model.predict(
                frame, classes=[0], conf=CONFIDENCE_MIN, verbose=False
            )

            intruder_detected = False
            for r in results:
                for box in r.boxes:
                    x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                    conf = float(box.conf[0])
                    in_zone = inside_roi((x1, y1, x2, y2), w, h)

                    color = (0, 0, 255) if in_zone else (0, 220, 120)
                    label = f"ORANG {conf:.0%}" + (" [BAHAYA]" if in_zone else "")
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(
                        frame, label, (x1, max(20, y1 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2,
                    )

                    if in_zone:
                        intruder_detected = True

            now = time.time()
            if intruder_detected and is_guard_time() and (now - last_alert_ts >= COOLDOWN_SECONDS):
                last_alert_ts = now
                waktu = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                pesan = f"🚨 ALERT MALING!\nOrang masuk zona terlarang.\nWaktu: {waktu}"
                print(f"[ALERT] {waktu} -> Kirim Telegram & bunyikan sirine!")
                trigger_esp32_sirine()
                send_telegram_photo(frame, pesan)

            cv2.imshow("CCTV AI Anti-Maling (YOLOv8)", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
