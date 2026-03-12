# 🎯 LokerMatch

AI-powered job finder dengan notifikasi Telegram harian.

## 📁 Struktur File

```
lokermatch/
├── main.py           ← Jalankan ini
├── scraper.py        ← Scrape loker dari semua platform
├── matcher.py        ← AI matching pakai Gemini
├── notifier.py       ← Kirim notifikasi ke Telegram
├── config.py         ← ⚠️ ISI API KEY DI SINI
├── requirements.txt  ← Dependencies
└── frontend/
    └── index.html    ← Web app
```

## ⚙️ Setup (Pertama Kali)

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Isi config.py
Buka `config.py` dan isi:
```python
GEMINI_API_KEY     = "api-key-gemini-kamu"
TELEGRAM_BOT_TOKEN = "token-bot-telegram-kamu"
```
> ⚠️ JANGAN share file config.py ke siapapun!

### 3. Jalankan
```bash
python main.py
```

## 🚀 Cara Pakai

Saat `main.py` dijalankan, kamu akan diminta pilih mode:

- **Mode 1** — Jalankan langsung sekarang (scrape + matching + kirim Telegram)
- **Mode 2** — Scheduler otomatis (kirim setiap hari jam 08.00)
- **Mode 3** — Keduanya (langsung sekarang + jadwalkan harian)

## 📱 Fitur Notifikasi Telegram

- **Digest Harian** — Top 5 loker terbaik dikirim setiap jam 08.00
- **Alert Loker Cocok** — Notifikasi langsung untuk loker dengan kecocokan >85%
- **Surat Lamaran** — Generate otomatis via web app

## 🌐 Platform Scraping

- Indeed Indonesia
- Jobstreet Indonesia
- KitaLulus
- Glints (lokal + remote)

## 📍 Lokasi Pencarian

- Nganjuk (utama)
- Jombang, Kediri, Madiun (sekitar)
- Remote (seluruh Indonesia)
