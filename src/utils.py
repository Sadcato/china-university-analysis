import json
import platform
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd

COLOR_PRIMARY = "#2F5597"
COLOR_SECONDARY = "#70AD47"
COLOR_ACCENT = "#ED7D31"
COLOR_WARNING = "#C00000"
COLOR_GRAY = "#7F7F7F"
COLOR_PURPLE = "#7030A0"
PALETTE = [COLOR_PRIMARY, COLOR_SECONDARY, COLOR_ACCENT, COLOR_PURPLE, "#5B9BD5", "#A5A5A5"]


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_json(data: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def setup_chinese_font() -> str:
    candidates = []
    system = platform.system().lower()
    if "darwin" in system:
        candidates = ["Arial Unicode MS", "Songti SC", "Hiragino Sans GB", "Heiti TC", "STHeiti", "PingFang SC", "PingFang HK"]
    elif "windows" in system:
        candidates = ["Microsoft YaHei", "SimHei", "SimSun"]
    else:
        candidates = ["Noto Sans CJK SC", "WenQuanYi Micro Hei", "SimHei"]
    candidates += ["DejaVu Sans"]

    available = {f.name for f in plt.matplotlib.font_manager.fontManager.ttflist}
    selected = next((font for font in candidates if font in available), "DejaVu Sans")
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = [selected, "Arial Unicode MS", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    return selected


def save_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")


def require_file(path: Path, message: str) -> None:
    if not path.exists():
        raise FileNotFoundError(f"{message}: {path}")
