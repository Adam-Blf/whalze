import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []

def md(t): cells.append(nbf.v4.new_markdown_cell(t))
def code(t): cells.append(nbf.v4.new_code_cell(t))

md("# Sperm Whale Click Detection (Practical Exam Part A)\n\nDetect, extract and analyse sperm whale clicks from hydrophone recordings (HYDRO7.wav, HYDRO8.wav).")

code("""import os, sys
sys.path.insert(0, os.getcwd())
import numpy as np
import matplotlib.pyplot as plt
from sperm_whale import *
%matplotlib inline""")

md("## Class 1 - Setup environment and load audio")
code("""files = ['HYDRO7.wav', 'HYDRO8.wav']
signals, fs_map = load_audio(files)
for name, sig in signals.items():
    print(name, 'fs=', fs_map[name], 'samples=', len(sig), 'duration=', round(len(sig)/fs_map[name],1),'s')""")

code("""# 5.1 Raw waveform (not normalised)
for name, sig in signals.items():
    plot_raw_waveform(sig, fs_map[name], title=f'Raw waveform - {name}')""")

code("""# Filter comparison (raw vs high-pass 5 kHz)
for name, sig in signals.items():
    filter_comparison(sig, fs_map[name])""")

md("## Class 2 - Detect clicks, filter echoes, select top 5")
code("""results = {}
for name, sig in signals.items():
    fs = fs_map[name]
    r = detect_clicks(sig, fs, threshold=0.35, min_interval_ms=20.0, window_ms=5.0, use_filter=True)
    top = select_top_clicks(r, n=5)
    results[name] = (r, top)
    print(name, 'clicks=', len(r['cleaned_peaks']), 'echoes=', len(r['echo_peaks']))
    plot_classified(r)
    plot_top_clicks(r, top)""")

code("""# Adaptive thresholding
for name, sig in signals.items():
    fs = fs_map[name]
    r = results[name][0]
    thr = adaptive_threshold(sig, fs)
    t = np.arange(len(sig))/fs
    fig, ax = plt.subplots(figsize=(12,3))
    ax.plot(t, r['norm'], lw=0.5, color='grey', label='signal')
    ax.plot(t, thr, color='red', lw=1, label='adaptive thr')
    ax.set_title(f'Adaptive threshold - {name}'); ax.legend(loc='upper right', fontsize=8)
    plt.show()""")

md("## Class 3 - Analyse best clicks (time, FFT, spectrogram) and compare hydrophones")
code("""for name, (r, top) in results.items():
    print('===', name, '===')
    plot_click_analysis(top, fs_map[name])""")

code("""# Cross-correlation between hydrophones
names = list(results.keys())
r1, top1 = results[names[0]]; r2, top2 = results[names[1]]
fs1 = fs_map[names[0]]
pairs = []
for w1 in top1['windows']:
    best=None
    for w2 in top2['windows']:
        _,_,mv,lag = cross_correlation_clicks(w1, w2, fs1)
        if best is None or abs(mv)>abs(best[0]): best=(mv,lag)
    pairs.append(best)
for i,(mv,lag) in enumerate(pairs):
    print(f'top click {i+1}: max_corr={mv:.4f} lag_ms={lag:.3f}')""")

code("""# TDOA
tdoa = tdoa_localise(top1['windows'], top2['windows'], fs1)
print('TDOA (lag_ms, dist_diff_m):')
print(tdoa)""")

md("## Class 4 - Clustering and ML classification")
code("""for name, (r, top) in results.items():
    labels, X = cluster_clicks(r, k=3)
    fig, ax = plt.subplots(figsize=(6,4))
    ax.scatter(r['click_times'], r['click_amps'], c=labels, cmap='tab10', s=20)
    ax.set_xlabel('Time (s)'); ax.set_ylabel('Amplitude')
    ax.set_title(f'Click clusters (KMeans) - {name}')
    plt.show()
    clf, report = classify_clicks(r)
    if report is not None:
        print('--- classification', name, '---')
        print(report)
    else:
        print(name, ': not enough samples for classification')""")

md("## Summary")
code("""for name, (r, top) in results.items():
    print(f"{name}: fs={r['fs']} clicks={len(r['cleaned_peaks'])} echoes={len(r['echo_peaks'])} top5={[round(float(x),3) for x in top['times']]}")""")

nb.cells = cells
with open('analysis.ipynb','w') as f:
    nbf.write(nb, f)
print('notebook written')
