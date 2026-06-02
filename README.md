# 中国高等院校教育资源区域分布分析研究

本项目用于完成计算机专业期中大作业，围绕中国大陆普通高等院校教育资源的区域分布进行数据采集、清洗、统计分析、机器学习聚类和可视化展示。

## 运行方式

```bash
pip install -r requirements.txt
python main.py --use-cache
```

如果希望重新联网下载教育部 2024 年全国普通高等学校官方名单：

```bash
python main.py --crawl
```

如果希望复现已有缓存数据：

```bash
python main.py --use-cache
```

项目保留 `gaokao.cn` 页面探测和本地演示数据回退机制，避免网络不可用或目标站反爬导致全流程中断。

## 数据口径

- 研究范围：中国大陆普通高等学校，不包含港澳台高校；教育部 2024 年全国普通高等学校名单作为主体数据源。
- 双一流：采用 2022 年第二轮“双一流”建设高校名单口径；对于不在教育部普通高校名单中但属于 985/双一流口径的军队院校，作为优质资源分析口径补充记录。
- 985/211：采用历史固定名单。
- 人口数据：采用第七次全国人口普查 2020 年常住人口数据。
- 城市群：京津冀、长三角、粤港澳大湾区大陆九市、成渝城市群，具体名单见 `config/city_clusters.json`。

## 项目结构

```text
config/             省份标准化、区域划分、城市群、优质高校名单、人口数据
data/raw/           原始数据与爬虫状态
data/interim/       中间清洗数据
data/processed/     清洗后数据、汇总表、统计指标、机器学习结果
src/                爬虫、清洗、统计、机器学习、可视化代码
figures/            地图、统计图和机器学习图表
report/             报告模板与最终报告
main.py             一键运行入口
```

## 主要输出

- `data/raw/universities_raw.csv`
- `data/processed/universities_clean.csv`
- `data/processed/province_summary.csv`
- `data/processed/region_summary.csv`
- `data/processed/city_summary.csv`
- `data/processed/inequality_metrics.csv`
- `data/processed/ml_cluster_result.csv`
- `data/processed/data_quality_report.csv`
- `figures/maps/*.html`
- `figures/charts/*.png`
- `figures/ml/*.png`

## 方法说明

项目实现以下分析：

1. 高校数量省际分布；
2. 本科与高职专科结构；
3. 公办与民办结构；
4. 双一流、985、211 优质资源分布；
5. 东部、中部、西部、东北四大区域比较；
6. 基尼系数、泰尔指数、HHI、变异系数等均衡性指标；
7. 常住人口与高校资源适配性；
8. 城市群和中心城市集聚分析；
9. KMeans 聚类与 PCA 可视化机器学习加分项。

## 注意事项

当前版本已经支持联网下载教育部 2024 年全国普通高等学校名单作为主体数据源，并保留本地缓存机制，便于在无网络或目标网站反爬情况下完整运行分析流程。若需要重新采集官方数据，可运行 `python main.py --crawl`；若需要复现已有结果，可运行 `python main.py --use-cache`。




教育部官方高校名单网页
        ↓
爬虫模块 src/crawler.py
        ↓
下载教育部 2024 全国普通高等学校名单 Excel
        ↓
解析 Excel，提取学校名称、省份、城市、办学层次、主管部门、备注等字段
        ↓
保存原始数据 data/raw/universities_raw.csv
        ↓
数据清洗模块 src/clean.py
        ↓
省份标准化、城市标准化、港澳台过滤、办学层次统一、办学性质识别
        ↓
补充国防科技大学等优质资源口径记录
        ↓
生成 985、211、双一流标签
        ↓
保存清洗数据 data/processed/universities_clean.csv
        ↓
统计分析模块 src/analysis.py
        ↓
生成省级汇总、区域汇总、城市汇总、城市群汇总
        ↓
计算高校总数、本科数量、高职专科数量、公办数量、民办数量、双一流数量等指标
        ↓
统计指标模块 src/stats_metrics.py
        ↓
计算基尼系数、泰尔指数、HHI、变异系数、洛伦兹曲线数据
        ↓
质量检查模块 src/quality.py
        ↓
检查字段完整性、重复记录、985/211/双一流标记数量、省级覆盖率
        ↓
机器学习模块 src/ml.py
        ↓
构造省级特征，标准化，KMeans 聚类，PCA 降维，可视化聚类结果
        ↓
可视化模块 src/visualize.py
        ↓
生成地图、柱状图、堆叠图、散点图、洛伦兹曲线、城市群图、聚类图
        ↓
输出数据、图表和报告材料