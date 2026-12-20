# 🚨 CCTV AI Anti-Maling + Sirine ESP32 + Telegram (Part 3)

Script Python lengkap untuk mengubah CCTV biasa (RTSP) atau webcam laptop bekas menjadi sistem deteksi maling real-time pakai **YOLOv8**, lengkap dengan pemicu **sirine ESP32** dan notifikasi foto otomatis ke **Telegram**.

> **Catatan Model:** Tidak perlu file `best.pt` custom! Script otomatis memakai **`yolov8n.pt`** bawaan resmi Ultralytics yang langsung mengenal manusia (`person` = class `0`), jadi kucing/anjing lewat (`cat`/`dog`) otomatis diabaikan.

---

## ⚡ Cara Menjalankan (3 Langkah)

### 1. Clone & Install Library
```bash
git clone https://github.com/wongsxs/ai-satpam-rumah.git
cd ai-satpam-rumah
pip install -r requirements.txt
```

### 2. Isi Pengaturan `.env`
Copy `.env.example` menjadi `.env`:
```bash
cp .env.example .env
```
Lalu isi:
- `RTSP_URL` → pakai `"0"` untuk tes cepat lewat webcam laptop, atau isi URL RTSP CCTV kamu (`rtsp://user:pass@ip:554/stream1`).
- `TELEGRAM_TOKEN` → buat bot gratis di Telegram lewat `@BotFather`.
- `TELEGRAM_CHAT_ID` → cek ID akun kamu lewat `@userinfobot`.
- `ESP32_SIRINE_URL` *(opsional)* → isi alamat IP ESP32 yang menjalankan `esp32_sirine.ino`.

### 3. Jalankan CCTV AI
```bash
python cctv_ai.py
```
Tekan **`q`** pada jendela kamera untuk berhenti.

---

## 🛡️ Fitur Utama
- **Filter Manusia (`classes=[0]`):** Kucing, anjing, atau bayangan tidak akan memicu alarm palsu.
- **Zona Terlarang (ROI):** Hanya bereaksi kalau ada orang masuk area pagar/pintu yang ditentukan.
- **Jadwal Malam (`NIGHT_ONLY`):** Bisa disetel aktif otomatis di jam rawan saja (mis. `22:00 – 05:00`).
- **Anti-Spam (`COOLDOWN_SECONDS`):** Tidak membanjiri Telegram berturut-turut.

---

Dibuat untuk konten edukasi **`@wahyuditri_`** — **Jangan lupa Save & Follow!** 🚀
