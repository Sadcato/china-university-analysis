import pandas as pd

from src.paths import PROCESSED_DIR
from src.utils import save_csv

QUALITY_FILE = PROCESSED_DIR / "data_quality_report.csv"


def build_quality_report() -> pd.DataFrame:
    clean_file = PROCESSED_DIR / "universities_clean.csv"
    df = pd.read_csv(clean_file)
    total = len(df)
    checks = []

    def add(item: str, count: int) -> None:
        checks.append({"item": item, "count": int(count), "ratio": round(count / total if total else 0, 4)})

    add("总学校数", total)
    add("省份字段完整数", (df["province"] != "未知").sum())
    add("城市字段完整数", (df["city"] != "未知").sum())
    add("层次字段完整数", df["education_level"].isin(["本科", "高职专科"]).sum())
    add("性质字段完整数", df["nature"].isin(["公办", "民办", "其他"]).sum())
    add("双一流高校标记数", df["is_double_first_class"].sum())
    add("985高校标记数", df["is_985"].sum())
    add("211高校标记数", df["is_211"].sum())
    add("重复学校名数量", df.duplicated(subset=["school_name", "province"]).sum())
    checks.append({"item": "大陆省级行政区覆盖数", "count": int(df["province"].nunique()), "ratio": round(df["province"].nunique() / 31, 4)})

    report = pd.DataFrame(checks)
    save_csv(report, QUALITY_FILE)
    return report
