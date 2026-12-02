#!/usr/bin/env python3
"""Collect cybersecurity headlines from public RSS/Atom feeds and write data/news.json."""
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "news.json"
KEEP_DAYS = 45
MAX_ITEMS = 300
USER_AGENT = "BreachWatch/1.0 (+public cybersecurity awareness dashboard)"

FEEDS = [
    ("BleepingComputer", "https://www.bleepingcomputer.com/feed/"),
    ("The Hacker News", "https://feeds.feedburner.com/TheHackersNews"),
    ("Krebs on Security", "https://krebsonsecurity.com/feed/"),
    ("SecurityWeek", "https://feeds.feedburner.com/securityweek"),
    ("Dark Reading", "https://www.darkreading.com/rss.xml"),
    ("The Record", "https://therecord.media/feed"),
    ("CyberScoop", "https://cyberscoop.com/feed/"),
    ("Malwarebytes", "https://www.malwarebytes.com/blog/feed/index.xml"),
    ("Cyber Security News", "https://cybersecuritynews.com/feed/"),
]

def rx(*words):
    return re.compile(r"\b(?:" + "|".join(words) + r")\b", re.I)

PAYMENTS = rx(
    r"payment processors?", r"payment (?:card|data|platform|provider|gateway|system)s?",
    r"card (?:data|numbers?|details|theft|fraud)", r"(?:credit|debit) cards?",
    r"skimm\w*", r"magecart", r"formjacking", r"point[- ]of[- ]sale", r"\bPOS\b",
    r"merchants?", r"checkout", r"card[- ]not[- ]present", r"carding", r"stripe", r"paypal",
    r"visa", r"mastercard", r"fintech", r"acquirer", r"payments? (?:firm|company|giant)",
)
AI_TERMS = rx(
    r"ai agents?", r"agentic", r"agent swarms?", r"swarms?", r"autonomous agents?",
    r"ai[- ](?:driven|powered|assisted|enabled|orchestrated)", r"llm[- ]powered",
    r"cairn", r"rogue ai", r"ai-generated malware", r"vibe[- ]hack\w*",
)
ATTACK = rx(
    r"hack\w*", r"breach\w*", r"attack\w*", r"intrusion", r"exploit\w*", r"stol[ae]n?",
    r"compromis\w*", r"ransomware", r"campaign", r"leak\w*", r"exposed?",
)
BREACH = rx(
    r"data breach(?:es)?", r"breach(?:ed)?", r"data leak", r"third[- ]party", r"supply[- ]chain",
    r"customers? data", r"personal (?:data|information)", r"exposed? (?:data|records)",
)
CLOUD = rx(
    r"aws", r"azure", r"api keys?", r"access tokens?", r"credentials?", r"github", r"okta",
    r"identity", r"oauth", r"saas", r"cloud", r"secrets?",
)
CRITICAL = rx(
    r"millions?", r"\d[\d,]{5,}", r"card numbers?", r"cvv", r"swarm", r"zero[- ]day",
    r"actively exploited", r"processor", r"outage", r"disrupt\w*",
)

def classify(title):
    pay = bool(PAYMENTS.search(title))
    ai = bool(AI_TERMS.search(title)) and bool(ATTACK.search(title))
    breach = bool(BREACH.search(title))
    cloud = bool(CLOUD.search(title)) and bool(ATTACK.search(title))
    if pay and ATTACK.search(title):
        cat = "payments"
    elif ai:
        cat = "ai"
    elif breach:
        cat = "breach"
    elif cloud:
        cat = "cloud"
    else:
        return None
    sev = "crit" if (cat in ("payments", "ai") and CRITICAL.search(title)) else (
        "elev" if cat in ("payments", "ai") or CRITICAL.search(title) else "info")
    return cat, sev

def clean(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", text).strip()

def parse_date(value):
    if not value:
        return None
    value = value.strip()
    try:
        dt = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)

def local(tag):
    return tag.rsplit("}", 1)[-1]

def parse_feed(xml_bytes, source):
    root = ET.fromstring(xml_bytes)
    items = []
    for node in root.iter():
        name = local(node.tag)
        if name not in ("item", "entry"):
            continue
        title = link = date = None
        for child in node:
            cname = local(child.tag)
            if cname == "title":
                title = clean("".join(child.itertext()))
            elif cname == "link":
                link = child.get("href") or (child.text or "").strip()
            elif cname in ("pubDate", "published", "updated", "date") and not date:
                date = parse_date(child.text)
        if title and link and date and link.startswith("https://"):
            items.append({"title": title, "url": link, "date": date, "source": source})
    return items

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read()

def norm(title):
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()

def load_existing():
    if not OUT.exists():
        return []
    try:
        return json.loads(OUT.read_text(encoding="utf-8")).get("items", [])
    except (ValueError, OSError):
        return []

def main():
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=KEEP_DAYS)
    merged = {}
    for it in load_existing():
        merged[it["u"]] = it
    ok, failed = 0, []
    for source, url in FEEDS:
        try:
            entries = parse_feed(fetch(url), source)
            ok += 1
        except Exception as exc:
            failed.append("%s (%s)" % (source, type(exc).__name__))
            continue
        for e in entries:
            if e["date"] < cutoff or e["date"] > now + timedelta(hours=6):
                continue
            result = classify(e["title"])
            if not result:
                continue
            cat, sev = result
            merged[e["url"]] = {
                "t": e["title"], "u": e["url"], "s": e["source"],
                "d": e["date"].strftime("%Y-%m-%dT%H:%M:%SZ"), "c": cat, "v": sev,
            }
    if ok == 0:
        print("No feeds could be read; leaving news.json unchanged.", file=sys.stderr)
        return 0
    seen, items = set(), []
    for it in sorted(merged.values(), key=lambda x: x["d"], reverse=True):
        if it["d"] < cutoff.strftime("%Y-%m-%dT%H:%M:%SZ"):
            continue
        key = norm(it["t"])
        if key in seen:
            continue
        seen.add(key)
        items.append(it)
    items = items[:MAX_ITEMS]
    payload = {"updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "feeds_ok": ok, "items": items}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("Wrote %d items from %d feeds." % (len(items), ok))
    if failed:
        print("Skipped: " + ", ".join(failed))
    return 0

if __name__ == "__main__":
    sys.exit(main())
