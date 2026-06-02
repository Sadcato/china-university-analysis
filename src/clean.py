import pandas as pd

from src.paths import CONFIG_DIR, INTERIM_DIR, PROCESSED_DIR, RAW_DIR
from src.utils import read_json, save_csv

RAW_FILE = RAW_DIR / "universities_raw.csv"
CLEAN_FILE = PROCESSED_DIR / "universities_clean.csv"
INTERIM_FILE = INTERIM_DIR / "universities_clean_step.csv"


def _normalize_province(value: str, aliases: dict) -> str:
    if pd.isna(value):
        return "未知"
    text = str(value).strip()
    return aliases.get(text, text)


def _city_cluster(city: str, clusters: dict) -> str:
    if pd.isna(city) or str(city).strip() in ["", "未知"]:
        return "未知"
    city_name = str(city).strip().replace("市", "")
    for cluster, cities in clusters.items():
        if city_name in cities:
            return cluster
    return "其他"


def _region(province: str, region_map: dict) -> str:
    for region_name, provinces in region_map.items():
        if province in provinces:
            return region_name
    return "未知"


def _append_scope_supplement(df: pd.DataFrame) -> pd.DataFrame:
    supplements = [
        {
            "school_name": "国防科技大学",
            "school_code": "military-985-001",
            "province": "湖南",
            "city": "长沙",
            "education_level": "本科",
            "nature": "公办",
            "school_type": "理工",
            "supervisor": "中央军委",
            "remark": "军队院校；不在教育部2024普通高等学校名单中，因985/双一流优质资源分析口径补充",
            "source_url": "scope_supplement_985_double_first_class",
            "crawl_time": "口径补充",
        }
    ]
    existing = set(df["school_name"].astype(str)) if "school_name" in df.columns else set()
    missing = [row for row in supplements if row["school_name"] not in existing]
    if missing:
        df = pd.concat([df, pd.DataFrame(missing)], ignore_index=True)
    return df


def clean_data(raw_file=RAW_FILE) -> pd.DataFrame:
    aliases = read_json(CONFIG_DIR / "province_aliases.json")
    region_map = read_json(CONFIG_DIR / "province_regions.json")
    city_clusters = read_json(CONFIG_DIR / "city_clusters.json")
    elite = read_json(CONFIG_DIR / "elite_universities.json")
    df = pd.read_csv(raw_file)
    df = _append_scope_supplement(df)

    for col in ["school_name", "province", "city", "education_level", "nature", "school_type"]:
        if col not in df.columns:
            df[col] = "未知"
        df[col] = df[col].fillna("未知").astype(str).str.strip()

    df["province"] = df["province"].map(lambda x: _normalize_province(x, aliases))
    df = df[~df["province"].isin(elite.get("exclude_regions", []))].copy()
    df["city"] = df["city"].str.replace("市", "", regex=False)
    df.loc[df["city"].isin(["", "nan", "None"]), "city"] = "未知"
    df["region"] = df["province"].map(lambda x: _region(x, region_map))
    df["city_cluster"] = df["city"].map(lambda x: _city_cluster(x, city_clusters))

    df["education_level"] = df["education_level"].replace({"专科": "高职专科", "高职": "高职专科", "本科院校": "本科"})
    df.loc[df["education_level"].str.contains("本科", na=False), "education_level"] = "本科"
    df.loc[df["education_level"].str.contains("专科|高职", na=False), "education_level"] = "高职专科"
    df.loc[~df["education_level"].isin(["本科", "高职专科"]), "education_level"] = "未知"

    df.loc[df["nature"].str.contains("公办", na=False), "nature"] = "公办"
    df.loc[df["nature"].str.contains("民办|独立学院", na=False), "nature"] = "民办"
    df.loc[~df["nature"].isin(["公办", "民办"]), "nature"] = "其他"

    universities_985 = set(elite["universities_985"])
    universities_211 = universities_985 | set(elite["universities_211_extra"])
    double_first_class = universities_211 | set(elite["double_first_class_extra"])
    df["is_985"] = df["school_name"].isin(universities_985).astype(int)
    df["is_211"] = df["school_name"].isin(universities_211).astype(int)
    df["is_double_first_class"] = df["school_name"].isin(double_first_class).astype(int)

    df = df.drop_duplicates(subset=["school_name", "province"], keep="first").copy()
    df = df.sort_values(["province", "city", "school_name"]).reset_index(drop=True)
    df["school_id"] = range(1, len(df) + 1)

    save_csv(df, INTERIM_FILE)
    save_csv(df, CLEAN_FILE)
    return df
