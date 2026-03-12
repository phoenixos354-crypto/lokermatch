# ================================================
#  LOKERMATCH — NOTIFIER
#  Kirim notifikasi ke Telegram
# ================================================

import requests
from datetime import datetime
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

BASE_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

def send_message(text: str, parse_mode="Markdown") -> bool:
    """Kirim pesan teks ke Telegram"""
    try:
        res = requests.post(f"{BASE_URL}/sendMessage", json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": text[:4096],  # Telegram max 4096 karakter
            "parse_mode": parse_mode,
            "disable_web_page_preview": True
        }, timeout=10)
        data = res.json()
        if data.get("ok"):
            print(f"✅ Pesan terkirim ke Telegram")
            return True
        else:
            print(f"⚠️  Telegram error: {data.get('description')}")
            return False
    except Exception as e:
        print(f"⚠️  Gagal kirim Telegram: {e}")
        return False

def send_daily_digest(jobs: list):
    """Kirim digest harian — top 5 loker terbaik"""
    if not jobs:
        send_message("🔍 Tidak ada loker baru hari ini.")
        return

    top5 = sorted(jobs, key=lambda x: x["match"], reverse=True)[:5]
    tanggal = datetime.now().strftime("%A, %d %B %Y")

    lines = []
    for i, job in enumerate(top5, 1):
        tipe_icon = {"Remote": "🌐", "Hybrid": "🔀", "Full Time": "🏢", "Part Time": "⏰"}.get(job["type"], "💼")
        lines.append(
            f"{i}\\. *{escape_md(job['title'])}*\n"
            f"   🏢 {escape_md(job['company'])}\n"
            f"   📍 {escape_md(job['location'])} {tipe_icon} {escape_md(job['type'])}\n"
            f"   💰 {escape_md(job['salary'])}\n"
            f"   🎯 *{job['match']}% cocok*\n"
            f"   🔗 [Lihat Loker]({job.get('url', '#')})"
        )

    header = (
        f"🌅 *Digest Loker Harian*\n"
        f"📅 {tanggal}\n"
        f"━━━━━━━━━━━━━━━━━━\n\n"
    )
    footer = (
        f"\n\n━━━━━━━━━━━━━━━━━━\n"
        f"🤖 _Powered by LokerMatch \\+ Gemini AI_\n"
        f"💡 _Buka app untuk buat surat lamaran otomatis\\!_"
    )

    text = header + "\n\n".join(lines) + footer
    send_message(text, parse_mode="MarkdownV2")

def send_cover_letter(job: dict, letter: str):
    """Kirim surat lamaran ke Telegram"""
    header = (
        f"✍️ *Surat Lamaran Otomatis*\n"
        f"💼 {job['title']} — {job['company']}\n"
        f"📍 {job['location']}\n"
        f"━━━━━━━━━━━━━━━━━━\n\n"
    )
    send_message(header + letter)

def send_new_job_alert(job: dict):
    """Kirim alert loker baru yang sangat cocok (>85%)"""
    tipe_icon = {"Remote": "🌐", "Hybrid": "🔀", "Full Time": "🏢", "Part Time": "⏰"}.get(job["type"], "💼")
    text = (
        f"🔔 *Loker Baru yang Sangat Cocok\\!*\n\n"
        f"💼 *{escape_md(job['title'])}*\n"
        f"🏢 {escape_md(job['company'])}\n"
        f"📍 {escape_md(job['location'])} {tipe_icon}\n"
        f"💰 {escape_md(job['salary'])}\n"
        f"🎯 *{job['match']}% cocok dengan profilmu*\n\n"
        f"📝 _{escape_md(job.get('summary', ''))}_\n\n"
        f"🔗 [Lihat Loker]({job.get('url', '#')})"
    )
    send_message(text, parse_mode="MarkdownV2")

def escape_md(text: str) -> str:
    """Escape karakter spesial MarkdownV2"""
    if not text:
        return ""
    chars = r'\_*[]()~`>#+-=|{}.!'
    return re.sub(f'([{re.escape(chars)}])', r'\\\1', str(text))

def test_connection():
    """Test koneksi ke Telegram Bot"""
    return send_message(
        "🎉 *LokerMatch berhasil terhubung\\!*\n\n"
        "Bot siap mengirimkan notifikasi loker harian jam 08\\.00 setiap hari\\.\n\n"
        "🤖 _Powered by Gemini AI_",
        parse_mode="MarkdownV2"
    )

import re  # pastikan re diimport

if __name__ == "__main__":
    print("Testing Telegram connection...")
    test_connection()
