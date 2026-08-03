from datetime import datetime

from flask import Flask, render_template, request, jsonify

from functions.data_processor import (
    STUDENTS, STUDENT_IDS, MODULE, PRESENTATION,
    SIMULATED_CURRENT_DAY, SIMULATED_NEXT_TMA,
)
from functions.user_stats import compute_user_stats, group_resources_by_type, find_resource
from constants.content_types import CONTENT_TYPES
from constants.personas import PERSONAS

app = Flask(__name__)

USER_LOG = []


# --- API ---

@app.route("/api/track", methods=["POST"])
def api_track():
    data = request.get_json()
    USER_LOG.append({
        "type": data.get("type", "unknown"),
        "week": int(data.get("week", 0)),
        "timestamp": datetime.now(),
        "score": data.get("score"),
    })
    return jsonify({"ok": True, "total": len(USER_LOG)})


@app.route("/api/reset", methods=["POST"])
def api_reset():
    USER_LOG.clear()
    return jsonify({"ok": True})


# --- Pages ---

@app.route("/")
def dashboard():
    student_id = request.args.get("student_id", None, type=int)
    user_stats = compute_user_stats(USER_LOG)

    oulad_student = None
    if student_id and student_id in STUDENTS:
        oulad_student = STUDENTS[student_id]

    days_until = max(0, SIMULATED_NEXT_TMA["date"] - SIMULATED_CURRENT_DAY)

    badges = []

    if len(USER_LOG) > 0:
        badges.append({
            "name": "Early Bird",
            "icon": "zap",
            "desc": "Strong start with active VLE engagement!"
        })

    if len(USER_LOG) >= 5:
        badges.append({
            "name": "Deep Diver",
            "icon": "compass",
            "desc": "Explored multiple resource categories!"
        })

        current_streak = user_stats.get("streak", 0) if user_stats else 0
        if current_streak >= 3:
            badges.append({
                "name": "Steady Hand",
                "icon": "flame",
                "desc": f"Maintained a {current_streak}-day study streak!"
            })

    return render_template(
        "dashboard.html",
        student_id=student_id,
        student_ids=STUDENT_IDS,
        module_name=MODULE,
        presentation=PRESENTATION,
        user_stats=user_stats,
        oulad_student=oulad_student,
        persona_descriptions=PERSONAS,
        next_tma=SIMULATED_NEXT_TMA,
        days_until_tma=days_until,
    )


@app.route("/revise")
def revise():
    return render_template(
        "revise.html",
        module_name=MODULE,
        presentation=PRESENTATION,
        grouped_resources=group_resources_by_type(),
        content_types=CONTENT_TYPES,
        user_stats=compute_user_stats(USER_LOG),
        total_interactions=len(USER_LOG),
    )


@app.route("/content")
def content():
    content_type = request.args.get("type", "")
    week = request.args.get("week", 0, type=int)
    resource, topic_name = find_resource(content_type, week)

    return render_template(
        "content.html",
        content_type=content_type,
        content_info=CONTENT_TYPES.get(content_type, {}),
        resource=resource,
        week=week,
        topic_name=topic_name,
    )


if __name__ == "__main__":
    app.run(debug=True)
