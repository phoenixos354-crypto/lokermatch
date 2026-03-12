# ================================================
#  LOKERMATCH — WEB SERVER (Flask)
#  Jalankan: python server.py
#  Buka: http://localhost:5000
# ================================================

import os
import json
import threading
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

app = Flask(__name__, static_folder="frontend")
CORS(app)

PROFILE_FILE  = "profile.json"
JOBS_FILE     = "jobs_cache.json"
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Status scraping global
scrape_status_info = {"running": False, "total": 0}

def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def clear_jobs_cache():
    """Hapus cache loker lama"""
    if os.path.exists(JOBS_FILE):
        os.remove(JOBS_FILE)
        print("🗑️  Cache loker lama dihapus")

# ── FRONTEND ──────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory("frontend", "index.html")

# ── PROFILE API ───────────────────────────────────
@app.route("/api/profile", methods=["GET"])
def get_profile():
    return jsonify(load_json(PROFILE_FILE, {}))

@app.route("/api/profile", methods=["POST"])
def save_profile():
    data = request.json
    save_json(PROFILE_FILE, data)
    return jsonify({"ok": True})

# ── UPLOAD CV ─────────────────────────────────────
@app.route("/api/upload-cv", methods=["POST"])
def upload_cv():
    if "file" not in request.files:
        return jsonify({"ok": False, "error": "Tidak ada file"}), 400

    file = request.files["file"]
    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"ok": False, "error": "Hanya PDF yang didukung"}), 400

    filepath = os.path.join(UPLOAD_FOLDER, "cv.pdf")
    file.save(filepath)

    try:
        import PyPDF2
        text = ""
        with open(filepath, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text() or ""

        if not text.strip():
            return jsonify({"ok": False, "error": "PDF tidak bisa dibaca"}), 400

        from matcher import extract_profile_from_cv
        profile = extract_profile_from_cv(text)

        if profile:
            save_json(PROFILE_FILE, profile)
            # ✅ Hapus cache lama supaya tidak tampil loker dari CV sebelumnya
            clear_jobs_cache()
            scrape_status_info["total"] = 0
            scrape_status_info["running"] = False
            return jsonify({"ok": True, "profile": profile})
        else:
            return jsonify({"ok": False, "error": "Gagal ekstrak profil dari CV"}), 500

    except Exception as e:
        print(f"⚠️  Upload CV error: {e}")
        return jsonify({"ok": False, "error": str(e)}), 500

# ── JOBS API ──────────────────────────────────────
@app.route("/api/jobs", methods=["GET"])
def get_jobs():
    return jsonify(load_json(JOBS_FILE, []))

@app.route("/api/scrape", methods=["POST"])
def run_scrape():
    if scrape_status_info["running"]:
        return jsonify({"ok": True, "message": "Scraping sudah berjalan..."})

    # Hapus cache lama sebelum scraping baru
    clear_jobs_cache()
    scrape_status_info["running"] = True
    scrape_status_info["total"]   = 0

    def task():
        try:
            from scraper import scrape_all
            from matcher import match_jobs
            from notifier import send_daily_digest, send_new_job_alert

            profile = load_json(PROFILE_FILE, {})
            jobs    = scrape_all()

            if jobs:
                matched = match_jobs(jobs, profile)
                save_json(JOBS_FILE, matched)
                scrape_status_info["total"] = len(matched)

                send_daily_digest(matched)
                # Kirim alert hanya untuk 1 loker terbaik saja
                top = [j for j in matched if j.get("match", 0) >= 85]
                if top:
                    send_new_job_alert(top[0])
        except Exception as e:
            print(f"⚠️  Scraping error: {e}")
        finally:
            scrape_status_info["running"] = False

    thread = threading.Thread(target=task, daemon=True)
    thread.start()
    return jsonify({"ok": True, "message": "Scraping dimulai!"})

@app.route("/api/scrape/status", methods=["GET"])
def scrape_status():
    jobs  = load_json(JOBS_FILE, [])
    total = len(jobs)
    return jsonify({
        "total":   total,
        "has_data": total > 0,
        "running": scrape_status_info["running"]
    })

# ── COVER LETTER ──────────────────────────────────
@app.route("/api/cover-letter", methods=["POST"])
def cover_letter():
    data    = request.json
    job     = data.get("job", {})
    profile = load_json(PROFILE_FILE, {})
    if not profile:
        return jsonify({"ok": False, "error": "Upload CV dulu!"}), 400
    try:
        from matcher import generate_cover_letter
        letter = generate_cover_letter(job, profile)
        return jsonify({"ok": True, "letter": letter})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

# ── TELEGRAM TEST ─────────────────────────────────
@app.route("/api/telegram/test", methods=["POST"])
def telegram_test():
    try:
        from notifier import test_connection
        ok = test_connection()
        return jsonify({"ok": ok})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

# ── MAIN ──────────────────────────────────────────
if __name__ == "__main__":
    print("""
╔══════════════════════════════════╗
║    🎯 LokerMatch Web Server      ║
║    http://localhost:5000         ║
╚══════════════════════════════════╝
""")
    app.run(debug=False, host="0.0.0.0", port=5000)
