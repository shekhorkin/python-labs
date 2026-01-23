import re
import time
from urllib.parse import urlsplit, urlunsplit, quote

import pandas as pd
import requests
from bs4 import BeautifulSoup
from tqdm import tqdm


INPUT_FILE = "Links.xlsx"
OUTPUT_FILE = "result.xlsx"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/143.0.0.0 Safari/537.36",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
}

SLEEP = 0.8
TIMEOUT = 30


def normalize_url(url: str) -> str:
    url = str(url).strip()
    p = urlsplit(url)
    path = quote(p.path, safe="/%")
    query = quote(p.query, safe="=&%")
    return urlunsplit((p.scheme, p.netloc, path, query, p.fragment))


def get_html(session: requests.Session, url: str):
    try:
        r = session.get(url, headers=HEADERS, timeout=TIMEOUT)
        return r.status_code, r.text
    except Exception:
        return None, None


def is_blocked(html: str) -> bool:
    if not html:
        return True
    s = html.lower()
    return "403 forbidden" in s or "access denied" in s or "cloudflare" in s


def extract_vessel_links_from_search(html: str):
    soup = BeautifulSoup(html, "lxml")
    links = []

    for a in soup.select("a[href]"):
        href = a.get("href", "")
        if not href:
            continue
        if "/vessels/details/" in href:
            links.append(href)
        elif href.startswith("/vessels/") and "-IMO-" in href:
            links.append(href)

    uniq = []
    seen = set()
    for h in links:
        if h not in seen:
            seen.add(h)
            uniq.append(h)

    return uniq


def absolutize(base_url: str, href: str) -> str:
    if href.startswith("http"):
        return href
    p = urlsplit(base_url)
    return f"{p.scheme}://{p.netloc}{href}"


def parse_vessel_details(html: str):
    soup = BeautifulSoup(html, "lxml")

    name = None
    h1 = soup.find("h1")
    if h1 and h1.get_text(strip=True):
        name = h1.get_text(strip=True)
    else:
        title = soup.title.get_text(" ", strip=True) if soup.title else ""
        if title:
            name = title.split(",")[0].strip()

    text = soup.get_text("\n", strip=True)

    imo = None
    mmsi = None

    m = re.search(r"IMO\s*/\s*MMSI[^\d]*(\d{7,8})\s*/\s*(\d{9})", text)
    if m:
        imo, mmsi = m.group(1), m.group(2)
    else:
        m1 = re.search(r"\bIMO\b[^\d]*(\d{7,8})\b", text)
        m2 = re.search(r"\bMMSI\b[^\d]*(\d{9})\b", text)
        imo = m1.group(1) if m1 else None
        mmsi = m2.group(1) if m2 else None

    vtype = None
    patterns = [
        r"\bAIS\s*Type\b[^\w]*(.+)",
        r"\bShip\s*Type\b[^\w]*(.+)",
        r"\bAIS\s*тип\b[^\w]*(.+)",
    ]

    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            vtype = m.group(1).split("\n")[0].strip()
            break

    return name, imo, mmsi, vtype


def main():
    df = pd.read_excel(INPUT_FILE)
    session = requests.Session()
    results = []

    urls = df["Ссылка"].dropna().astype(str).head(200).tolist()

    for raw_url in tqdm(urls, desc="Processing"):
        url = normalize_url(raw_url)

        status, html = get_html(session, url)
        if status != 200 or is_blocked(html):
            time.sleep(SLEEP)
            continue

        vessel_hrefs = extract_vessel_links_from_search(html)
        if len(vessel_hrefs) != 1:
            time.sleep(SLEEP)
            continue

        vessel_url = normalize_url(absolutize(url, vessel_hrefs[0]))
        st2, html2 = get_html(session, vessel_url)
        if st2 != 200 or is_blocked(html2):
            time.sleep(SLEEP)
            continue

        name, imo, mmsi, vtype = parse_vessel_details(html2)
        if not name:
            time.sleep(SLEEP)
            continue

        results.append({
            "Name": name,
            "IMO": imo,
            "MMSI": mmsi,
            "Type": vtype,
            "Source": vessel_url
        })

        time.sleep(SLEEP)

    pd.DataFrame(results, columns=["Name", "IMO", "MMSI", "Type", "Source"]).to_excel(
        OUTPUT_FILE, index=False
    )

    print(f"Готово. result.xlsx записей: {len(results)}")


if __name__ == "__main__":
    main()
