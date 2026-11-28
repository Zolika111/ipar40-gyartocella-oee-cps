import pandas as pd
import matplotlib.pyplot as plt

# Betöltjük a két mérési fájlt (ellenőrizd, hogy pontosan ez-e a nevük!)
df_base = pd.read_csv("meres_0_vesztes.csv")
df_loss = pd.read_csv("meres_20_vesztes.csv")

# Időtengely számítása másodpercben (0.5 s / minta)
df_base["time_s"] = df_base["seq_id"] * 0.5
df_loss["time_s"] = df_loss["seq_id"] * 0.5

# Általános stílusbeállítások (ACM sablonhoz: szürkeárnyalatban is olvasható)
plt.rcParams.update({
    "font.family": "serif",
    "font.size": 11,
    "axes.grid": True,
    "grid.linestyle": ":",
    "grid.alpha": 0.6
})

# --- 1. ÁBRA: OEE és résztevők alakulása a referenciafutás során ---
fig, ax = plt.subplots(figsize=(8, 4.2), dpi=300)
ax.plot(df_base["time_s"], df_base["availability_pct"], label="Rendelkezésre állás (A)", linestyle="--", linewidth=1.6, color="#1f77b4")
ax.plot(df_base["time_s"], df_base["performance_pct"], label="Teljesítmény (P)", linestyle="-.", linewidth=1.6, color="#2ca02c")
ax.plot(df_base["time_s"], df_base["quality_pct"], label="Minőség (Q)", linestyle=":", linewidth=1.8, color="#ff7f0e")
ax.plot(df_base["time_s"], df_base["oee_pct"], label="Teljes OEE mutató", linestyle="-", linewidth=2.3, color="#000000")

ax.set_title("OEE és részmutatóinak időbeli alakulása (zavarmentes referenciafutás)")
ax.set_xlabel("Szimulációs idő [s]")
ax.set_ylabel("Mutató értéke [%]")
ax.set_ylim(0, 108)
ax.legend(loc="lower right", frameon=True)
plt.tight_layout()
plt.savefig("abra_1_oee_referencia.png", dpi=300)
plt.close()

# --- 2. ÁBRA: Referencia vs. 20% csomagvesztés összehasonlítása ---
fig, ax = plt.subplots(figsize=(8, 4.2), dpi=300)
ax.plot(df_base["time_s"], df_base["oee_pct"], label="Referencia OEE (0% üzenetvesztés)", linestyle="-", linewidth=2.0, color="#000000")
ax.plot(df_loss["time_s"], df_loss["oee_pct"], label="Hibainjektált OEE (20% üzenetvesztés)", linestyle="--", marker="o", markevery=12, markersize=4, linewidth=1.8, color="#d62728")

ax.set_title("A csomagvesztés hatása a számított OEE-mutató időbeli lefutására")
ax.set_xlabel("Szimulációs idő [s]")
ax.set_ylabel("Számított OEE [%]")
ax.set_ylim(0, 108)
ax.legend(loc="lower right", frameon=True)
plt.tight_layout()
plt.savefig("abra_2_oee_osszehasonlitas.png", dpi=300)
plt.close()

# --- 3. ÁBRA: Kommunikációs késleltetés és elveszett üzenetek ---
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 5.5), dpi=300, sharex=True)

ax1.plot(df_base["time_s"], df_base["latency_ms"], label="Referencia késleltetés", linestyle="-", linewidth=1.3, color="#1f77b4")
ax1.plot(df_loss["time_s"], df_loss["latency_ms"], label="Hibainjektált késleltetés", linestyle="--", linewidth=1.3, color="#d62728")
ax1.set_ylabel("Késleltetés [ms]")
ax1.set_title("MQTT üzenetkésleltetés és kumulált üzenetvesztés alakulása")
ax1.legend(loc="upper right")

ax2.step(df_loss["time_s"], df_loss["lost_messages"], where="post", label="Kumulált elveszett üzenetek (20% veszteség)", linestyle="-", linewidth=2.0, color="#000000")
ax2.set_xlabel("Szimulációs idő [s]")
ax2.set_ylabel("Elveszett üzenetek [db]")
ax2.legend(loc="upper left")

plt.tight_layout()
plt.savefig("abra_3_halozati_metrikak.png", dpi=300)
plt.close()

print("Kész! Mindhárom grafikon elmentve PNG formátumban.")
