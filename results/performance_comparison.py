import matplotlib.pyplot as plt
import numpy as np

queries = [
    "U1\nProsek golova\npo timu",
    "U2\nNajgolovima\nsezona po ligi",
    "U3\nWin/loss\nratio",
    "U4\nUticaj stila\nigre",
    "U5\nDomace\npobede",
]

v1_times = [564.80, 227.37, 1439.58, 7491.59, 5893.74]
v2_times = [454.27, 110.57,  737.31,  231.03,  158.76]

x = np.arange(len(queries))
width = 0.35

fig, axes = plt.subplots(1, 2, figsize=(16, 6))
fig.suptitle("Analiza performansi upita — Sportski analitičar", fontsize=14, fontweight="bold")

# Graf 1: Poredjenje v1 vs v2
ax1 = axes[0]
bars1 = ax1.bar(x - width/2, v1_times, width, label="v1 (bez optimizacije)", color="#e74c3c", alpha=0.85)
bars2 = ax1.bar(x + width/2, v2_times, width, label="v2 (sa optimizacijom)", color="#2ecc71", alpha=0.85)

ax1.set_xlabel("Upit")
ax1.set_ylabel("Vreme izvršavanja (ms)")
ax1.set_title("Vreme izvršavanja: v1 vs v2")
ax1.set_xticks(x)
ax1.set_xticklabels(queries, fontsize=8)
ax1.legend()
ax1.grid(axis="y", alpha=0.3)

for bar in bars1:
    h = bar.get_height()
    ax1.annotate(f"{h:.0f}ms", xy=(bar.get_x() + bar.get_width()/2, h),
                 xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=7)
for bar in bars2:
    h = bar.get_height()
    ax1.annotate(f"{h:.0f}ms", xy=(bar.get_x() + bar.get_width()/2, h),
                 xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=7)

# Graf 2: Ubrzanje (speedup)
ax2 = axes[1]
speedups = [v1/v2 for v1, v2 in zip(v1_times, v2_times)]
colors = ["#3498db" if s < 5 else "#e67e22" if s < 20 else "#e74c3c" for s in speedups]
bars3 = ax2.bar(x, speedups, color=colors, alpha=0.85)

ax2.set_xlabel("Upit")
ax2.set_ylabel("Ubrzanje (x puta)")
ax2.set_title("Faktor ubrzanja (v1 / v2)")
ax2.set_xticks(x)
ax2.set_xticklabels(queries, fontsize=8)
ax2.axhline(y=1, color="gray", linestyle="--", alpha=0.5)
ax2.grid(axis="y", alpha=0.3)

for bar, s in zip(bars3, speedups):
    ax2.annotate(f"{s:.1f}x", xy=(bar.get_x() + bar.get_width()/2, bar.get_height()),
                 xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                 fontsize=9, fontweight="bold")

plt.tight_layout()
plt.savefig("performance_comparison.png", dpi=150, bbox_inches="tight")
print("Grafik sacuvan: performance_comparison.png")

print("\n" + "="*60)
print("UPOREDNA ANALIZA PERFORMANSI")
print("="*60)
print(f"{'Upit':<35} {'v1 (ms)':>10} {'v2 (ms)':>10} {'Ubrzanje':>10}")
print("-"*60)
labels = [
    "U1 - Prosek golova po timu",
    "U2 - Najgolovima sezona po ligi",
    "U3 - Win/loss ratio",
    "U4 - Uticaj stila igre",
    "U5 - Domace pobede",
]
for label, v1, v2, s in zip(labels, v1_times, v2_times, speedups):
    print(f"{label:<35} {v1:>10.1f} {v2:>10.1f} {s:>9.1f}x")
print("-"*60)
total_v1 = sum(v1_times)
total_v2 = sum(v2_times)
print(f"{'UKUPNO':<35} {total_v1:>10.1f} {total_v2:>10.1f} {total_v1/total_v2:>9.1f}x")

plt.show()
