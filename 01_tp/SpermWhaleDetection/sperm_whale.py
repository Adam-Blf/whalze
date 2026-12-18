"""Sperm-whale click detection from hydrophone recordings.

This module implements the practical exam (Part A): load WAV recordings,
detect and classify sperm-whale clicks, filter echoes, analyse them in
time and frequency, compare hydrophones by cross-correlation, estimate
time-difference-of-arrival (TDOA) and cluster/classify clicks.

Typical usage::

    from sperm_whale import run_pipeline
    run_pipeline(["HYDRO7.wav", "HYDRO8.wav"], out_dir="outputs")
"""

from __future__ import annotations

import os
from typing import Dict, List, Tuple, Optional

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.io import wavfile
from scipy.signal import (
    find_peaks,
    correlate,
    spectrogram,
    windows,
    butter,
    filtfilt,
)
from scipy.fft import rfft, rfftfreq
from scipy.ndimage import uniform_filter1d
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

__version__ = "1.0.0"

# ---------------------------------------------------------------------------
# Audio I/O
# ---------------------------------------------------------------------------

def load_audio(
    files: List[str],
    channel_mode: str = "average",
) -> Tuple[Dict[str, np.ndarray], Dict[str, int]]:
    """Load one or more WAV files into memory.

    Multi-channel recordings are reduced to a single channel either by
    averaging (default, matches the exam specification) or by keeping the
    first channel.

    Args:
        files: List of paths to WAV files.
        channel_mode: ``"average"`` (default) or ``"first"``.

    Returns:
        A tuple ``(signals, sampling_rates)`` where ``signals`` maps the
        file basename to a 1-D float array and ``sampling_rates`` maps the
        basename to its sampling frequency in Hz.
    """
    signals: Dict[str, np.ndarray] = {}
    sampling_rates: Dict[str, int] = {}

    for path in files:
        fs, data = wavfile.read(path)
        data = np.asarray(data)

        if data.ndim > 1:
            if channel_mode == "first":
                signal = data[:, 0]
            else:
                signal = data.mean(axis=1)
        else:
            signal = data

        signals[os.path.basename(path)] = signal.astype(float)
        sampling_rates[os.path.basename(path)] = int(fs)

    return signals, sampling_rates


def highpass_filter(
    signal: np.ndarray,
    fs: int,
    cutoff: float = 5000.0,
    order: int = 4,
) -> np.ndarray:
    """Apply a Butterworth high-pass filter (default cut-off 5 kHz)."""
    nyquist = fs / 2.0
    normalised_cutoff = cutoff / nyquist
    b, a = butter(order, normalised_cutoff, btype="high")
    return filtfilt(b, a, np.asarray(signal, dtype=float))


def adaptive_threshold(
    signal: np.ndarray,
    fs: int,
    base: float = 0.35,
    window_s: float = 1.0,
) -> np.ndarray:
    """Compute a time-varying detection threshold from the local RMS."""
    sig = np.asarray(signal, dtype=float)
    peak = np.max(np.abs(sig))
    normalised = sig / peak if peak else sig

    window = int(round(window_s * fs))
    threshold = np.zeros_like(normalised)

    for start in range(0, len(normalised), window):
        segment = normalised[start:start + window]
        rms = np.sqrt(np.mean(segment ** 2)) if len(segment) else 0.0
        threshold[start:start + window] = max(base, rms * 3.0)

    threshold = uniform_filter1d(threshold, size=max(1, window // 4))
    return np.clip(threshold, base, 1.0)


# ---------------------------------------------------------------------------
# Click detection
# ---------------------------------------------------------------------------

def detect_clicks(
    signal: np.ndarray,
    fs: int,
    threshold: float = 0.35,
    min_interval_ms: float = 20.0,
    window_ms: float = 5.0,
    use_filter: bool = True,
) -> dict:
    """Detect clicks in a hydrophone signal."""
    sig = np.asarray(signal, dtype=float)

    if use_filter:
        sig = highpass_filter(sig, fs)

    peak_value = np.max(np.abs(sig))
    if peak_value == 0:
        raise ValueError("empty signal")

    normalised = sig / peak_value

    all_peaks, _ = find_peaks(np.abs(normalised), height=threshold)

    min_distance = int(round(min_interval_ms / 1000.0 * fs))
    cleaned: List[int] = []
    for peak in all_peaks:
        if not cleaned or (peak - cleaned[-1]) >= min_distance:
            cleaned.append(int(peak))
    cleaned_array = np.array(cleaned, dtype=int)

    all_set = set(int(value) for value in all_peaks)
    cleaned_set = set(int(value) for value in cleaned_array)
    echo_peaks = np.array(sorted(all_set - cleaned_set), dtype=int)

    half_window = int(round(window_ms / 1000.0 * fs / 2.0))
    click_times = cleaned_array / fs
    click_amps = normalised[cleaned_array]

    click_windows: List[np.ndarray] = []
    for index in cleaned_array:
        start = max(0, index - half_window)
        end = min(len(normalised), index + half_window)
        click_windows.append(normalised[start:end])

    return {
        "norm": normalised,
        "all_peaks": all_peaks,
        "cleaned_peaks": cleaned_array,
        "echo_peaks": echo_peaks,
        "click_times": click_times,
        "click_amps": click_amps,
        "click_windows": click_windows,
        "threshold": threshold,
        "min_interval_ms": min_interval_ms,
        "window_ms": window_ms,
        "fs": fs,
    }


def select_top_clicks(result: dict, n: int = 5) -> dict:
    """Select the ``n`` strongest clicks by absolute amplitude."""
    amplitudes = np.abs(result["click_amps"])
    order = np.argsort(amplitudes)[::-1]
    top_indices = order[:n]

    return {
        "indices": top_indices,
        "times": result["click_times"][top_indices],
        "amps": result["click_amps"][top_indices],
        "windows": [result["click_windows"][i] for i in top_indices],
    }


# ---------------------------------------------------------------------------
# Plotting helpers
# ---------------------------------------------------------------------------

def plot_raw_waveform(signal, fs, title="Raw waveform", out_path=None):
    sig = np.asarray(signal, dtype=float)
    time = np.arange(len(sig)) / fs
    fig, ax = plt.subplots(figsize=(12, 3))
    ax.plot(time, sig, lw=0.5, color="steelblue")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Amplitude")
    ax.set_title(title)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=120)
    plt.close(fig)


def filter_comparison(signal, fs, out_path=None):
    sig = np.asarray(signal, dtype=float)
    filtered = highpass_filter(sig, fs)
    time = np.arange(len(sig)) / fs
    fig, axes = plt.subplots(2, 1, figsize=(12, 5), sharex=True)
    axes[0].plot(time, sig, lw=0.5, color="grey")
    axes[0].set_title("Raw signal")
    axes[0].set_ylabel("Amplitude")
    axes[0].grid(True, alpha=0.3)
    axes[1].plot(time, filtered, lw=0.5, color="steelblue")
    axes[1].set_title("High-pass filtered (5 kHz)")
    axes[1].set_xlabel("Time (s)")
    axes[1].set_ylabel("Amplitude")
    axes[1].grid(True, alpha=0.3)
    fig.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=120)
    plt.close(fig)


def plot_classified(result, out_path=None):
    fs = result["fs"]
    norm = result["norm"]
    time = np.arange(len(norm)) / fs
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(time, norm, lw=0.5, color="grey", label="signal")
    ax.scatter(result["cleaned_peaks"] / fs, norm[result["cleaned_peaks"]],
               color="green", s=25, label="click (direct)", zorder=3)
    if len(result["echo_peaks"]):
        ax.scatter(result["echo_peaks"] / fs, norm[result["echo_peaks"]],
                   color="red", s=15, label="echo", zorder=3)
    ax.axhline(result["threshold"], color="orange", ls="--", lw=1, label="threshold")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Normalised amplitude")
    ax.set_title("Click detection (direct vs echoes)")
    ax.legend(loc="upper right", fontsize=8)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=120)
    plt.close(fig)


def plot_top_clicks(result, top, out_path=None):
    fs = result["fs"]
    norm = result["norm"]
    time = np.arange(len(norm)) / fs
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(time, norm, lw=0.5, color="grey", label="signal")
    for t_click in top["times"]:
        ax.axvline(t_click, color="red", lw=0.8, alpha=0.6)
    ax.scatter(top["times"], top["amps"], color="red", s=40, zorder=4, label="top clicks")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Normalised amplitude")
    ax.set_title("Top 5 clicks")
    ax.legend(loc="upper right", fontsize=8)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=120)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Analysis of individual clicks
# ---------------------------------------------------------------------------

def plot_click_analysis(top, fs, out_path=None):
    """Time waveform, FFT and spectrogram for the top clicks."""
    windows_list = top["windows"]
    if len(windows_list) == 0:
        return

    n = len(windows_list)
    fig, axes = plt.subplots(n, 3, figsize=(12, 2.2 * n))
    if n == 1:
        axes = np.array([axes])

    for i, window in enumerate(windows_list):
        w = np.asarray(window, dtype=float)
        t = np.arange(len(w)) / fs
        axes[i, 0].plot(t, w, lw=0.8, color="steelblue")
        axes[i, 0].set_title(f"Click {i + 1} - time")
        axes[i, 0].set_xlabel("Time (s)")
        axes[i, 0].grid(True, alpha=0.3)

        freqs = rfftfreq(len(w), d=1.0 / fs)
        spectrum = np.abs(rfft(w * np.hanning(len(w))))
        axes[i, 1].plot(freqs / 1000.0, spectrum, lw=0.8, color="darkorange")
        axes[i, 1].set_title(f"Click {i + 1} - FFT")
        axes[i, 1].set_xlabel("Freq (kHz)")
        axes[i, 1].grid(True, alpha=0.3)

        f, t_spec, Sxx = spectrogram(w, fs=fs, window=windows.hann(64), nperseg=64,
                                     noverlap=32, scaling="spectrum")
        axes[i, 2].pcolormesh(t_spec, f / 1000.0, 10 * np.log10(Sxx + 1e-12),
                              shading="gouraud", cmap="viridis")
        axes[i, 2].set_title(f"Click {i + 1} - spectrogram")
        axes[i, 2].set_xlabel("Time (s)")
        axes[i, 2].set_ylabel("Freq (kHz)")

    fig.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=120)
    plt.close(fig)


def cross_correlation_clicks(w1, w2, fs):
    """Cross-correlate two click windows; return (corr, lags, max_val, lag_ms)."""
    w1 = np.asarray(w1, dtype=float)
    w2 = np.asarray(w2, dtype=float)
    corr = correlate(w1, w2, mode="full")
    lags = np.arange(-len(w2) + 1, len(w1))
    idx = int(np.argmax(np.abs(corr)))
    max_val = float(corr[idx])
    lag_ms = float(lags[idx] / fs * 1000.0)
    return corr, lags, max_val, lag_ms


def tdoa_localise(windows1, windows2, fs, sound_speed=1500.0, hydrophone_spacing=1.0):
    """Estimate TDOA between two hydrophones from paired click windows."""
    rows = []
    for w1 in windows1:
        best = None
        for w2 in windows2:
            _, _, mv, lag = cross_correlation_clicks(w1, w2, fs)
            if best is None or abs(mv) > abs(best[0]):
                best = (mv, lag)
        if best is not None:
            mv, lag = best
            dist_diff = sound_speed * (lag / 1000.0)
            rows.append((lag, dist_diff))
    return rows


# ---------------------------------------------------------------------------
# Clustering and classification
# ---------------------------------------------------------------------------

def cluster_clicks(result, k=3):
    """Cluster clicks by (time, amplitude) with KMeans; return (labels, X)."""
    times = result["click_times"]
    amps = result["click_amps"]
    X = np.column_stack([times, amps])
    if len(X) < k:
        k = max(1, len(X))
    model = KMeans(n_clusters=k, n_init=10, random_state=42)
    labels = model.fit_predict(X)
    return labels, X


def classify_clicks(result, test_size=0.3, random_state=42):
    """Classify clicks as direct vs echo with a RandomForest.

    Returns (model, report_text) or (None, None) if not enough samples.
    """
    direct = np.ones(len(result["cleaned_peaks"]))
    echo = np.zeros(len(result["echo_peaks"]))
    # Build feature vectors from peak amplitudes (placeholder features).
    features_direct = np.abs(result["click_amps"]).reshape(-1, 1)
    echo_amps = result["norm"][result["echo_peaks"]] if len(result["echo_peaks"]) else np.array([])
    features_echo = np.abs(echo_amps).reshape(-1, 1) if len(echo_amps) else np.zeros((0, 1))

    X = np.vstack([features_direct, features_echo])
    y = np.concatenate([direct, echo])

    if len(X) < 4 or len(np.unique(y)) < 2:
        return None, None

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )
    clf = RandomForestClassifier(n_estimators=100, random_state=random_state)
    clf.fit(X_train, y_train)
    preds = clf.predict(X_test)
    report = classification_report(y_test, preds, zero_division=0)
    return clf, report


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

def run_pipeline(files, out_dir="outputs", threshold=0.35, min_interval_ms=20.0,
                 window_ms=5.0):
    """End-to-end pipeline: load, detect, plot, analyse, report.

    Creates ``out_dir`` if needed and writes all figures there.
    """
    os.makedirs(out_dir, exist_ok=True)
    signals, fs_map = load_audio(files)

    results = {}
    tops = {}
    for name, sig in signals.items():
        fs = fs_map[name]
        plot_raw_waveform(sig, fs, title=f"Raw waveform - {name}",
                          out_path=os.path.join(out_dir, f"{name}_raw.png"))
        filter_comparison(sig, fs, out_path=os.path.join(out_dir, f"{name}_filter.png"))

        result = detect_clicks(sig, fs, threshold=threshold,
                               min_interval_ms=min_interval_ms, window_ms=window_ms,
                               use_filter=True)
        top = select_top_clicks(result, n=5)
        results[name] = result
        tops[name] = top

        plot_classified(result, out_path=os.path.join(out_dir, f"{name}_classified.png"))
        plot_top_clicks(result, top, out_path=os.path.join(out_dir, f"{name}_top.png"))
        plot_click_analysis(top, fs, out_path=os.path.join(out_dir, f"{name}_analysis.png"))

        labels, X = cluster_clicks(result, k=3)
        clf, report = classify_clicks(result)
        if report is not None:
            with open(os.path.join(out_dir, f"{name}_classification.txt"), "w") as f:
                f.write(report)

        print(f"{name}: fs={fs} clicks={len(result['cleaned_peaks'])} "
              f"echoes={len(result['echo_peaks'])}")

    # Cross-correlation between the first two hydrophones.
    names = list(results.keys())
    if len(names) >= 2:
        r1, top1 = results[names[0]], tops[names[0]]
        r2, top2 = results[names[1]], tops[names[1]]
        fs1 = fs_map[names[0]]
        pairs = []
        for w1 in top1["windows"]:
            best = None
            for w2 in top2["windows"]:
                _, _, mv, lag = cross_correlation_clicks(w1, w2, fs1)
                if best is None or abs(mv) > abs(best[0]):
                    best = (mv, lag)
            pairs.append(best)
        tdoa = tdoa_localise(top1["windows"], top2["windows"], fs1)
        with open(os.path.join(out_dir, "cross_correlation.txt"), "w") as f:
            for i, (mv, lag) in enumerate(pairs):
                f.write(f"top click {i + 1}: max_corr={mv:.4f} lag_ms={lag:.3f}\n")
            f.write("\nTDOA (lag_ms, dist_diff_m):\n")
            for row in tdoa:
                f.write(f"{row}\n")

    print(f"Pipeline finished. Outputs in '{out_dir}'.")
    return results, tops


if __name__ == "__main__":
    run_pipeline(["HYDRO7.wav", "HYDRO8.wav"], out_dir="outputs")
