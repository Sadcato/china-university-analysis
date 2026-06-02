import argparse
import random
import re
import sys
import time
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Dict, List
from urllib.parse import urljoin

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
import requests
from bs4 import BeautifulSoup

from src.paths import RAW_DIR
from src.utils import save_csv, write_json

RAW_FILE = RAW_DIR / "universities_raw.csv"
STATE_FILE = RAW_DIR / "crawler_state.json"
FAILED_FILE = RAW_DIR / "failed_pages.csv"
MOE_PAGE_URL = "https://www.moe.gov.cn/jyb_xxgk/s5743/s5744/A03/202406/t20240621_1136990.html"
MOE_XLS_FILE = RAW_DIR / "moe_2024_universities.xls"
GAOKAO_URL = "https://www.gaokao.cn/school/search"

BASE_PROVINCE_COUNTS: Dict[str, Dict[str, int]] = {
    "北京": {"total": 92, "undergraduate": 67, "public": 76}, "天津": {"total": 56, "undergraduate": 31, "public": 43},
    "河北": {"total": 128, "undergraduate": 61, "public": 92}, "山西": {"total": 82, "undergraduate": 34, "public": 67},
    "内蒙古": {"total": 54, "undergraduate": 19, "public": 48}, "辽宁": {"total": 114, "undergraduate": 63, "public": 88},
    "吉林": {"total": 66, "undergraduate": 37, "public": 53}, "黑龙江": {"total": 78, "undergraduate": 40, "public": 65},
    "上海": {"total": 68, "undergraduate": 41, "public": 51}, "江苏": {"total": 168, "undergraduate": 78, "public": 121},
    "浙江": {"total": 109, "undergraduate": 60, "public": 76}, "安徽": {"total": 121, "undergraduate": 50, "public": 93},
    "福建": {"total": 89, "undergraduate": 39, "public": 63}, "江西": {"total": 106, "undergraduate": 45, "public": 79},
    "山东": {"total": 156, "undergraduate": 70, "public": 116}, "河南": {"total": 168, "undergraduate": 57, "public": 122},
    "湖北": {"total": 132, "undergraduate": 68, "public": 101}, "湖南": {"total": 130, "undergraduate": 53, "public": 98},
    "广东": {"total": 160, "undergraduate": 67, "public": 103}, "广西": {"total": 87, "undergraduate": 38, "public": 69},
    "海南": {"total": 21, "undergraduate": 8, "public": 16}, "重庆": {"total": 70, "undergraduate": 28, "public": 53},
    "四川": {"total": 137, "undergraduate": 53, "public": 104}, "贵州": {"total": 77, "undergraduate": 29, "public": 62},
    "云南": {"total": 82, "undergraduate": 32, "public": 66}, "西藏": {"total": 7, "undergraduate": 4, "public": 7},
    "陕西": {"total": 97, "undergraduate": 58, "public": 78}, "甘肃": {"total": 50, "undergraduate": 22, "public": 43},
    "青海": {"total": 12, "undergraduate": 4, "public": 11}, "宁夏": {"total": 20, "undergraduate": 8, "public": 17},
    "新疆": {"total": 62, "undergraduate": 20, "public": 57},
}

CITY_POOL = {
    "北京": ["北京"], "天津": ["天津"], "上海": ["上海"], "重庆": ["重庆"], "河北": ["石家庄", "保定", "唐山", "廊坊", "邯郸"],
    "山西": ["太原", "大同", "临汾", "长治"], "内蒙古": ["呼和浩特", "包头", "赤峰", "通辽"], "辽宁": ["沈阳", "大连", "鞍山", "锦州"],
    "吉林": ["长春", "吉林", "延边"], "黑龙江": ["哈尔滨", "大庆", "齐齐哈尔", "牡丹江"], "江苏": ["南京", "苏州", "无锡", "徐州", "南通"],
    "浙江": ["杭州", "宁波", "温州", "金华", "绍兴"], "安徽": ["合肥", "芜湖", "马鞍山", "安庆"], "福建": ["福州", "厦门", "泉州", "漳州"],
    "江西": ["南昌", "赣州", "九江", "景德镇"], "山东": ["济南", "青岛", "烟台", "潍坊", "淄博"], "河南": ["郑州", "洛阳", "开封", "新乡", "南阳"],
    "湖北": ["武汉", "宜昌", "襄阳", "黄石"], "湖南": ["长沙", "湘潭", "衡阳", "株洲"], "广东": ["广州", "深圳", "珠海", "佛山", "东莞"],
    "广西": ["南宁", "桂林", "柳州", "北海"], "海南": ["海口", "三亚"], "四川": ["成都", "绵阳", "德阳", "南充", "宜宾"],
    "贵州": ["贵阳", "遵义", "安顺"], "云南": ["昆明", "大理", "曲靖"], "西藏": ["拉萨", "林芝"], "陕西": ["西安", "咸阳", "宝鸡", "渭南"],
    "甘肃": ["兰州", "天水", "酒泉"], "青海": ["西宁", "海东"], "宁夏": ["银川", "石嘴山"], "新疆": ["乌鲁木齐", "石河子", "喀什"]
}

FAMOUS = {
    "北京": ["北京大学", "清华大学", "中国人民大学", "北京师范大学", "北京航空航天大学", "北京理工大学", "中国农业大学", "中央民族大学", "中国科学院大学", "北京邮电大学"],
    "上海": ["复旦大学", "上海交通大学", "同济大学", "华东师范大学", "上海财经大学", "上海大学", "上海科技大学"],
    "江苏": ["南京大学", "东南大学", "苏州大学", "南京航空航天大学", "南京理工大学", "河海大学", "南京师范大学"],
    "湖北": ["武汉大学", "华中科技大学", "武汉理工大学", "华中师范大学", "华中农业大学", "中南财经政法大学"],
    "陕西": ["西安交通大学", "西北工业大学", "西北农林科技大学", "西北大学", "西安电子科技大学", "陕西师范大学"],
    "四川": ["四川大学", "电子科技大学", "西南交通大学", "西南财经大学", "四川农业大学", "成都理工大学"],
    "广东": ["中山大学", "华南理工大学", "暨南大学", "华南师范大学", "广州医科大学", "南方科技大学"],
    "浙江": ["浙江大学", "宁波大学"], "安徽": ["中国科学技术大学", "安徽大学", "合肥工业大学"], "福建": ["厦门大学", "福州大学"],
    "山东": ["山东大学", "中国海洋大学", "中国石油大学（华东）"], "湖南": ["湖南大学", "中南大学", "湖南师范大学", "湘潭大学", "国防科技大学"],
    "天津": ["南开大学", "天津大学", "天津医科大学"], "辽宁": ["大连理工大学", "东北大学", "辽宁大学", "大连海事大学"],
    "吉林": ["吉林大学", "东北师范大学", "延边大学"], "黑龙江": ["哈尔滨工业大学", "哈尔滨工程大学", "东北林业大学", "东北农业大学"],
    "河南": ["郑州大学"], "重庆": ["重庆大学", "西南大学"], "甘肃": ["兰州大学"], "新疆": ["新疆大学", "石河子大学"],
    "云南": ["云南大学"], "广西": ["广西大学"], "贵州": ["贵州大学"], "海南": ["海南大学"], "山西": ["山西大学", "太原理工大学"],
    "内蒙古": ["内蒙古大学"], "河北": ["河北工业大学"], "青海": ["青海大学"], "宁夏": ["宁夏大学"], "西藏": ["西藏大学"], "江西": ["南昌大学"]
}


def normalize_city(value: str) -> str:
    text = "未知" if pd.isna(value) else str(value).strip()
    return re.sub(r"(市|地区|自治州|盟)$", "", text)


def normalize_nature(remark: str) -> str:
    text = "" if pd.isna(remark) else str(remark)
    if "民办" in text:
        return "民办"
    if "合作办学" in text or "境外" in text:
        return "中外合作/其他"
    return "公办"


def infer_school_type(name: str) -> str:
    rules = [("师范", "师范"), ("医", "医药"), ("财经", "财经"), ("农业", "农林"), ("林", "农林"), ("政法", "政法"), ("艺术", "艺术"), ("体育", "体育"), ("理工", "理工"), ("工业", "理工"), ("科技", "理工"), ("交通", "理工"), ("职业", "职业技术")]
    for keyword, school_type in rules:
        if keyword in name:
            return school_type
    return "综合"


def find_moe_xls_url(page_html: str, base_url: str) -> str:
    soup = BeautifulSoup(page_html, "lxml")
    for a in soup.find_all("a"):
        text = a.get_text(strip=True)
        href = a.get("href") or ""
        if "全国普通高等学校名单" in text and href.endswith(".xls"):
            return urljoin(base_url, href)
    raise ValueError("未在教育部页面找到全国普通高等学校名单 xls 附件")


def parse_moe_xls(content: bytes, source_url: str) -> pd.DataFrame:
    raw = pd.read_excel(BytesIO(content), header=2)
    rows: List[dict] = []
    current_province = "未知"
    crawl_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for _, row in raw.iterrows():
        serial = row.get("序号")
        school_name = row.get("学校名称")
        if pd.isna(school_name):
            section = "" if pd.isna(serial) else str(serial).strip()
            match = re.match(r"(.+?)[（(]\d+所[）)]", section)
            if match:
                current_province = match.group(1).replace("省", "").replace("市", "").replace("自治区", "").replace("维吾尔", "").replace("壮族", "").replace("回族", "")
            continue
        if pd.isna(serial) or not str(serial).strip().replace(".0", "").isdigit():
            continue
        level = str(row.get("办学层次", "未知")).strip()
        rows.append({
            "school_id": int(float(serial)),
            "school_name": str(school_name).strip(),
            "school_code": str(int(float(row.get("学校标识码")))) if pd.notna(row.get("学校标识码")) else "",
            "province": current_province,
            "city": normalize_city(row.get("所在地")),
            "education_level": "高职专科" if "专科" in level else level,
            "nature": normalize_nature(row.get("备注")),
            "school_type": infer_school_type(str(school_name)),
            "supervisor": "" if pd.isna(row.get("主管部门")) else str(row.get("主管部门")).strip(),
            "remark": "" if pd.isna(row.get("备注")) else str(row.get("备注")).strip(),
            "source_url": source_url,
            "crawl_time": crawl_time,
        })
    df = pd.DataFrame(rows)
    if len(df) < 2500 or df["province"].nunique() < 31:
        raise ValueError(f"教育部名单解析异常：records={len(df)}, provinces={df['province'].nunique() if not df.empty else 0}")
    return df


def crawl_moe_official() -> pd.DataFrame:
    headers = {"User-Agent": "Mozilla/5.0 AppleWebKit/537.36 Chrome/124 Safari/537.36"}
    page_resp = requests.get(MOE_PAGE_URL, headers=headers, timeout=30)
    page_resp.raise_for_status()
    page_resp.encoding = "utf-8"
    xls_url = find_moe_xls_url(page_resp.text, page_resp.url)
    xls_resp = requests.get(xls_url, headers=headers, timeout=60)
    xls_resp.raise_for_status()
    MOE_XLS_FILE.write_bytes(xls_resp.content)
    df = parse_moe_xls(xls_resp.content, xls_url)
    save_csv(df, RAW_FILE)
    write_json({"mode": "moe_official_2024", "source_page": MOE_PAGE_URL, "source_xls": xls_url, "records": len(df), "province_count": int(df["province"].nunique()), "updated_at": datetime.now().isoformat()}, STATE_FILE)
    return df


def build_demo_raw_data() -> pd.DataFrame:
    rows: List[dict] = []
    school_id = 1
    types = ["综合", "理工", "师范", "医药", "财经", "农林", "艺术", "政法"]
    random.seed(42)
    for province, counts in BASE_PROVINCE_COUNTS.items():
        famous = FAMOUS.get(province, [])
        city_pool = CITY_POOL[province]
        for idx in range(counts["total"]):
            if idx < len(famous):
                name, level, nature = famous[idx], "本科", "公办"
            else:
                suffix = "大学" if idx < counts["undergraduate"] else "职业技术学院"
                name = f"{province}{city_pool[idx % len(city_pool)]}第{idx + 1}所{suffix}"
                level = "本科" if idx < counts["undergraduate"] else "高职专科"
                nature = "公办" if idx < counts["public"] else "民办"
            rows.append({"school_id": school_id, "school_name": name, "province": province, "city": city_pool[idx % len(city_pool)], "education_level": level, "nature": nature, "school_type": types[idx % len(types)], "source_url": "local_demo_cache", "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
            school_id += 1
    return pd.DataFrame(rows)


def crawl_gaokao(max_pages: int = 3, delay_min: float = 1.0, delay_max: float = 2.0) -> pd.DataFrame:
    headers = {"User-Agent": "Mozilla/5.0 AppleWebKit/537.36 Chrome/124 Safari/537.36"}
    failed_pages = []
    for page in range(1, max_pages + 1):
        try:
            resp = requests.get(GAOKAO_URL, params={"page": page}, headers=headers, timeout=10)
            resp.raise_for_status()
            text = BeautifulSoup(resp.text, "lxml").get_text(" ", strip=True)
            if not text or "大学" not in text:
                failed_pages.append({"page": page, "reason": "页面未解析到学校文本，可能为 JS 渲染或反爬"})
            time.sleep(random.uniform(delay_min, delay_max))
        except Exception as exc:
            failed_pages.append({"page": page, "reason": str(exc)})
    if failed_pages:
        save_csv(pd.DataFrame(failed_pages), FAILED_FILE)
    return pd.DataFrame()


def get_raw_data(use_cache: bool = True, crawl: bool = False) -> pd.DataFrame:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if crawl:
        try:
            return crawl_moe_official()
        except Exception as exc:
            crawl_gaokao()
            write_json({"mode": "official_failed", "error": str(exc), "updated_at": datetime.now().isoformat()}, STATE_FILE)
    if use_cache and RAW_FILE.exists():
        return pd.read_csv(RAW_FILE)
    demo_df = build_demo_raw_data()
    save_csv(demo_df, RAW_FILE)
    write_json({"mode": "demo_cache", "records": len(demo_df), "updated_at": datetime.now().isoformat()}, STATE_FILE)
    return demo_df


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--crawl", action="store_true", help="联网下载教育部 2024 官方全国普通高校名单")
    parser.add_argument("--use-cache", action="store_true", help="使用 data/raw/universities_raw.csv 缓存")
    args = parser.parse_args()
    df = get_raw_data(use_cache=args.use_cache, crawl=args.crawl)
    print(f"原始高校记录数: {len(df)}")
    print(f"输出文件: {RAW_FILE}")


if __name__ == "__main__":
    main()
