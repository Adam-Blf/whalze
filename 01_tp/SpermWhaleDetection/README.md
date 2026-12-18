<!-- adam-badges:start -->
[![commits](https://img.shields.io/github/commit-activity/t/Adam-Blf/sperm-whale-click-detection?color=001329&label=commits&style=flat-square)](https://github.com/Adam-Blf/sperm-whale-click-detection/commits)
[![visites](https://hits.sh/github.com/Adam-Blf/sperm-whale-click-detection.svg?style=flat-square&label=visites&color=001329)](https://hits.sh/github.com/Adam-Blf/sperm-whale-click-detection/)
[![last commit](https://img.shields.io/github/last-commit/Adam-Blf/sperm-whale-click-detection?color=D4A437&style=flat-square&label=dernier%20push)](https://github.com/Adam-Blf/sperm-whale-click-detection/commits)
[![top language](https://img.shields.io/github/languages/top/Adam-Blf/sperm-whale-click-detection?style=flat-square)](https://github.com/Adam-Blf/sperm-whale-click-detection)
[![license](https://img.shields.io/github/license/Adam-Blf/sperm-whale-click-detection?style=flat-square&color=D4A437)](LICENSE)
<!-- adam-badges:end -->

# Sperm Whale Click Detection (Practical Exam Part A)

Version 1.0.0

Detect, extract and analyse sperm-whale clicks from hydrophone recordings
(HYDRO7.wav, HYDRO8.wav).

## Architecture

```mermaid
flowchart LR
    A[HYDRO7.wav / HYDRO8.wav] --> B[load_audio]
    B --> C[highpass_filter 5 kHz]
    C --> D[adaptive_threshold]
    D --> E[detect_clicks]
    E --> F[select_top_clicks]
    F --> G[plot_click_analysis]
    F --> H[cross_correlation_clicks]
    H --> I[tdoa_localise]
    E --> J[cluster_clicks KMeans]
    E --> K[classify_clicks RandomForest]
    G --> L[outputs/ figures]
    I --> L
    J --> L
    K --> L

    classDef input fill:#2563eb,stroke:#1e3a8a,color:#fff
    classDef process fill:#7c3aed,stroke:#4c1d95,color:#fff
    classDef store fill:#f59e0b,stroke:#92400e,color:#111
    classDef ok fill:#16a34a,stroke:#14532d,color:#fff

    class A input
    class B,C,D,E,F,G,H,I,J,K process
    class L store
```

## Project layout

```
.
├── sperm_whale.py          # reusable module (all functions)
├── analysis.ipynb          # Jupyter/Colab notebook (4 classes)
├── make_notebook.py        # regenerates analysis.ipynb
├── make_report.py          # regenerates rapport.docx
├── tests/                  # pytest unit tests
├── outputs/                # generated figures and reports
├── pyproject.toml
├── requirements.txt
├── CHANGELOG.md
└── LICENSE
```

## Install

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python sperm_whale.py
```

Or open `analysis.ipynb` in Jupyter/Colab and run all cells.

## Test

```bash
pytest
```

## Requirements

numpy, scipy, matplotlib, scikit-learn, jupyter
