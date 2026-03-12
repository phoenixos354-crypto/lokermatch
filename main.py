# ================================================
#  LOKERMATCH — MAIN
#  Jalankan: python main.py
# ================================================

import schedule
import time
import json
import os
from datetime import datetime

from config import JAM_NOTIFIKASI
from scraper import scrape_all
from matcher import match_jobs, extract_profile_from_cv
from notifier import send_daily_digest, send_new_job_alert, test_connection

PROFILE_FILE = "profile.json"
JOBS_FILE    = "jobs_cache.json"

# ── LOAD / SIMPAN PROFIL ──────────────────────────
def load_profile() -> dict:
    if os.path.exists(PROFILE_FILE):
        with open(PROFILE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    # Default profil — edit sesuai kebutuhanmu
    return {
        "nama": "Pengguna LokerMatch",
        "skills": [],
        "pengalaman_tahun": 0,
        "pendidikan": "",
        "bidang": "",
        "ringkasan": ""
    }

def save_profile(profile: dict):
    with open(PROFILE_FILE, "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)
    print(f"✅ Profil disimpan ke {PROFILE_FILE}")

def save_jobs(jobs: list):
    with open(JOBS_FILE, "w", encoding="utf-8") as f:
        json.dump(jobs, f, ensure_ascii=False, indent=2)
    print(f"✅ {len(jobs)} loker disimpan ke {JOBS_FILE}")

def load_jobs() -> list:
    if os.path.exists(JOBS_FILE):
        with open(JOBS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

# ── JOB PIPELINE ──────────────────────────────────
def run_daily_pipeline():
    print(f"\n{'='*50}")
    print(f"🚀 LokerMatch — {datetime.now().strftime('%d %B %Y %H:%M')}")
    print(f"{'='*50}")

    # 1. Load profil
    profile = load_profile()
    print(f"👤 Profil: {profile.get('nama', 'Unknown')} | {profile.get('bidang', '-')}")

    # 2. Scrape loker
    jobs = scrape_all()
    if not jobs:
        print("⚠️  Tidak ada loker yang berhasil di-scrape")
        return

    # 3. Match dengan AI
    print(f"\n🤖 Matching {len(jobs)} loker dengan profil...")
    matched_jobs = match_jobs(jobs, profile)

    # 4. Simpan cache
    save_jobs(matched_jobs)

    # 5. Kirim digest ke Telegram
    print(f"\n📨 Mengirim digest ke Telegram...")
    send_daily_digest(matched_jobs)

    # 6. Alert untuk loker super cocok (>85%)
    top_matches = [j for j in matched_jobs if j["match"] >= 85]
    if top_matches:
        print(f"🔔 {len(top_matches)} loker sangat cocok (>85%), kirim alert...")
        for job in top_matches[:3]:  # Max 3 alert
            send_new_job_alert(job)

    print(f"\n✅ Pipeline selesai! {len(matched_jobs)} loker diproses.")
    print(f"{'='*50}\n")

# ── SCHEDULER ─────────────────────────────────────
def start_scheduler():
    print(f"⏰ Scheduler aktif — digest dikirim setiap hari jam {JAM_NOTIFIKASI}")
    schedule.every().day.at(JAM_NOTIFIKASI).do(run_daily_pipeline)

    # Tampilkan waktu berikutnya
    next_run = schedule.next_run()
    print(f"⏭️  Jadwal berikutnya: {next_run.strftime('%d %B %Y %H:%M')}")

    while True:
        schedule.run_pending()
        time.sleep(30)

# ── MAIN ──────────────────────────────────────────
def main():
    print("""
╔══════════════════════════════════╗
║       🎯 LokerMatch v1.0         ║
║  AI-powered Job Finder           ║
║  Notifikasi Telegram Harian      ║
╚══════════════════════════════════╝
""")

    print("🔌 Test koneksi Telegram...")
    if not test_connection():
        print("❌ Gagal konek ke Telegram. Cek TELEGRAM_BOT_TOKEN di config.py")
        return

    print("\n✅ Koneksi OK!\n")
    print("Pilih mode:")
    print("  1. Jalankan sekarang (langsung scrape + kirim)")
    print("  2. Scheduler harian (otomatis jam 08.00)")
    print("  3. Keduanya (jalankan sekarang, lalu jadwalkan)")

    choice = input("\nPilihan (1/2/3): ").strip()

    if choice == "1":
        run_daily_pipeline()
    elif choice == "2":
        start_scheduler()
    elif choice == "3":
        run_daily_pipeline()
        start_scheduler()
    else:
        print("❌ Pilihan tidak valid")

if __name__ == "__main__":
    main()
