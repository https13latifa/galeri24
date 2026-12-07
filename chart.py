"""Buat grafik harga 1 gram -> docs/grafik.png"""
import csv, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

GRAM = sys.argv[1] if len(sys.argv) > 1 else "1"
d, j, b = [], [], []
with open("data/harga.csv") as f:
    for r in csv.DictReader(f):
        if r["gram"] == GRAM:
            d.append(r["tanggal"][5:]); j.append(int(r["jual"])); b.append(int(r["buyback"]) if r["buyback"] else None)
fig, ax = plt.subplots(figsize=(8, 4), dpi=130)
ax.plot(d, j, marker="o", color="#c8961e", label="Harga jual")
if any(b):
    ax.plot(d, b, marker="o", color="#1f8a7a", label="Buyback")
ax.set_title(f"Harga Emas Galeri24 - {GRAM} gram")
ax.yaxis.set_major_formatter(lambda v, _: f"{int(v/1000):,}rb".replace(",", "."))
ax.grid(alpha=.3); ax.legend()
plt.xticks(rotation=45); plt.tight_layout()
plt.savefig("docs/grafik.png")
print("grafik dibuat,", len(d), "titik")
