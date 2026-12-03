cat << 'EOF' > explore.py
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.signal import find_peaks, spectrogram

os.makedirs("figures", exist_ok=True)

# Read data
d = pd.read_csv("data/seismogram_A.csv")
t = d["time_s"].to_numpy()
Z = d["Z"].to_numpy()
N = d["N"].to_numpy()
E = d["E"].to_numpy()
fs = 1.0 / (t[1] - t[0])
N_samples = len(Z)

# --- STEP 1: Full record and first 60 seconds ---
fig, axes = plt.subplots(3, 1, figsize=(12, 7), sharex=True)
for ax, data, lbl, c in zip(axes, [Z*1000, N*1000, E*1000], ["Z", "N", "E"], ["tab:blue", "tab:green", "tab:orange"]):
    ax.plot(t, data, color=c, lw=0.6)
    ax.set_ylabel(f"{lbl} (mm/s)")
    ax.grid(True, alpha=0.3)
axes[0].set_title("Step 1a: Seismogram A (Full Record)")
axes[-1].set_xlabel("Time (s)")
plt.tight_layout()
plt.savefig("figures/step1_full.png", dpi=150)
plt.close()

m60 = t <= 60
fig, axes = plt.subplots(3, 1, figsize=(12, 7), sharex=True)
for ax, data, lbl, c in zip(axes, [Z*1000, N*1000, E*1000], ["Z", "N", "E"], ["tab:blue", "tab:green", "tab:orange"]):
    ax.plot(t[m60], data[m60], color=c, lw=0.8)
    ax.set_ylabel(f"{lbl} (mm/s)")
    ax.grid(True, alpha=0.3)
axes[0].set_title("Step 1b: First 60s (Background Noise)")
axes[-1].set_xlabel("Time (s)")
plt.tight_layout()
plt.savefig("figures/step1_zoom60s.png", dpi=150)
plt.close()

# --- STEP 2: FFT Spectrum ---
X = np.fft.fft(Z)
freqs = np.fft.fftfreq(N_samples, d=1/fs)
amp = np.abs(X) / N_samples * 2

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 6))
ax1.plot(amp, lw=0.6)
ax1.set_title("Step 2a: FFT Amplitude vs Array Index")
ax1.set_xlabel("Index")
ax1.set_ylabel("Amplitude")
ax2.plot(freqs, amp, lw=0.6)
ax2.set_title("Step 2a: FFT Amplitude vs Frequency (Hz)")
ax2.set_xlabel("Frequency (Hz)")
ax2.set_ylabel("Amplitude")
plt.tight_layout()
plt.savefig("figures/step2a_fft.png", dpi=150)
plt.close()

Z_q = Z[m60]
freqs_q = np.fft.fftfreq(len(Z_q), d=1/fs)
amp_q = np.abs(np.fft.fft(Z_q)) / len(Z_q) * 2

plt.figure(figsize=(10, 5))
plt.loglog(freqs[freqs > 0], amp[freqs > 0], label="Full record", alpha=0.8)
plt.loglog(freqs_q[freqs_q > 0], amp_q[freqs_q > 0], label="First 60s (quiet)", alpha=0.8)
plt.xlabel("Frequency (Hz)")
plt.ylabel("Amplitude")
plt.title("Step 2b: Log-Log Spectrum (Quiet vs Earthquake)")
plt.legend()
plt.grid(True, which="both", alpha=0.3)
plt.tight_layout()
plt.savefig("figures/step2b_loglog.png", dpi=150)
plt.close()

# --- STEP 3: Band-Pass Filter ---
assert np.allclose(np.fft.ifft(np.fft.fft(Z)).real, Z), "IFFT check failed!"

def bandpass(x, fs, a, b):
    X_sig = np.fft.fft(x)
    f = np.fft.fftfreq(len(x), d=1/fs)
    X_sig[(np.abs(f) < a) | (np.abs(f) > b)] = 0
    return np.fft.ifft(X_sig).real

Z_clean = bandpass(Z, fs, 0.5, 10)
N_clean = bandpass(N, fs, 0.5, 10)
E_clean = bandpass(E, fs, 0.5, 10)

plt.figure(figsize=(12, 4))
plt.plot(t, (Z - Z_clean)*1000, lw=0.6, color="gray")
plt.title("Step 3c: Removed Noise (Z - Z_clean)")
plt.xlabel("Time (s)")
plt.ylabel("Velocity (mm/s)")
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("figures/step3c_removed_noise.png", dpi=150)
plt.close()

# --- STEP 4: Envelope ---
def get_envelope(x, win_s, fs):
    w = int(round(win_s * fs))
    return np.convolve(np.abs(x), np.ones(w)/w, mode="same")

env_Z = get_envelope(Z_clean, 0.5, fs)
H_clean = np.sqrt(N_clean**2 + E_clean**2)
env_H = get_envelope(H_clean, 0.5, fs)

plt.figure(figsize=(12, 5))
plt.plot(t, get_envelope(Z_clean, 0.05, fs)*1000, label="0.05 s window (too noisy)", alpha=0.6, lw=0.7)
plt.plot(t, env_Z*1000, label="0.5 s window (optimal)", lw=1.5)
plt.plot(t, get_envelope(Z_clean, 5.0, fs)*1000, label="5.0 s window (too smooth)", lw=1.5)
plt.title("Step 4: Effect of Window Size on Z Envelope")
plt.xlabel("Time (s)")
plt.ylabel("Envelope (mm/s)")
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("figures/step4_envelopes.png", dpi=150)
plt.close()

# --- STEP 5 & 6: P and S Arrivals, Distance R ---
idx_P = np.argmax(env_Z > 0.05 * np.max(env_Z))
t_P = t[idx_P]

start_S_idx = int((t_P + 2.0) * fs)
idx_S = start_S_idx + np.argmax(env_H[start_S_idx:] > 0.10 * np.max(env_H))
t_S = t[idx_S]

peaks, _ = find_peaks(env_H, height=0.5 * np.max(env_H))
t_max_H = t[peaks[np.argmax(env_H[peaks])]]

fig, axes = plt.subplots(3, 1, figsize=(12, 7), sharex=True)
for ax, data, lbl in zip(axes, [Z_clean*1000, N_clean*1000, E_clean*1000], ["Z_clean", "N_clean", "E_clean"]):
    ax.plot(t, data, lw=0.6)
    ax.axvline(t_P, color="red", linestyle="--", label=f"t_P = {t_P:.2f}s")
    ax.axvline(t_S, color="black", linestyle="--", label=f"t_S = {t_S:.2f}s")
    ax.axvline(t_max_H, color="purple", linestyle=":", label=f"Peak H = {t_max_H:.2f}s")
    ax.set_ylabel(f"{lbl} (mm/s)")
    ax.legend(loc="upper right")
    ax.grid(True, alpha=0.3)
axes[0].set_title("Step 5: P-wave, S-wave Arrivals and Peak Motion")
axes[-1].set_xlabel("Time (s)")
plt.tight_layout()
plt.savefig("figures/step5_arrivals.png", dpi=150)
plt.close()

v_P, v_S = 6.2, 3.6
R = (t_S - t_P) / (1/v_S - 1/v_P)
dR = 1.0 / (1/v_S - 1/v_P)
t_0 = t_P - R / v_P

# --- STEP 7: Spectrogram ---
f_sp, ts_sp, S_sp = spectrogram(Z, fs=fs, nperseg=256)
plt.figure(figsize=(12, 5))
plt.pcolormesh(ts_sp, f_sp, 10 * np.log10(S_sp + 1e-20), shading="gouraud")
plt.ylim(0, 10)
plt.colorbar(label="Power/Frequency (dB/Hz)")
plt.title("Step 7: Spectrogram of Raw Z Channel (0-10 Hz)")
plt.xlabel("Time (s)")
plt.ylabel("Frequency (Hz)")
plt.tight_layout()
plt.savefig("figures/step7_spectrogram.png", dpi=150)
plt.close()

# --- STEP 8: Magnitude ---
PGV = np.max(np.sqrt(N**2 + E**2)) * 100
M = (np.log10(PGV) + np.log10(R) + 1.0) / 0.55

print(f"t_P = {t_P:.2f} s | t_S = {t_S:.2f} s | Peak H = {t_max_H:.2f} s")
print(f"Distance R = {R:.2f} km (+/- {dR:.2f} km for 1s error) | Origin time t_0 = {t_0:.2f} s")
print(f"PGV = {PGV:.4f} cm/s | Magnitude M = {M:.2f}")
EOF