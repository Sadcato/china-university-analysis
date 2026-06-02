import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.paths import ML_FIGURES_DIR, PROCESSED_DIR
from src.utils import COLOR_PRIMARY, COLOR_SECONDARY, PALETTE, save_csv, setup_chinese_font

import matplotlib.pyplot as plt
import seaborn as sns

PROVINCE_FILE = PROCESSED_DIR / "province_summary.csv"
CLUSTER_FILE = PROCESSED_DIR / "ml_cluster_result.csv"
METRICS_FILE = PROCESSED_DIR / "ml_model_metrics.csv"

FEATURES = [
    "total_universities",
    "undergraduate_ratio",
    "private_ratio",
    "double_first_class_count",
    "count_985",
    "count_211",
    "universities_per_10m_people",
    "elite_per_10m_people",
]


def run_ml(k: int | None = None, random_state: int = 42) -> dict:
    setup_chinese_font()
    province = pd.read_csv(PROVINCE_FILE)
    data = province[FEATURES].fillna(0)
    scaler = StandardScaler()
    x = scaler.fit_transform(data)

    metrics_rows = []
    max_k = min(6, len(province) - 1)
    for kk in range(2, max_k + 1):
        model = KMeans(n_clusters=kk, random_state=random_state, n_init=20)
        labels = model.fit_predict(x)
        score = silhouette_score(x, labels)
        metrics_rows.append({"k": kk, "sse": model.inertia_, "silhouette_score": score})
    metrics = pd.DataFrame(metrics_rows)
    selected_k = k or int(metrics.sort_values("silhouette_score", ascending=False).iloc[0]["k"])

    model = KMeans(n_clusters=selected_k, random_state=random_state, n_init=20)
    labels = model.fit_predict(x)
    pca = PCA(n_components=2, random_state=random_state)
    pcs = pca.fit_transform(x)

    result = province.copy()
    result["cluster"] = labels
    result["pc1"] = pcs[:, 0]
    result["pc2"] = pcs[:, 1]
    save_csv(result, CLUSTER_FILE)

    metrics["selected"] = metrics["k"] == selected_k
    metrics.loc[len(metrics)] = {
        "k": "pca_explained_variance_pc1",
        "sse": pca.explained_variance_ratio_[0],
        "silhouette_score": np.nan,
        "selected": False,
    }
    metrics.loc[len(metrics)] = {
        "k": "pca_explained_variance_pc2",
        "sse": pca.explained_variance_ratio_[1],
        "silhouette_score": np.nan,
        "selected": False,
    }
    save_csv(metrics, METRICS_FILE)

    ML_FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    metric_plot_df = pd.DataFrame(metrics_rows)
    fig, ax = plt.subplots(figsize=(8, 5), dpi=160)
    ax.plot(metric_plot_df["k"], metric_plot_df["sse"], marker="o", color=COLOR_PRIMARY)
    ax.set_title("KMeans 肘部法：不同 K 值 SSE")
    ax.set_xlabel("聚类数 K")
    ax.set_ylabel("SSE")
    fig.tight_layout()
    fig.savefig(ML_FIGURES_DIR / "kmeans_elbow.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5), dpi=160)
    sns.barplot(data=pd.DataFrame(metrics_rows), x="k", y="silhouette_score", color=COLOR_SECONDARY, ax=ax)
    ax.set_title("不同 K 值轮廓系数")
    ax.set_xlabel("聚类数 K")
    ax.set_ylabel("Silhouette Score")
    fig.tight_layout()
    fig.savefig(ML_FIGURES_DIR / "kmeans_silhouette.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 6), dpi=160)
    sns.scatterplot(data=result, x="pc1", y="pc2", hue="cluster", palette="Set2", s=90, ax=ax)
    for _, row in result.iterrows():
        ax.text(row["pc1"], row["pc2"], row["province"], fontsize=8)
    ax.set_title(f"省域高等教育资源 KMeans 聚类 PCA 可视化（K={selected_k}）")
    ax.set_xlabel(f"PC1 ({pca.explained_variance_ratio_[0]:.1%})")
    ax.set_ylabel(f"PC2 ({pca.explained_variance_ratio_[1]:.1%})")
    fig.tight_layout()
    fig.savefig(ML_FIGURES_DIR / "pca_cluster.png")
    plt.close(fig)

    return {"result": result, "metrics": metrics, "selected_k": selected_k}
