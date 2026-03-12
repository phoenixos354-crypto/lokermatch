# ================================================
#  LOKERMATCH — MATCHER (Groq AI)
# ================================================

import json
import re
from groq import Groq
from config import GROQ_API_KEY

client = Groq(api_key=GROQ_API_KEY)
MODEL  = "llama-3.1-8b-instant"

def chat(prompt: str) -> str:
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[{"role":"user","content":prompt}],
        temperature=0.1,
        max_tokens=2048,
    )
    return resp.choices[0].message.content.strip()

def extract_json_array(text: str) -> list:
    """Ekstrak JSON array dari teks apapun, sekuat mungkin"""
    # Hapus markdown
    text = re.sub(r"```json|```", "", text).strip()

    # Coba parse langsung
    try:
        result = json.loads(text)
        if isinstance(result, list):
            return result
        if isinstance(result, dict):
            # Kalau dict, cari value yang list
            for v in result.values():
                if isinstance(v, list):
                    return v
            return [result]
    except:
        pass

    # Cari array JSON di dalam teks
    try:
        match = re.search(r'\[[\s\S]*?\]', text)
        if match:
            return json.loads(match.group())
    except:
        pass

    return []

def extract_profile_from_cv(cv_text: str) -> dict:
    prompt = f"""Extract CV information into JSON. Return ONLY a JSON object, nothing else.

CV text:
{cv_text[:3000]}

Return format:
{{"nama":"...","skills":["skill1","skill2"],"pengalaman_tahun":0,"pendidikan":"...","bidang":"...","ringkasan":"satu paragraf singkat"}}"""
    try:
        raw = chat(prompt)
        raw = re.sub(r"```json|```", "", raw).strip()
        # Ambil object JSON pertama
        match = re.search(r'\{[\s\S]*\}', raw)
        if match:
            return json.loads(match.group())
        return json.loads(raw)
    except Exception as e:
        print(f"⚠️  Gagal ekstrak profil CV: {e}")
        return {}

def match_jobs(jobs: list, profile: dict) -> list:
    if not profile:
        print("⚠️  Profil kosong, skip matching")
        for job in jobs:
            job["match"] = 50
        return jobs

    profile_str = json.dumps(profile, ensure_ascii=False)
    batch_size  = 5  # Kecil supaya response lebih bersih

    for i in range(0, len(jobs), batch_size):
        batch = jobs[i:i+batch_size]

        # Buat input sederhana
        jobs_input = []
        for j, job in enumerate(batch):
            jobs_input.append({
                "id": j,
                "title": job.get("title",""),
                "company": job.get("company",""),
                "location": job.get("location",""),
                "type": job.get("type","")
            })

        n = len(batch)
        example = [{"id":j,"match_score":75,"tags":["tag1","tag2"],"summary":"desc"} for j in range(n)]
        prompt = (
            f"Score these {n} jobs for this candidate. "
            f"Reply with ONLY a valid JSON array of exactly {n} objects. "
            f"Each object must have: id (integer), match_score (0-100), tags (array of 3 strings), summary (one Indonesian sentence). "
            f"No explanation, no extra text, no markdown.\n"
            f"Candidate skills and background: {profile_str}\n"
            f"Jobs list: {json.dumps(jobs_input, ensure_ascii=False)}"
        )

        try:
            raw     = chat(prompt)
            results = extract_json_array(raw)

            for r in results:
                if not isinstance(r, dict) or "match_score" not in r:
                    continue
                idx = i + int(r.get("id", 0))
                if 0 <= idx < len(jobs):
                    jobs[idx]["match"]   = int(r.get("match_score", 50))
                    jobs[idx]["tags"]    = r.get("tags", [])
                    jobs[idx]["summary"] = r.get("summary", "")

        except Exception as e:
            print(f"⚠️  Matching batch {i//batch_size+1} error: {e}")
            for job in batch:
                job.setdefault("match", 50)

    jobs.sort(key=lambda x: x.get("match", 0), reverse=True)
    print(f"✅ Matching selesai: {len(jobs)} loker diproses")
    return jobs

def generate_cover_letter(job: dict, profile: dict) -> str:
    is_remote   = job.get("type") == "Remote"
    profile_str = json.dumps(profile, ensure_ascii=False)

    prompt = f"""Buatkan surat lamaran kerja profesional dalam Bahasa Indonesia.

Posisi: {job.get('title','')}
Perusahaan: {job.get('company','')}
Lokasi: {job.get('location','')}
Tipe: {job.get('type','')}

Profil Pelamar: {profile_str}

{'Posisi remote — sebutkan kesiapan bekerja jarak jauh.' if is_remote else ''}

Buat surat 3-4 paragraf, profesional, personal. Sertakan tanggal hari ini, salam pembuka, isi, penutup, tanda tangan. Gunakan nama dari profil."""

    try:
        return chat(prompt)
    except Exception as e:
        return f"Gagal generate surat lamaran: {e}"
