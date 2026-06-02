import argparse

from src.analysis import analyze
from src.clean import CLEAN_FILE, clean_data
from src.crawler import RAW_FILE, get_raw_data
from src.ml import run_ml
from src.paths import ensure_dirs
from src.quality import build_quality_report
from src.utils import require_file
from src.visualize import visualize


def run_pipeline(use_cache: bool = True, crawl: bool = False, skip_ml: bool = False) -> None:
    ensure_dirs()
    print("[1/6] 数据采集/缓存读取")
    raw_df = get_raw_data(use_cache=use_cache, crawl=crawl)
    print(f"  原始记录数: {len(raw_df)} -> {RAW_FILE}")
    require_file(RAW_FILE, "缺少原始数据，请先运行采集步骤")

    print("[2/6] 数据清洗与标准化")
    clean_df = clean_data(RAW_FILE)
    print(f"  清洗后记录数: {len(clean_df)} -> {CLEAN_FILE}")

    print("[3/6] 统计分析与均衡性指标")
    outputs = analyze(CLEAN_FILE)
    print(f"  省级汇总: {len(outputs['province'])} 个省级单位")

    print("[4/6] 数据质量检查")
    quality = build_quality_report()
    print(quality.to_string(index=False))

    if not skip_ml:
        print("[5/6] 机器学习聚类分析")
        ml_outputs = run_ml()
        print(f"  自动选择聚类数 K={ml_outputs['selected_k']}")
    else:
        print("[5/6] 跳过机器学习")

    print("[6/6] 生成地图与统计图")
    visualize()
    print("流程完成：请查看 data/processed、figures、report 目录。")


def main() -> None:
    parser = argparse.ArgumentParser(description="中国高等院校教育资源区域分布分析研究")
    parser.add_argument("--crawl", action="store_true", help="尝试在线采集数据；失败时自动回退到本地演示缓存数据")
    parser.add_argument("--use-cache", action="store_true", help="优先使用 data/raw/universities_raw.csv")
    parser.add_argument("--skip-ml", action="store_true", help="跳过机器学习聚类步骤")
    args = parser.parse_args()
    run_pipeline(use_cache=args.use_cache or not args.crawl, crawl=args.crawl, skip_ml=args.skip_ml)


if __name__ == "__main__":
    main()
