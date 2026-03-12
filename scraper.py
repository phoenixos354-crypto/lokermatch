# ================================================
#  LOKERMATCH — SCRAPER (jobspy + dynamic keywords)
# ================================================

import re
import json
import os
from datetime import datetime
from jobspy import scrape_jobs
from config import LOKASI_UTAMA, LOKASI_SEKITAR

PROFILE_FILE = "profile.json"

def clean(text):
    if not text:
        return ""
    return re.sub(r'\s+', ' ', str(text).strip())

def detect_type(row):
    combined = (clean(row.get("job_type","")) + " " + clean(row.get("location","")) + " " + clean(row.get("title",""))).lower()
    if any(w in combined for w in ["remote","wfh","work from home"]):
        return "Remote"
    if "hybrid" in combined:
        return "Hybrid"
    if any(w in combined for w in ["part time","parttime"]):
        return "Part Time"
    return "Full Time"

def df_to_jobs(df, default_location=""):
    jobs = []
    for _, row in df.iterrows():
        if row.get("min_amount") and row.get("max_amount"):
            salary = f"Rp {int(row['min_amount']):,} – {int(row['max_amount']):,}"
        else:
            salary = "Tidak disebutkan"
        jobs.append({
            "title":      clean(row.get("title")),
            "company":    clean(row.get("company")),
            "location":   clean(row.get("location")) or default_location,
            "salary":     salary,
            "type":       detect_type(row),
            "source":     clean(row.get("site","")).capitalize(),
            "url":        clean(row.get("job_url","")),
            "summary":    clean(row.get("description",""))[:300] if row.get("description") else "",
            "match":      0,
            "tags":       [],
            "scraped_at": datetime.now().isoformat()
        })
    return jobs

def get_keywords_from_profile() -> list:
    """Ambil keyword pencarian dari profil CV secara dinamis"""
    keywords = []
    try:
        if os.path.exists(PROFILE_FILE):
            with open(PROFILE_FILE, "r", encoding="utf-8") as f:
                profile = json.load(f)

            # Dari skills
            skills = profile.get("skills", [])
            keywords += skills[:3]  # Ambil 3 skill teratas

            # Dari bidang
            bidang = profile.get("bidang", "")
            if bidang:
                keywords.append(bidang)

            # Mapping bidang ke keyword pencarian yang relevan
            bidang_keywords = {
                "ui/ux": ["UI UX Designer", "UX Designer", "UI Designer"],
                "design": ["Graphic Designer", "Visual Designer", "Creative Designer"],
                "web": ["Web Developer", "Frontend Developer", "Web Designer"],
                "marketing": ["Digital Marketing", "Social Media", "Content Creator"],
                "teknologi informasi": ["IT Staff", "Software Developer", "Programmer"],
                "akuntansi": ["Akuntan", "Finance Staff", "Accounting"],
                "administrasi": ["Admin Staff", "Administration", "Office Staff"],
            }

            bidang_lower = bidang.lower()
            for key, kws in bidang_keywords.items():
                if key in bidang_lower:
                    keywords += kws[:2]
                    break

    except Exception as e:
        print(f"⚠️  Gagal baca profil untuk keywords: {e}")

    # Fallback kalau kosong
    if not keywords:
        keywords = ["staff", "karyawan"]

    # Hapus duplikat, batasi 5 keyword
    seen = set()
    unique = []
    for k in keywords:
        if k.lower() not in seen:
            seen.add(k.lower())
            unique.append(k)

    print(f"🔑 Keywords dari CV: {unique[:5]}")
    return unique[:5]

def scrape_location(location: str, keywords: list, results_wanted: int = 10):
    jobs = []
    for keyword in keywords[:3]:  # Max 3 keyword per lokasi
        try:
            df = scrape_jobs(
                site_name=["indeed", "linkedin"],
                search_term=keyword,
                location=location + ", Jawa Timur, Indonesia",
                results_wanted=results_wanted,
                hours_old=72,
                country_indeed="Indonesia",
            )
            new_jobs = df_to_jobs(df, location)
            jobs += new_jobs
            print(f"  ✅ '{keyword}' di {location}: {len(df)} loker")
        except Exception as e:
            print(f"  ⚠️  '{keyword}' di {location}: {e}")
    return jobs

def scrape_remote(keywords: list, results_wanted: int = 10):
    jobs = []
    for keyword in keywords[:2]:  # Max 2 keyword untuk remote
        try:
            df = scrape_jobs(
                site_name=["indeed", "linkedin"],
                search_term=keyword,
                location="Indonesia",
                results_wanted=results_wanted,
                hours_old=72,
                country_indeed="Indonesia",
                is_remote=True,
            )
            remote_jobs = df_to_jobs(df, "Remote")
            for j in remote_jobs:
                j["type"] = "Remote"
                j["location"] = "Remote"
            jobs += remote_jobs
            print(f"  ✅ Remote '{keyword}': {len(df)} loker")
        except Exception as e:
            print(f"  ⚠️  Remote '{keyword}': {e}")
    return jobs

def scrape_all():
    print("\n🔍 Mulai scraping loker...")

    # Ambil keyword dinamis dari CV/profil
    keywords = get_keywords_from_profile()

    all_jobs = []
    locations = [LOKASI_UTAMA] + LOKASI_SEKITAR

    for loc in locations:
        print(f"\n📍 Lokasi: {loc}")
        all_jobs += scrape_location(loc, keywords)

    print(f"\n🌐 Loker Remote")
    all_jobs += scrape_remote(keywords)

    # Hapus duplikat
    seen, unique = set(), []
    for job in all_jobs:
        key = (job["title"].lower(), job["company"].lower())
        if key not in seen and job["title"] and job["company"]:
            seen.add(key)
            unique.append(job)

    print(f"\n✅ Total loker unik: {len(unique)}")
    return unique

if __name__ == "__main__":
    jobs = scrape_all()
    for j in jobs[:5]:
        print(f"  → {j['title']} | {j['company']} | {j['location']} | {j['type']}")
