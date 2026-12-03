# Practical Work 5 — Signal Processing: Where Was the Earthquake, and How Strong?

## Overview
In this lab, three-component broadband seismic recordings (`Z`, `N`, `E` sampled at $f_s = 100\text{ Hz}$) are processed using Fast Fourier Transform (FFT), frequency-domain filtering, signal envelopes, and spectrograms to determine P- and S-wave arrival times, hypocentral distance, and local magnitude. The entire analysis pipeline is automated using **Snakemake**.

---

## Step 1: Looking at the Record
![Full Record](figures/step1_full.png)
![First 60s](figures/step1_zoom60s.png)

* **Channel Comparison:** The first, weaker arrival (**P-wave**) appears most clearly on the vertical **`Z`** channel because compressional waves arrive steeply at the surface, producing predominantly vertical ground motion. The later, stronger shaking (**S-wave**) has its largest amplitude on the horizontal **`N`** and **`E`** channels because shear waves oscillate perpendicular to the direction of propagation.
* **Background Noise (First 60 s):** Zooming into the first 60 seconds reveals that the station is never completely still. Continuous low-amplitude oscillations (~0.05–0.1 mm/s) are present before the earthquake arrives, representing ambient seismic background noise.

---

## Step 2: Frequency Spectrum (FFT)
![FFT Index vs Frequency](figures/step2a_fft.png)
![Log-Log Spectrum](figures/step2b_loglog.png)

* **What `fftfreq` adds & Symmetry:** `np.fft.fftfreq` maps each array index to its physical frequency in Hertz ($\text{Hz}$), placing positive frequencies in the first half and negative frequencies in the second half. The spectrum is mirrored around $0\text{ Hz}$ because the input time series is purely real-valued, meaning negative frequency components are the complex conjugates of the positive ones ($X(-f) = X^*(f)$), yielding identical magnitudes.
* **Microseism vs. Earthquake Energy:** In the quiet first 60 seconds, background noise peaks strongly around **0.1–0.3 Hz**. This is the global **microseism**, generated continuously by ocean waves interacting with coastlines. In contrast, the earthquake adds the bulk of its energy in the **0.5–10 Hz** frequency band.

---

## Step 3: Inverse Transform and Manual Band-Pass Filter
![Removed Noise](figures/step3c_removed_noise.png)

* **Why Frequency Filtering Relies on `ifft(fft(Z)) == Z`:** Checking `np.allclose(np.fft.ifft(np.fft.fft(Z)).real, Z)` confirms that transforming to the frequency domain and back is lossless and reversible. Therefore, zeroing out unwanted frequency bins before applying `ifft` cleanly removes noise without distorting the remaining signal components.
* **Justification for $a = 0.5\text{ Hz}$ and $b = 10\text{ Hz}$:** Based on Step 2b, the low-frequency cut-off $a = 0.5\text{ Hz}$ removes the strong ocean microseism peak (0.1–0.3 Hz), while the high-frequency cut-off $b = 10\text{ Hz}$ eliminates high-frequency instrumental and cultural noise above the earthquake's main energy band.
* **What Was Removed (`Z - Z_clean`):** Plotting the difference isolates the slow, continuous, long-period oscillations of the ocean microseism that persist throughout the entire recording.

---

## Step 4: The Envelope
![Envelopes](figures/step4_envelopes.png)

* **Effect of Window Size:**
  * **Too short ($0.05\text{ s}$):** The envelope retains individual wave cycles and high-frequency spikes, making it too jagged to reliably pick a single onset threshold.
  * **Optimal ($0.5\text{ s}$):** Smooths out individual oscillations while preserving the sharp onset of wave arrivals.
  * **Too long ($5.0\text{ s}$):** Over-smooths the signal and smears energy backward in time, causing the envelope to cross the threshold artificially early and biasing arrival times.

---

## Step 5: Arrival Times ($t_P$ and $t_S$)
![Arrival Times](figures/step5_arrivals.png)

* **Arrival vs. Peak Time:** For `seismogram_A.csv`, the P-wave arrives at $t_P = 108.42\text{ s}$ and the S-wave arrives at $t_S = 144.08\text{ s}$, whereas the peak horizontal envelope occurs much later at $t_{\text{peak}} = 152.03\text{ s}$.
* **Why Peak Time Gives the Wrong Distance:** An earthquake rupture releases energy over several seconds, and scattered waves build up after the initial wavefront arrives. Using the peak amplitude time instead of the onset time adds this buildup delay to $t_S - t_P$, severely overestimating the distance to the source.

---

## Step 6: Distance and Origin Time
Using $v_P = 6.2\text{ km/s}$ and $v_S = 3.6\text{ km/s}$:
* **Distance ($R$):** $R = \frac{144.08 - 108.42}{\frac{1}{3.6} - \frac{1}{6.2}} = 306.13\text{ km}$
* **Uncertainty:** A $\pm 1\text{ s}$ uncertainty in $t_S$ changes the estimated distance by $\Delta R = \frac{1}{\frac{1}{3.6} - \frac{1}{6.2}} \approx \pm 8.58\text{ km}$.
* **Origin Time ($t_0$):** $t_0 = t_P - \frac{R}{v_P} = 108.42 - \frac{306.13}{6.2} = 59.04\text{ s}$ after the start of the recording.

---

## Step 7: The Spectrogram
![Spectrogram](figures/step7_spectrogram.png)

* **Wave Identification & Frequencies:** The **P-wave** arrives first (~108 s) containing the **highest frequencies** (up to 8–10 Hz). The **S-wave** arrives second (~144 s) with intermediate frequencies (1–6 Hz), followed by slower, high-amplitude **surface waves** arriving after ~160 s with the **lowest frequencies** (< 1–2 Hz).
* **Advantage Over Step 2 Spectrum:** A single FFT of the entire record shows *which* frequencies are present overall, but loses all timing information. The spectrogram reveals how the frequency content evolves over time, clearly separating different seismic phases.

---

## Step 8: Earthquake Magnitude
* **Why $\log_{10} R$ is Included:** Seismic wave amplitudes decay with distance due to geometric spreading and attenuation. Including $\log_{10} R$ corrects for this distance decay; without it, an identical earthquake recorded twice as far away would yield a smaller PGV and be underestimated by $\frac{\log_{10}(2)}{0.55} \approx 0.55$ magnitude units.
* **Scaling for $+1$ Magnitude Unit:** Increasing $M$ by $1.0$ increases $\log_{10}(\text{PGV})$ by $0.55$ at the same distance, meaning the Peak Ground Velocity is $10^{0.55} \approx 3.55$ times larger.

---

## Step 9: Comparison of Both Earthquakes

| Record | $t_P$ (s) | $t_S$ (s) | Distance $R$ (km) | PGV (cm/s) | Magnitude $M$ |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`seismogram_A.csv`** | 108.42 | 144.08 | 306.13 | 1.5105 | **6.66** |
| **`seismogram_B.csv`** | 84.25 | 102.43 | **156.07** | 0.5711 | 5.36 |

* **Closer earthquake:** `seismogram_B.csv` ($156.07\text{ km}$ vs. $306.13\text{ km}$).
* **Stronger earthquake:** `seismogram_A.csv` ($M = 6.66$ vs. $M = 5.36$).

---

## Step 10: Snakemake Automation Observations
* **(a) Clean run (`rm -rf results/ && snakemake --cores 1`):** Snakemake runs all 3 rules (`analyse` $\rightarrow$ `report` $\rightarrow$ `all`) to generate `results/events.csv` and `results/report.txt`.
* **(b) Immediate re-run:** Snakemake outputs `Nothing to be done (all requested files are present and up to date)` because all target files exist and none of their input dependencies have been modified.
* **(c) Modifying only `report.py`:** Snakemake re-runs only `report` and `all`, skipping `analyse` since `results/events.csv` and its inputs (`analyse.py` and the CSV data) did not change.
* **(d) Modifying cut-off `b` in `analyse.py`:** Snakemake re-runs `analyse` first, and because `results/events.csv` is updated, it automatically cascades and re-runs `report` and `all` as well. This selective re-execution ensures reproducibility while avoiding wasted computation on unchanged upstream steps.