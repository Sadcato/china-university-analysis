import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pyecharts import options as opts
from pyecharts.charts import Map

from src.paths import CHARTS_DIR, MAPS_DIR, PROCESSED_DIR
from src.utils import COLOR_ACCENT, COLOR_GRAY, COLOR_PRIMARY, COLOR_SECONDARY, COLOR_WARNING, PALETTE, setup_chinese_font

PROVINCE_FILE = PROCESSED_DIR / "province_summary.csv"
REGION_FILE = PROCESSED_DIR / "region_summary.csv"
CITY_FILE = PROCESSED_DIR / "city_summary.csv"
CLUSTER_FILE = PROCESSED_DIR / "city_cluster_summary.csv"
ML_FILE = PROCESSED_DIR / "ml_cluster_result.csv"


def _save(fig, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def _bar(data, x, y, title, path, horizontal=False, color=COLOR_PRIMARY):
    fig, ax = plt.subplots(figsize=(10, 6), dpi=160)
    if horizontal:
        sns.barplot(data=data, y=x, x=y, ax=ax, color=color)
    else:
        sns.barplot(data=data, x=x, y=y, ax=ax, color=color)
        ax.tick_params(axis="x", rotation=60)
    ax.set_title(title)
    _save(fig, path)


def _make_map(province: pd.DataFrame, value_col: str, title: str, filename: str) -> None:
    data_pair = [(f"{row.province}省" if row.province not in ["北京", "天津", "上海", "重庆", "内蒙古", "广西", "西藏", "宁夏", "新疆"] else row.province, float(getattr(row, value_col))) for row in province.itertuples()]
    chart = (
        Map(init_opts=opts.InitOpts(width="1200px", height="800px"))
        .add(title, data_pair, "china")
        .set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            visualmap_opts=opts.VisualMapOpts(max_=float(province[value_col].max()), is_piecewise=False),
        )
    )
    chart.render(str(MAPS_DIR / filename))


def visualize() -> None:
    setup_chinese_font()
    sns.set_theme(style="whitegrid", palette=PALETTE)
    setup_chinese_font()
    province = pd.read_csv(PROVINCE_FILE)
    region = pd.read_csv(REGION_FILE)
    city = pd.read_csv(CITY_FILE)
    cluster = pd.read_csv(CLUSTER_FILE) if CLUSTER_FILE.exists() else pd.DataFrame()

    MAPS_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    _make_map(province, "total_universities", "各省普通高校总数分布", "map_total_universities.html")
    _make_map(province, "undergraduate_count", "各省本科院校数量分布", "map_undergraduate.html")
    _make_map(province, "double_first_class_count", "各省双一流高校数量分布", "map_double_first_class.html")
    _make_map(province, "undergraduate_ratio", "各省本科院校占比分布", "map_undergraduate_ratio.html")
    _make_map(province, "private_ratio", "各省民办高校占比分布", "map_private_ratio.html")
    _make_map(province, "universities_per_10m_people", "各省每千万人高校数分布", "map_universities_per_10m.html")

    top10 = province.sort_values("total_universities", ascending=False).head(10)
    bottom10 = province.sort_values("total_universities", ascending=True).head(10)
    _bar(top10, "province", "total_universities", "高校总数 Top10 省份", CHARTS_DIR / "top10_provinces_total.png", color=COLOR_PRIMARY)
    _bar(bottom10, "province", "total_universities", "高校总数 Bottom10 省份", CHARTS_DIR / "bottom10_provinces_total.png", color=COLOR_GRAY)

    province_sorted = province.sort_values("total_universities", ascending=False)
    fig, ax = plt.subplots(figsize=(14, 7), dpi=160)
    ax.bar(province_sorted["province"], province_sorted["undergraduate_count"], label="本科", color=COLOR_PRIMARY)
    ax.bar(province_sorted["province"], province_sorted["vocational_count"], bottom=province_sorted["undergraduate_count"], label="高职专科", color=COLOR_SECONDARY)
    ax.set_title("各省本科/高职专科院校结构")
    ax.tick_params(axis="x", rotation=70)
    ax.legend()
    _save(fig, CHARTS_DIR / "province_level_stacked.png")

    fig, ax = plt.subplots(figsize=(14, 7), dpi=160)
    ax.bar(province_sorted["province"], province_sorted["public_count"], label="公办", color=COLOR_PRIMARY)
    ax.bar(province_sorted["province"], province_sorted["private_count"], bottom=province_sorted["public_count"], label="民办", color=COLOR_ACCENT)
    ax.set_title("各省公办/民办高校结构")
    ax.tick_params(axis="x", rotation=70)
    ax.legend()
    _save(fig, CHARTS_DIR / "province_nature_stacked.png")

    fig, ax = plt.subplots(figsize=(9, 6), dpi=160)
    region.set_index("region")[["total_universities", "undergraduate_count", "double_first_class_count"]].plot(kind="bar", ax=ax, color=[COLOR_PRIMARY, COLOR_SECONDARY, COLOR_ACCENT])
    ax.set_title("四大区域高校资源对比")
    ax.tick_params(axis="x", rotation=0)
    _save(fig, CHARTS_DIR / "region_comparison.png")

    fig, ax = plt.subplots(figsize=(9, 6), dpi=160)
    sns.scatterplot(data=province, x="population_10k", y="total_universities", size="double_first_class_count", hue="region", palette="Set2", sizes=(60, 400), ax=ax)
    for _, row in province.iterrows():
        ax.text(row["population_10k"], row["total_universities"], row["province"], fontsize=8)
    ax.set_title("常住人口与高校总数适配性")
    ax.set_xlabel("常住人口（万人，2020）")
    ax.set_ylabel("高校总数")
    _save(fig, CHARTS_DIR / "population_vs_universities.png")

    fig, ax = plt.subplots(figsize=(9, 6), dpi=160)
    sns.scatterplot(data=province, x="population_10k", y="double_first_class_count", hue="region", palette="Set2", s=100, ax=ax)
    for _, row in province.iterrows():
        ax.text(row["population_10k"], row["double_first_class_count"], row["province"], fontsize=8)
    ax.set_title("常住人口与双一流高校数量适配性")
    ax.set_xlabel("常住人口（万人，2020）")
    ax.set_ylabel("双一流高校数量")
    _save(fig, CHARTS_DIR / "population_vs_elite.png")

    for csv_name, title, out_name in [
        ("lorenz_total_universities.csv", "高校总量洛伦兹曲线", "lorenz_total_universities.png"),
        ("lorenz_double_first_class.csv", "双一流高校洛伦兹曲线", "lorenz_double_first_class.png"),
    ]:
        lorenz = pd.read_csv(PROCESSED_DIR / csv_name)
        fig, ax = plt.subplots(figsize=(7, 7), dpi=160)
        ax.plot(lorenz["cum_province_share"], lorenz["cum_resource_share"], color=COLOR_WARNING, linewidth=2, label="实际分布")
        ax.plot([0, 1], [0, 1], linestyle="--", color=COLOR_GRAY, label="绝对均衡线")
        ax.set_title(title)
        ax.set_xlabel("省份累计占比")
        ax.set_ylabel("资源累计占比")
        ax.legend()
        _save(fig, CHARTS_DIR / out_name)

    _bar(city.head(10), "city", "total_universities", "高校数量最多城市 Top10", CHARTS_DIR / "top10_cities_total.png", horizontal=True, color=COLOR_PRIMARY)
    _bar(city.sort_values("double_first_class_count", ascending=False).head(10), "city", "double_first_class_count", "双一流高校最多城市 Top10", CHARTS_DIR / "top10_cities_elite.png", horizontal=True, color=COLOR_ACCENT)

    if not cluster.empty:
        _bar(cluster, "city_cluster", "total_universities", "主要城市群高校总数对比", CHARTS_DIR / "city_cluster_total.png", color=COLOR_SECONDARY)

    if ML_FILE.exists():
        ml = pd.read_csv(ML_FILE)
        fig, ax = plt.subplots(figsize=(10, 7), dpi=160)
        sns.scatterplot(data=ml, x="pc1", y="pc2", hue="cluster", palette="Set2", s=90, ax=ax)
        for _, row in ml.iterrows():
            ax.text(row["pc1"], row["pc2"], row["province"], fontsize=8)
        ax.set_title("省域高等教育资源聚类结果")
        _save(fig, CHARTS_DIR / "ml_cluster_scatter_copy.png")
