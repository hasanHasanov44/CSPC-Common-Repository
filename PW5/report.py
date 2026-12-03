import pandas as pd

df = pd.read_csv("results/events.csv")

closer = df.loc[df["R_km"].idxmin()]
stronger = df.loc[df["M"].idxmax()]

lines = ["=== EARTHQUAKE ANALISIS REPORT ===\n"]
for _, row in df.iterrows():
    lines.append(
        f"Record: {row['event']}\n"
        f"  P-wave arrival (tp): {row['tp_s']} s\n"
        f"  S-wave arrival (ts): {row['ts_s']} s\n"
        f"  Distance (R):        {row['R_km']} km\n"
        f"  Peak Ground Vel:     {row['PGV_cm_s']} cm/s\n"
        f"  Magnitude (M):       {row['M']}\n"
    )

lines.append("--- SUMMARY ---")
lines.append(f"Closer earthquake:   {closer['event']} ({closer['R_km']} km away)")
lines.append(f"Stronger earthquake: {stronger['event']} (Magnitude M = {stronger['M']})")

report_text = "\n".join(lines)
with open("results/report.txt", "w") as f:
    f.write(report_text + "\n")

print(report_text)