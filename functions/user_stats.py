from datetime import datetime
from collections import Counter
from statistics import stdev

import numpy as np

from functions.data_processor import (
    CLUSTER_AVERAGES, CLUSTER_WEEKLY_PROFILE,
    scaler, kmeans, cluster_to_persona,
)
from constants.content_types import CONTENT_TYPES
from constants.revision_topics import REVISION_TOPICS


def compute_user_stats(user_log):
    """Compute features from user_log matching OULAD feature structure."""
    if not user_log:
        return None

    weekly = Counter()
    content_types = Counter()
    quiz_scores = []
    active_days = set()

    for entry in user_log:
        weekly[entry["week"]] += 1
        content_types[entry["type"]] += 1
        active_days.add(entry["timestamp"].strftime("%Y-%m-%d"))
        if entry.get("score") is not None:
            quiz_scores.append(entry["score"])

    weeks = sorted(weekly.keys())
    click_counts = [weekly[w] for w in weeks]

    total_clicks = sum(click_counts)
    active_weeks = len(weeks)
    mean_weekly = total_clicks / active_weeks if active_weeks > 0 else 0
    std_weekly = stdev(click_counts) if len(click_counts) > 1 else 0.0
    early_engagement = sum(weekly[w] for w in weeks if w <= 4)
    avg_score = sum(quiz_scores) / len(quiz_scores) if quiz_scores else 0.0

    # Streak (consecutive calendar days)
    sorted_days = sorted(active_days)
    best_streak = 0
    if sorted_days:
        current = 1
        best_streak = 1
        for i in range(1, len(sorted_days)):
            d1 = datetime.strptime(sorted_days[i - 1], "%Y-%m-%d")
            d2 = datetime.strptime(sorted_days[i], "%Y-%m-%d")
            if (d2 - d1).days == 1:
                current += 1
                best_streak = max(best_streak, current)
            else:
                current = 1

    # Classify against OULAD clusters
    feature_vector = np.array([[total_clicks, active_weeks, mean_weekly, std_weekly, early_engagement, avg_score]])
    scaled = scaler.transform(feature_vector)
    cluster = int(kmeans.predict(scaled)[0])
    persona = cluster_to_persona[cluster]
    cluster_avg = CLUSTER_AVERAGES[persona]

    peer_avg_clicks = cluster_avg["total_clicks"]
    peer_diff_pct = round((total_clicks - peer_avg_clicks) / peer_avg_clicks * 100) if peer_avg_clicks > 0 else 0

    return {
        "total_clicks": total_clicks,
        "active_weeks": active_weeks,
        "mean_weekly_clicks": round(mean_weekly, 1),
        "std_weekly_clicks": round(std_weekly, 1),
        "early_engagement": early_engagement,
        "avg_score": round(avg_score, 1),
        "persona": persona,
        "cluster_avg": cluster_avg,
        "peer_diff_pct": peer_diff_pct,
        "peer_diff_direction": "higher" if peer_diff_pct >= 0 else "lower",
        "streak": best_streak,
        "weeks": [f"Week {w}" for w in weeks],
        "clicks": click_counts,
        "content_types": dict(content_types),
        "cluster_weekly_profile": CLUSTER_WEEKLY_PROFILE[persona],
    }


def get_user_badges(student_stats, interaction_logs):
    badges = []

    early_clicks = sum(1 for log in interaction_logs if log['date'] <= 28)
    if early_clicks > 50:
        badges.append({"name": "Early Bird", "icon": "zap", "desc": "Strong start in the first 4 weeks!"})

    types_visited = set(log['activity_type'] for log in interaction_logs)
    if len(types_visited) >= 4:
        badges.append({"name": "Deep Diver", "icon": "compass", "desc": "Explored all resource categories!"})

    return badges


def group_resources_by_type():
    """Group revision topic resources by content type, sorted by CONTENT_TYPES order."""
    grouped = {}
    for topic in REVISION_TOPICS:
        for r in topic["resources"]:
            grouped.setdefault(r["type"], []).append({
                **r, "week": topic["week"], "topic": topic["topic"],
            })

    type_order = list(CONTENT_TYPES.keys())
    return sorted(grouped.items(), key=lambda x: type_order.index(x[0]) if x[0] in type_order else 999)


def find_resource(content_type, week):
    """Find a specific resource by type and week."""
    for topic in REVISION_TOPICS:
        if topic["week"] == week:
            for r in topic["resources"]:
                if r["type"] == content_type:
                    return r, topic["topic"]
            return None, topic["topic"]
    return None, ""

