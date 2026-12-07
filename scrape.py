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
    """Ambil baris dari tabel. Berhenti di tabel pertama yang berisi pecahan gram."""
    for t in soup.find_all("table"):
        rows = {}
        for tr in t.find_all("tr"):
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
            if len(cells) < 2:
                continue
            g = weight(cells[0])
            nums = rupiah(" ".join(cells[1:]))
            if g and nums and g not in rows:
                rows[g] = (nums[0], nums[1] if len(nums) > 1 else "")
        if rows:
            return rows
    return {}


def text_lines(html):
    soup = BeautifulSoup(html, "html.parser")
    for s in soup(["script", "style", "noscript"]):
        s.decompose()
    return [l for l in soup.get_text("\n", strip=True).split("\n") if l.strip()]


def from_text(html):
    """Baca teks halaman: ambil blok pecahan gram PERTAMA (tab default = Galeri24)."""
    rows, cur = {}, None
    for line in text_lines(html):
        g = weight(line)
        if g:
            if g in rows:          # pecahan berulang = blok merek berikutnya, stop
                break
            cur = g
            rows[cur] = rupiah(line)
        elif cur:
            nums = rupiah(line)
            if nums:
                rows[cur] += nums
    return {g: (v[0], v[1] if len(v) > 1 else "") for g, v in rows.items() if v}


def debug(html):
    soup = BeautifulSoup(html, "html.parser")
    print("GAGAL: harga tidak ditemukan.")
    print("panjang HTML:", len(html))
    print("ada __NUXT_DATA__:", "__NUXT_DATA__" in html, "| ada __NUXT__:", "__NUXT__" in html)
    print("jumlah <table>:", len(soup.find_all("table")))
    print("script src:", [s["src"] for s in soup.find_all("script", src=True)][:8])
    print("--- baris teks yang memuat 'gram' atau 'Rp' (maks 60) ---")
    n = 0
    for l in text_lines(html):
        if re.search(r"gram|rp", l, re.I):
            print("  ", l[:150])
            n += 1
            if n >= 60:
                break
    print("--- 40 baris teks pertama ---")
    for l in text_lines(html)[:40]:
        print("  ", l[:120])


def main():
    r = requests.get(URL, timeout=30, headers={
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
        "Accept-Language": "id-ID,id;q=0.9"})
    r.raise_for_status()
    rows = from_tables(BeautifulSoup(r.text, "html.parser")) or from_text(r.text)
    if not rows:
        debug(r.text)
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
