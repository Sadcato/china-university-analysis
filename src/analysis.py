import pandas as pd

from src.paths import CONFIG_DIR, PROCESSED_DIR
from src.stats_metrics import coefficient_of_variation, gini, hhi, lorenz_points, theil_decomposition
from src.utils import save_csv, write_json

CLEAN_FILE = PROCESSED_DIR / "universities_clean.csv"
PROVINCE_FILE = PROCESSED_DIR / "province_summary.csv"
REGION_FILE = PROCESSED_DIR / "region_summary.csv"
CITY_FILE = PROCESSED_DIR / "city_summary.csv"
CLUSTER_FILE = PROCESSED_DIR / "city_cluster_summary.csv"
METRICS_FILE = PROCESSED_DIR / "inequality_metrics.csv"
KEY_NUMBERS_FILE = PROCESSED_DIR / "report_key_numbers.json"


def analyze(clean_file=CLEAN_FILE) -> dict:
    df = pd.read_csv(clean_file)
    population = pd.read_csv(CONFIG_DIR / "province_population.csv")

    province = df.groupby("province").agg(
        total_universities=("school_name", "count"),
        undergraduate_count=("education_level", lambda s: int((s == "本科").sum())),
        vocational_count=("education_level", lambda s: int((s == "高职专科").sum())),
        public_count=("nature", lambda s: int((s == "公办").sum())),
        private_count=("nature", lambda s: int((s == "民办").sum())),
        double_first_class_count=("is_double_first_class", "sum"),
        count_985=("is_985", "sum"),
        count_211=("is_211", "sum"),
        region=("region", "first"),
    ).reset_index()

    province = province.merge(population, on="province", how="left")
    total_dfc = province["double_first_class_count"].sum()
    province["undergraduate_ratio"] = province["undergraduate_count"] / province["total_universities"]
    province["vocational_ratio"] = province["vocational_count"] / province["total_universities"]
    province["private_ratio"] = province["private_count"] / province["total_universities"]
    province["double_first_class_national_share"] = province["double_first_class_count"] / total_dfc if total_dfc else 0
    province["double_first_class_local_ratio"] = province["double_first_class_count"] / province["total_universities"]
    province["universities_per_10m_people"] = province["total_universities"] / (province["population_10k"] / 1000)
    province["elite_per_10m_people"] = province["double_first_class_count"] / (province["population_10k"] / 1000)
    province = province.sort_values("total_universities", ascending=False)
    save_csv(province, PROVINCE_FILE)

    region = province.groupby("region").agg(
        total_universities=("total_universities", "sum"),
        undergraduate_count=("undergraduate_count", "sum"),
        vocational_count=("vocational_count", "sum"),
        double_first_class_count=("double_first_class_count", "sum"),
        count_985=("count_985", "sum"),
        count_211=("count_211", "sum"),
        population_10k=("population_10k", "sum"),
    ).reset_index()
    region["universities_per_10m_people"] = region["total_universities"] / (region["population_10k"] / 1000)
    save_csv(region, REGION_FILE)

    city = df[df["city"] != "未知"].groupby(["province", "city"]).agg(
        total_universities=("school_name", "count"),
        double_first_class_count=("is_double_first_class", "sum"),
        undergraduate_count=("education_level", lambda s: int((s == "本科").sum())),
    ).reset_index().sort_values("total_universities", ascending=False)
    save_csv(city, CITY_FILE)

    cluster = df[df["city_cluster"].isin(["京津冀", "长三角", "粤港澳大湾区", "成渝"])].groupby("city_cluster").agg(
        total_universities=("school_name", "count"),
        double_first_class_count=("is_double_first_class", "sum"),
        undergraduate_count=("education_level", lambda s: int((s == "本科").sum())),
    ).reset_index().sort_values("total_universities", ascending=False)
    save_csv(cluster, CLUSTER_FILE)

    td_total = theil_decomposition(province, "total_universities", "region")
    td_elite = theil_decomposition(province, "double_first_class_count", "region")
    metrics = pd.DataFrame([
        {"metric": "gini_total_universities", "value": gini(province["total_universities"]), "description": "各省高校总量基尼系数"},
        {"metric": "gini_double_first_class", "value": gini(province["double_first_class_count"]), "description": "各省双一流高校数量基尼系数"},
        {"metric": "gini_universities_per_10m_people", "value": gini(province["universities_per_10m_people"]), "description": "每千万人高校数基尼系数"},
        {"metric": "hhi_total_universities", "value": hhi(province["total_universities"]), "description": "高校总量 HHI 集中度"},
        {"metric": "cv_total_universities", "value": coefficient_of_variation(province["total_universities"]), "description": "高校总量变异系数"},
        {"metric": "theil_total_universities", "value": td_total["theil_total"], "description": "高校总量泰尔指数"},
        {"metric": "theil_between_regions", "value": td_total["theil_between"], "description": "高校总量区域间泰尔贡献"},
        {"metric": "theil_within_regions", "value": td_total["theil_within"], "description": "高校总量区域内泰尔贡献"},
        {"metric": "theil_double_first_class", "value": td_elite["theil_total"], "description": "双一流高校泰尔指数"},
    ])
    save_csv(metrics, METRICS_FILE)
    save_csv(lorenz_points(province["total_universities"]), PROCESSED_DIR / "lorenz_total_universities.csv")
    save_csv(lorenz_points(province["double_first_class_count"]), PROCESSED_DIR / "lorenz_double_first_class.csv")

    top_total = province.iloc[0]
    top_elite = province.sort_values("double_first_class_count", ascending=False).iloc[0]
    key_numbers = {
        "data_scope": "教育部2024年全国普通高等学校名单为主体，港澳台不纳入统计；军队985/双一流院校按优质资源口径补充",
        "double_first_class_version": "2022 第二轮双一流口径",
        "population_year": 2020,
        "total_universities": int(province["total_universities"].sum()),
        "province_count": int(province["province"].nunique()),
        "top_province_total": top_total["province"],
        "top_province_total_count": int(top_total["total_universities"]),
        "top_province_elite": top_elite["province"],
        "top_province_elite_count": int(top_elite["double_first_class_count"]),
        "gini_total_universities": float(metrics.loc[metrics["metric"] == "gini_total_universities", "value"].iloc[0]),
        "gini_double_first_class": float(metrics.loc[metrics["metric"] == "gini_double_first_class", "value"].iloc[0]),
    }
    write_json(key_numbers, KEY_NUMBERS_FILE)
    return {"province": province, "region": region, "city": city, "cluster": cluster, "metrics": metrics}
