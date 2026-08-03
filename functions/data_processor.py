import os
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
MODULE = "AAA"
PRESENTATION = "2013J"

# --- Load and filter CSVs ---
student_vle = pd.read_csv(os.path.join(DATA_DIR, "studentVle.csv"))
student_vle = student_vle[
    (student_vle.code_module == MODULE) & (student_vle.code_presentation == PRESENTATION)
]

student_info = pd.read_csv(os.path.join(DATA_DIR, "studentInfo.csv"))
student_info = student_info[
    (student_info.code_module == MODULE) & (student_info.code_presentation == PRESENTATION)
]

assessments = pd.read_csv(os.path.join(DATA_DIR, "assessments.csv"))
assessments = assessments[
    (assessments.code_module == MODULE) & (assessments.code_presentation == PRESENTATION)
]

student_assessment = pd.read_csv(os.path.join(DATA_DIR, "studentAssessment.csv"))
student_assessment = student_assessment[
    student_assessment.id_assessment.isin(assessments.id_assessment)
]

# --- Weekly VLE clicks per student ---
student_vle["week"] = student_vle["date"] // 7 + 1

weekly_clicks = (
    student_vle.groupby(["id_student", "week"])["sum_click"]
    .sum()
    .reset_index()
)

# --- Feature engineering for clustering ---
FEATURE_COLS = [
    "total_clicks", "active_weeks", "mean_weekly_clicks",
    "std_weekly_clicks", "early_engagement", "avg_score",
]

features = weekly_clicks.groupby("id_student").agg(
    total_clicks=("sum_click", "sum"),
    active_weeks=("week", "nunique"),
    mean_weekly_clicks=("sum_click", "mean"),
    std_weekly_clicks=("sum_click", "std"),
).fillna(0)

early = weekly_clicks[weekly_clicks.week <= 4]
early_engagement = early.groupby("id_student")["sum_click"].sum().rename("early_engagement")
features = features.join(early_engagement, how="left").fillna(0)

avg_scores = (
    student_assessment.groupby("id_student")["score"]
    .mean()
    .rename("avg_score")
)
features = features.join(avg_scores, how="left").fillna(0)

# --- K-Means clustering (k=4) ---
X = features[FEATURE_COLS].values
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
features["cluster"] = kmeans.fit_predict(X_scaled)

# Map clusters to persona names by sorting on total_clicks centre
total_clicks_idx = FEATURE_COLS.index("total_clicks")
cluster_order = np.argsort(kmeans.cluster_centers_[:, total_clicks_idx])
PERSONA_NAMES = ["Disengaged Learner", "Late Starter", "Consistent Learner", "Power User"]
cluster_to_persona = {int(cluster_order[i]): PERSONA_NAMES[i] for i in range(4)}

features["persona"] = features["cluster"].map(cluster_to_persona)

# --- Per-cluster feature averages (for benchmarking) ---
CLUSTER_AVERAGES = {}
for cluster_id, persona_name in cluster_to_persona.items():
    cluster_data = features[features.cluster == cluster_id]
    CLUSTER_AVERAGES[persona_name] = {
        col: round(float(cluster_data[col].mean()), 1) for col in FEATURE_COLS
    }

# --- Per-cluster weekly click profile ---
CLUSTER_WEEKLY_PROFILE = {}
for cluster_id, persona_name in cluster_to_persona.items():
    cluster_students = features[features.cluster == cluster_id].index
    cluster_weekly = weekly_clicks[weekly_clicks.id_student.isin(cluster_students)]
    profile = cluster_weekly.groupby("week")["sum_click"].mean()
    CLUSTER_WEEKLY_PROFILE[persona_name] = {
        "weeks": [f"Week {int(w)}" for w in profile.index],
        "clicks": [round(float(c), 1) for c in profile.values],
    }

# --- TMA list ---
tmas = assessments[assessments.assessment_type == "TMA"].sort_values("date")
TMA_LIST = [
    {"name": f"TMA{i:02d}", "date": int(row["date"]), "weight": int(row["weight"])}
    for i, (_, row) in enumerate(tmas.iterrows(), 1)
]

# --- Build per-student data dict (OULAD students for comparison) ---
info_lookup = student_info.set_index("id_student")
cluster_avg_clicks = features.groupby("cluster")["total_clicks"].mean().to_dict()

STUDENTS = {}
for sid in features.index:
    row = features.loc[sid]
    cluster = int(row["cluster"])

    sw = weekly_clicks[weekly_clicks.id_student == sid].sort_values("week")

    peer_avg = cluster_avg_clicks[cluster]
    student_total = float(row["total_clicks"])
    peer_diff_pct = round((student_total - peer_avg) / peer_avg * 100) if peer_avg > 0 else 0

    STUDENTS[int(sid)] = {
        "persona": row["persona"],
        "weeks": [f"Week {int(w)}" for w in sw.week],
        "clicks": [int(c) for c in sw.sum_click],
        "avg_score": round(float(row["avg_score"]), 1),
        "total_clicks": int(student_total),
        "peer_diff_pct": peer_diff_pct,
        "peer_diff_direction": "higher" if peer_diff_pct >= 0 else "lower",
        "final_result": info_lookup.loc[sid, "final_result"] if sid in info_lookup.index else "Unknown",
    }

STUDENT_IDS = sorted(STUDENTS.keys())

# Simulated module timeline
SIMULATED_CURRENT_DAY = 60
SIMULATED_NEXT_TMA = TMA_LIST[2] if len(TMA_LIST) > 2 else TMA_LIST[-1]
