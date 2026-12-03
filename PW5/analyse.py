import os
import numpy as np
import pandas as pd

def bandpass(x, fs, a=0.5, b=10.0):
    X_sig = np.fft.fft(x)
    f = np.fft.fftfreq(len(x), d=1/fs)
    X_sig[(np.abs(f) < a) | (np.abs(f) > b)] = 0
    return np.fft.ifft(X_sig).real

def get_envelope(x, win_s, fs):
    w = int(round(win_s * fs))
    return np.convolve(np.abs(x), np.ones(w)/w, mode="same")

def analyse(csv_file):
    d = pd.read_csv(csv_file)
    t = d["time_s"].to_numpy()
    Z = d["Z"].to_numpy()
    N = d["N"].to_numpy()
    E = d["E"].to_numpy()
    fs = 1.0 / (t[1] - t[0])

    # 1. Band-pass filter (0.5 - 10 Hz)
    Z_clean = bandpass(Z, fs, 0.5, 10.0)
    N_clean = bandpass(N, fs, 0.5, 10.0)
    E_clean = bandpass(E, fs, 0.5, 10.0)

    # 2. Envelope (0.5 s window)
    env_Z = get_envelope(Z_clean, 0.5, fs)
    H_clean = np.sqrt(N_clean**2 + E_clean**2)
    env_H = get_envelope(H_clean, 0.5, fs)

    # 3. P and S wave arrival times
    idx_P = np.argmax(env_Z > 0.05 * np.max(env_Z))
    t_P = float(t[idx_P])

    start_S_idx = int((t_P + 2.0) * fs)
    idx_S = start_S_idx + np.argmax(env_H[start_S_idx:] > 0.10 * np.max(env_H))
    t_S = float(t[idx_S])

    # 4. Distance R (km)
    v_P, v_S = 6.2, 3.6
    R = (t_S - t_P) / (1.0 / v_S - 1.0 / v_P)

    # 5. PGV (cm/s) and Magnitude M (from raw N and E)
    PGV = float(np.max(np.sqrt(N**2 + E**2)) * 100.0)
    M = (np.log10(PGV) + np.log10(R) + 1.0) / 0.55

    return {
        "event": os.path.basename(csv_file),
        "tp_s": round(t_P, 2),
        "ts_s": round(t_S, 2),
        "R_km": round(R, 2),
        "PGV_cm_s": round(PGV, 4),
        "M": round(M, 2)
    }

if __name__ == "__main__":
    os.makedirs("results", exist_ok=True)
    files = ["data/seismogram_A.csv", "data/seismogram_B.csv"]
    results = [analyse(f) for f in files]
    df_res = pd.DataFrame(results)
    df_res.to_csv("results/events.csv", index=False)
    print(df_res.to_string(index=False))