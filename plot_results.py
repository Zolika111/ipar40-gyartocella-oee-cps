import pandas as pd
import matplotlib.pyplot as plt

files = {
    "alap": "meres_600s_alap.csv",
    "beav": "meres_600s_beavatkozas.csv",
    "loss10": "meres_600s_10vesztes_fix.csv",
    "loss20": "meres_600s_20vesztes_fix.csv",
    "loss30": "meres_600s_30vesztes_fix.csv",
    "dyn20": "meres_600s_20vesztes_dinamikus.csv",
    "comb10": "meres_600s_10vesztes_beavatkozas_dinamikus.csv"
}

dfs = {}
for k, fname in files.items():
    df = pd.read_csv(fname)
    df = df.drop_duplicates(subset=["seq_id"], keep="first").sort_values("seq_id").reset_index(drop=True)
    df["time_s"] = df["seq_id"] * 0.5
    df["real_lost"] = df["seq_id"] - (df.index + 1)
    dfs[k] = df

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 10.5,
    "axes.grid": True,
    "grid.linestyle": ":",
    "grid.alpha": 0.6
})

fig, ax = plt.subplots(figsize=(8.2, 4.2), dpi=300)
d = dfs["alap"]
a_end = f"{d['availability_pct'].iloc[-1]:.2f}".replace(".", ",")
p_end = f"{d['performance_pct'].iloc[-1]:.2f}".replace(".", ",")
q_end = f"{d['quality_pct'].iloc[-1]:.2f}".replace(".", ",")
oee_end = f"{d['oee_pct'].iloc[-1]:.2f}".replace(".", ",")

ax.plot(d["time_s"], d["availability_pct"], label=f"Rendelkezésre állás (A: {a_end}%)", linestyle="--", linewidth=1.5, color="#1f77b4")
ax.plot(d["time_s"], d["performance_pct"], label=f"Teljesítmény (P: {p_end}%)", linestyle="-.", linewidth=1.5, color="#2ca02c")
ax.plot(d["time_s"], d["quality_pct"], label=f"Minőség (Q: {q_end}%)", linestyle=":", linewidth=1.7, color="#ff7f0e")
ax.plot(d["time_s"], d["oee_pct"], label=f"Teljes OEE mutató ({oee_end}%)", linestyle="-", linewidth=2.2, color="#000000")
ax.set_title("OEE és részmutatóinak alakulása 600 s-os (10 perces) alapfutás során")
ax.set_xlabel("Szimulációs idő [s]")
ax.set_ylabel("Mutató értéke [%]")
ax.set_ylim(40, 105)
ax.legend(loc="lower right")
plt.tight_layout()
plt.savefig("abra_1_oee_referencia.png", dpi=300)
plt.close()

fig, ax = plt.subplots(figsize=(8.2, 4.2), dpi=300)
oee_beav = f"{dfs['beav']['oee_pct'].iloc[-1]:.2f}".replace(".", ",")
cmd_beav = int(dfs["beav"]["commands_sent"].iloc[-1])
oee_comb = f"{dfs['comb10']['oee_pct'].iloc[-1]:.2f}".replace(".", ",")

ax.plot(dfs["alap"]["time_s"], dfs["alap"]["oee_pct"], label=f"Alapfutás beavatkozás nélkül (OEE: {oee_end}%)", linestyle="-", linewidth=1.9, color="#000000")
ax.plot(dfs["beav"]["time_s"], dfs["beav"]["oee_pct"], label=f"Aktív MQTT beavatkozás ({cmd_beav} parancs, OEE: {oee_beav}%)", linestyle="--", linewidth=1.9, color="#2ca02c")
ax.plot(dfs["comb10"]["time_s"], dfs["comb10"]["oee_pct"], label=f"10% veszteség + Beavatkozás + Dinamikus dt (OEE: {oee_comb}%)", linestyle="-.", linewidth=1.8, color="#1f77b4")
ax.set_title("A zárt hurkú MQTT beavatkozás (RESET_FAULT) hatása az OEE-mutatóra")
ax.set_xlabel("Szimulációs idő [s]")
ax.set_ylabel("Számított OEE [%]")
ax.set_ylim(60, 102)
ax.legend(loc="lower right")
plt.tight_layout()
plt.savefig("abra_2_beavatkozas_hatasa.png", dpi=300)
plt.close()

fig, ax = plt.subplots(figsize=(8.2, 4.2), dpi=300)
a10 = f"{dfs['loss10']['availability_pct'].iloc[-1]:.2f}".replace(".", ",")
a20 = f"{dfs['loss20']['availability_pct'].iloc[-1]:.2f}".replace(".", ",")
a30 = f"{dfs['loss30']['availability_pct'].iloc[-1]:.2f}".replace(".", ",")
adyn = f"{dfs['dyn20']['availability_pct'].iloc[-1]:.2f}".replace(".", ",")

ax.plot(dfs["alap"]["time_s"], dfs["alap"]["availability_pct"], label=f"Alapfutás (0% veszteség: {a_end}%)", linestyle="-", linewidth=2.0, color="#000000")
ax.plot(dfs["loss10"]["time_s"], dfs["loss10"]["availability_pct"], label=f"Fix dt (10% veszteség: {a10}%)", linestyle=":", linewidth=1.5, color="#ff7f0e")
ax.plot(dfs["loss20"]["time_s"], dfs["loss20"]["availability_pct"], label=f"Fix dt (20% veszteség: {a20}%)", linestyle="--", linewidth=1.5, color="#d62728")
ax.plot(dfs["loss30"]["time_s"], dfs["loss30"]["availability_pct"], label=f"Fix dt (30% veszteség: {a30}%)", linestyle="-.", linewidth=1.5, color="#9467bd")
ax.plot(dfs["dyn20"]["time_s"], dfs["dyn20"]["availability_pct"], label=f"Dinamikus dt (20% veszteség: {adyn}%)", linestyle="-", marker="o", markevery=60, markersize=4, linewidth=1.8, color="#2ca02c")
ax.set_title("Csomagvesztési érzékenységvizsgálat és a dinamikus időintegrálás hatása")
ax.set_xlabel("Szimulációs idő [s]")
ax.set_ylabel("Rendelkezésre állás (A) [%]")
ax.set_ylim(70, 102)
ax.legend(loc="lower left", fontsize=8.5)
plt.tight_layout()
plt.savefig("abra_3_erzekenyseg_es_kompenzacio.png", dpi=300)
plt.close()

fig, ax = plt.subplots(figsize=(8.2, 3.8), dpi=300)
l10 = int(dfs["loss10"]["real_lost"].iloc[-1])
l20 = int(dfs["loss20"]["real_lost"].iloc[-1])
l30 = int(dfs["loss30"]["real_lost"].iloc[-1])
ax.step(dfs["loss10"]["time_s"], dfs["loss10"]["real_lost"], where="post", label=f"10% veszteség ({l10} elveszett csomag)", linestyle=":", linewidth=1.8, color="#ff7f0e")
ax.step(dfs["loss20"]["time_s"], dfs["loss20"]["real_lost"], where="post", label=f"20% veszteség ({l20} elveszett csomag)", linestyle="--", linewidth=1.8, color="#d62728")
ax.step(dfs["loss30"]["time_s"], dfs["loss30"]["real_lost"], where="post", label=f"30% veszteség ({l30} elveszett csomag)", linestyle="-", linewidth=2.0, color="#000000")
ax.set_title("Kumulált elveszett MQTT telemetriai üzenetek alakulása a 600 s-os futások során")
ax.set_xlabel("Szimulációs idő [s]")
ax.set_ylabel("Elveszett üzenetek [db]")
ax.legend(loc="upper left")
plt.tight_layout()
plt.savefig("abra_4_uzenetvesztes.png", dpi=300)
plt.close()

print("\n--- PONTOS ÖSSZESÍTÉS A DOKUMENTUMHOZ ---")
for k, df in dfs.items():
    last = df.iloc[-1]
    print(f"{k:8s} | Minta: {len(df):4d} | Elveszett: {int(last['real_lost']):3d} | "
          f"A: {last['availability_pct']:5.2f}% | P: {last['performance_pct']:6.2f}% | "
          f"Q: {last['quality_pct']:5.2f}% | OEE: {last['oee_pct']:5.2f}% | Parancs: {int(last['commands_sent'])}")
