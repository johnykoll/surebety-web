#!/usr/bin/env python3
"""Oznámi vyhľadávačom (Bing, Seznam, Yandex…) nové a zmenené stránky cez IndexNow.

Spúšťa sa v GitHub Actions po nahratí webu na Websupport.
Posiela len adresy zo sitemap s lastmod za posledné 2 dni, aby sme vyhľadávače nezahlcovali.
  python indexnow.py         # len nedávno zmenené
  python indexnow.py --all   # všetky adresy zo sitemap (napr. pri prvom spustení)
"""
import datetime, re, sys
from pathlib import Path

import requests

HOST = "surebety.blog"
KEY = "f593d1cdcc9cf48d7c52c9378fe6977e"  # rovnaký kľúč je v súbore https://surebety.blog/<KEY>.txt


def main():
    sm = Path("_site/sitemap.xml").read_text(encoding="utf-8")
    entries = re.findall(r"<loc>(.*?)</loc>(?:<lastmod>(.*?)</lastmod>)?", sm)
    if "--all" in sys.argv:
        urls = [u for u, _ in entries]
    else:
        since = (datetime.date.today() - datetime.timedelta(days=2)).isoformat()
        urls = [u for u, lm in entries if lm and lm >= since]
    if not urls:
        print("IndexNow: žiadne nové ani zmenené stránky.")
        return
    r = requests.post("https://api.indexnow.org/indexnow", timeout=30, json={
        "host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls})
    print(f"IndexNow: {len(urls)} adries → HTTP {r.status_code} {r.text[:200]}")
    for u in urls:
        print("  ", u)
    if r.status_code >= 400:
        sys.exit(1)


if __name__ == "__main__":
    main()
