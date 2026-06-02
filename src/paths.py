from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"
FIGURES_DIR = PROJECT_ROOT / "figures"
MAPS_DIR = FIGURES_DIR / "maps"
CHARTS_DIR = FIGURES_DIR / "charts"
ML_FIGURES_DIR = FIGURES_DIR / "ml"
LOGS_DIR = PROJECT_ROOT / "logs"
REPORT_DIR = PROJECT_ROOT / "report"


def ensure_dirs() -> None:
    for path in [
        CONFIG_DIR,
        RAW_DIR,
        INTERIM_DIR,
        PROCESSED_DIR,
        MAPS_DIR,
        CHARTS_DIR,
        ML_FIGURES_DIR,
        LOGS_DIR,
        REPORT_DIR,
    ]:
        path.mkdir(parents=True, exist_ok=True)
