#!/usr/bin/env python3
from pathlib import Path
import json
import re
import csv
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from html import unescape

BASE = Path.home() / "FreedomArchitect" / "11_Auto_Job_Finder"
DATA = BASE / "data"
OUT = BASE / "output"

def load_sources():
    src = (DATA / "sources.txt").read_text(encoding="utf-8").splitlines()
    return [s.strip() for s in src if s.strip() and not s.strip().startswith("#")]

def load_criteria():
    return json.loads((DATA / "criteria.json").read_text(encoding="utf-8"))

def fetch(url: str) -> str:
    req = Request(url, headers={
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome Safari"
    })
    with urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", errors="ignore")

def clean(text: str) -> str:
    text = unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def extract_candidates(html: str, source_url: str):
    links = re.findall(r'<a[^>]+href=["\\\']([^"\\\']+)["\\\'][^>]*>(.*?)</a>', html, flags=re.I|re.S)
    candidates = []
    for href, inner in links:
        title = clean(inner)
        if len(title) < 8 or len(title) > 140:
            continue
        low = title.lower()
        if not any(k in low for k in ["security", "cyber", "soc", "network", "incident", "threat", "analyst"]):
            continue
        if href.startswith("/"):
            m = re.match(r"(https?://[^/]+)", source_url)
            if m:
                href = m.group(1) + href
        candidates.append({
            "title": title,
            "company": "Unknown",
            "location": "Unknown",
            "link": href,
            "source": source_url
        })
    seen = set()
    deduped = []
    for c in candidates:
        key = (c["title"], c["link"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(c)
    return deduped[:50]

def remote_gate(job, criteria):
    blob = " ".join([
        job.get("title", ""),
        job.get("company", ""),
        job.get("location", ""),
        job.get("source", "")
    ]).lower()

    for marker in criteria.get("remote_disqualifiers", []):
        if marker.lower() in blob:
            return "REMOTE_FAIL", marker

    for marker in criteria.get("remote_markers", []):
        if marker.lower() in blob:
            return "REMOTE_PASS", marker

    if criteria.get("remote_required", False):
        return "REMOTE_UNVERIFIED", ""

    return "REMOTE_NOT_REQUIRED", ""

def score_job(job, criteria):
    title_blob = " ".join([
        job.get("title",""),
        job.get("company",""),
        job.get("location",""),
        job.get("source","")
    ]).lower()

    w = criteria["weights"]
    score = 0
    matched = []

    remote_state, remote_basis = remote_gate(job, criteria)
    job["remote_state"] = remote_state
    job["remote_basis"] = remote_basis

    if remote_state == "REMOTE_FAIL":
        score += w.get("remote_fail_penalty", -1000)
        matched.append(f"-remote_fail:{remote_basis}")
        return score, ", ".join(matched)

    if remote_state == "REMOTE_UNVERIFIED":
        score += w.get("remote_unverified_penalty", -100)
        matched.append("-remote_unverified")
    elif remote_state == "REMOTE_PASS":
        score += w.get("remote_bonus", 0)
        matched.append(f"+remote:{remote_basis}")

    for kw in criteria["target_keywords"]:
        if kw.lower() in title_blob:
            score += w["target_keyword"]
            matched.append(f"+kw:{kw}")

    for loc in criteria.get("preferred_locations", []):
        if loc.lower() in title_blob:
            score += w["preferred_location"]
            matched.append(f"+loc:{loc}")

    for ek in criteria["entry_keywords"]:
        if ek.lower() in title_blob:
            score += w["entry_bonus"]
            matched.append(f"+entry:{ek}")
            break

    for nk in criteria["negative_keywords"]:
        if nk.lower() in title_blob:
            score += w["negative_penalty"]
            matched.append(f"-neg:{nk}")

    return score, ", ".join(matched)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sources = load_sources()
    criteria = load_criteria()

    all_jobs = []
    for src in sources:
        try:
            html = fetch(src)
            candidates = extract_candidates(html, src)
            all_jobs.extend(candidates)
        except (URLError, HTTPError, TimeoutError, Exception) as e:
            all_jobs.append({
                "title": f"[SOURCE ERROR] {src}",
                "company": "N/A",
                "location": "N/A",
                "link": src,
                "source": src,
                "score": -9999,
                "matched": f"error:{type(e).__name__}",
                "remote_state": "SOURCE_ERROR",
                "remote_basis": ""
            })

    ranked = []
    for job in all_jobs:
        if "score" not in job:
            score, matched = score_job(job, criteria)
            job["score"] = score
            job["matched"] = matched
        ranked.append(job)

    ranked.sort(
        key=lambda x: (
            1 if x.get("remote_state") == "REMOTE_PASS" else 0,
            x["score"]
        ),
        reverse=True
    )

    fieldnames = [
        "score", "remote_state", "remote_basis",
        "title", "company", "location", "link", "source", "matched"
    ]

    csv_path = OUT / "jobs_ranked.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(ranked)

    md_path = OUT / "jobs_ranked.md"
    with md_path.open("w", encoding="utf-8") as f:
        f.write("# Ranked Job Results — REMOTE ONLY\n\n")
        f.write("> Human Command constraint: 100% remote is a hard employment requirement. ")
        f.write("REMOTE_UNVERIFIED results are leads only and must not enter the qualifying application lane until primary-source verification.\n\n")
        f.write("| Score | Remote Gate | Title | Company | Location | Match Notes |\n")
        f.write("|------:|-------------|-------|---------|----------|-------------|\n")
        for r in ranked[:50]:
            title = r["title"].replace("|", "/")
            company = r["company"].replace("|", "/")
            location = r["location"].replace("|", "/")
            matched = r["matched"].replace("|", "/")
            remote_state = r.get("remote_state", "UNKNOWN")
            f.write(f"| {r['score']} | {remote_state} | [{title}]({r['link']}) | {company} | {location} | {matched} |\n")

    qualifying = [r for r in ranked if r.get("remote_state") == "REMOTE_PASS"]
    print(f"Created: {csv_path}")
    print(f"Created: {md_path}")
    print(f"Ranked jobs: {len(ranked)}")
    print(f"REMOTE_PASS jobs: {len(qualifying)}")
    print(f"REMOTE_UNVERIFIED jobs: {sum(1 for r in ranked if r.get('remote_state') == 'REMOTE_UNVERIFIED')}")
    print(f"REMOTE_FAIL jobs: {sum(1 for r in ranked if r.get('remote_state') == 'REMOTE_FAIL')}")

if __name__ == "__main__":
    main()
