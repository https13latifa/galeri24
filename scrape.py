"""Ambil harga emas Galeri24 dan simpan ke data/harga.csv (1 baris per tanggal+gram)."""
import csv, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo
import requests
from bs4 import BeautifulSoup

URL = "https://galeri24.co.id/harga-emas"
CSV = "data/harga.csv"
WEIGHT = re.compile(r"^\s*(\d+(?:[.,]\d+)?)\s*(?:gram|gr|g)\b", re.I)


def weight(txt):
    m = WEIGHT.match(txt)
    if not m:
        return None
    s = m.group(1)
    s = s.replace(".", "") if re.fullmatch(r"\d{1,3}(\.\d{3})+", s) else s.replace(",", ".")
    f = float(s)
    return str(int(f)) if f == int(f) else str(f)


def rupiah(txt):
    return [int(x.replace(".", "")) for x in re.findall(r"(\d{1,3}(?:\.\d{3})+)", txt)]


def from_tables(soup):
    rows, picked = {}, []
    for t in soup.find_all("table"):
        h = t.find_previous(re.compile(r"^h[1-6]$"))
        if h and "galeri" in h.get_text().lower():
            picked.append(t)
    for t in picked or soup.find_all("table"):
        for tr in t.find_all("tr"):
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
            if len(cells) < 2:
                continue
            g = weight(cells[0])
            nums = rupiah(" ".join(cells[1:]))
            if g and nums:
                rows[g] = (nums[0], nums[1] if len(nums) > 1 else "")
        if rows and not picked:
            break
    return rows


def from_text(soup):
    text = soup.get_text("\n", strip=True)
    low = text.lower()
    i = low.find("galeri")
    if i < 0:
        return {}
    seg = text[i:]
    for stop in ("antam", "ubs"):
        j = seg.lower().find(stop, 10)
        if j > 0:
            seg = seg[:j]
    rows, cur = {}, None
    for line in seg.split("\n"):
        g = weight(line)
        if g:
            cur = g
            rows.setdefault(cur, [])
        elif cur:
            rows[cur] += rupiah(line)
    return {g: (v[0], v[1] if len(v) > 1 else "") for g, v in rows.items() if v}


def main():
    r = requests.get(URL, timeout=30, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36", "Accept-Language": "id-ID,id;q=0.9"})
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    rows = from_tables(soup) or from_text(soup)
    if not rows:
        print("GAGAL: harga tidak ditemukan. Cuplikan HTML:\n", r.text[:3000])
        sys.exit(1)
    today = datetime.now(ZoneInfo("Asia/Jakarta")).strftime("%Y-%m-%d")
    with open(CSV, newline="") as f:
        data = [x for x in csv.reader(f)][1:]
    data = [x for x in data if not (x[0] == today and x[1] in rows)]
    for g, (j, b) in rows.items():
        data.append([today, g, j, b])
    data.sort(key=lambda x: (x[0], float(x[1])))
    with open(CSV, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tanggal", "gram", "jual", "buyback"])
        w.writerows(data)
    print(f"OK {today}: {len(rows)} pecahan", {g: v for g, v in list(rows.items())[:3]})


main()
