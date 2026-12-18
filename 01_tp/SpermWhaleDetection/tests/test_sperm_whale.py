import numpy as np

from sperm_whale import (
    highpass_filter,
    adaptive_threshold,
    detect_clicks,
    select_top_clicks,
)


def test_highpass_filter_shape():
    fs = 48000
    sig = np.random.randn(48000)
    out = highpass_filter(sig, fs)
    assert out.shape == sig.shape


def test_adaptive_threshold_range():
    fs = 48000
    sig = np.random.randn(48000)
    thr = adaptive_threshold(sig, fs)
    assert thr.shape == sig.shape
    assert np.all(thr >= 0.35)
    assert np.all(thr <= 1.0)


def test_detect_clicks_returns_expected_keys():
    fs = 48000
    t = np.arange(0, 1.0, 1 / fs)
    # A few synthetic clicks
    sig = np.zeros_like(t)
    for pos in (0.1, 0.3, 0.5):
        idx = int(pos * fs)
        sig[idx:idx + 50] = 1.0
    result = detect_clicks(sig, fs, threshold=0.3, min_interval_ms=20.0,
                           window_ms=5.0, use_filter=False)
    assert "cleaned_peaks" in result
    assert "click_times" in result
    assert result["fs"] == fs


def test_select_top_clicks():
    fs = 48000
    t = np.arange(0, 1.0, 1 / fs)
    sig = np.zeros_like(t)
    for pos in (0.1, 0.3, 0.5):
        idx = int(pos * fs)
        sig[idx:idx + 50] = 1.0
    result = detect_clicks(sig, fs, threshold=0.3, min_interval_ms=20.0,
                           window_ms=5.0, use_filter=False)
    top = select_top_clicks(result, n=2)
    assert len(top["times"]) <= 2
    assert "windows" in top
