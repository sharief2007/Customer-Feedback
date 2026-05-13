import os
import csv
import json
from datetime import datetime

from flask import Flask, flash, redirect, render_template, request, session, url_for

app = Flask(__name__)
# Required for signed sessions (set FLASK_SECRET_KEY in production).
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-me")

# Static demo credentials: only this user may sign in.
VALID_USERNAME = "masood"
VALID_PASSWORD = "1234"

DATASET_PATH = os.path.join(os.path.dirname(__file__), "dataset.csv")
_CACHE = {"mtime": None, "dashboard": None}


def _safe_int(value: str, default: int = 0) -> int:
    try:
        return int(float(value))
    except Exception:
        return default


def _safe_float(value: str, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def build_dashboard_data() -> dict:
    """
    Load the CSV dataset and compute dashboard KPIs + chart series.
    Cached by file mtime to keep requests fast.
    """
    try:
        mtime = os.path.getmtime(DATASET_PATH)
    except OSError:
        empty_kpis = {
            "total": 0,
            "positive": {"count": 0, "pct": 0.0},
            "neutral": {"count": 0, "pct": 0.0},
            "negative": {"count": 0, "pct": 0.0},
            "avg_rating": 0.0,
            "csat": 0.0,
        }
        return {
            "kpis": empty_kpis,
            "charts": {},
            "recent_feedback": [],
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "insights": {},
            "error": f"Dataset not found at {DATASET_PATH}",
        }

    if _CACHE["mtime"] == mtime and _CACHE["dashboard"]:
        return _CACHE["dashboard"]

    total = 0
    rating_sum = 0.0
    sentiment_counts = {"positive": 0, "neutral": 0, "negative": 0}
    platform_counts: dict[str, int] = {}
    category_counts: dict[str, int] = {}
    recent_rows: list[dict] = []
    # Trend: bin by sequential rows (pseudo time-series if dataset lacks date field).
    trend_bins = 12
    trend_pos = [0] * trend_bins
    trend_neu = [0] * trend_bins
    trend_neg = [0] * trend_bins

    with open(DATASET_PATH, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    total = len(rows)
    if total == 0:
        empty_kpis = {
            "total": 0,
            "positive": {"count": 0, "pct": 0.0},
            "neutral": {"count": 0, "pct": 0.0},
            "negative": {"count": 0, "pct": 0.0},
            "avg_rating": 0.0,
            "csat": 0.0,
        }
        data = {
            "kpis": empty_kpis,
            "charts": {},
            "recent_feedback": [],
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "insights": {},
        }
        _CACHE["mtime"] = mtime
        _CACHE["dashboard"] = data
        return data

    region_counts: dict[str, int] = {}
    gender_counts: dict[str, int] = {}
    age_group_counts: dict[str, int] = {}
    response_time_sum = 0.0
    complaints_yes = 0
    issues_unresolved = 0

    for idx, row in enumerate(rows):
        sentiment = (row.get("sentiment") or "").strip().lower()
        if sentiment in sentiment_counts:
            sentiment_counts[sentiment] += 1

        rating_sum += _safe_float(row.get("customer_rating") or "0", 0.0)

        platform = (row.get("platform") or "Unknown").strip()
        platform_counts[platform] = platform_counts.get(platform, 0) + 1

        category = (row.get("product_category") or "Unknown").strip()
        category_counts[category] = category_counts.get(category, 0) + 1

        region = (row.get("region") or "Unknown").strip()
        region_counts[region] = region_counts.get(region, 0) + 1

        gender = (row.get("gender") or "Unknown").strip().lower()
        gender_counts[gender] = gender_counts.get(gender, 0) + 1

        age_g = (row.get("age_group") or "Unknown").strip()
        age_group_counts[age_g] = age_group_counts.get(age_g, 0) + 1

        response_time_sum += _safe_float(row.get("response_time_hours") or "0", 0.0)
        if (row.get("complaint_registered") or "").strip().lower() == "yes":
            complaints_yes += 1
        if (row.get("issue_resolved") or "").strip().lower() == "no":
            issues_unresolved += 1

        # Trend binning by row index.
        b = min(int((idx / max(total - 1, 1)) * trend_bins), trend_bins - 1)
        if sentiment == "positive":
            trend_pos[b] += 1
        elif sentiment == "neutral":
            trend_neu[b] += 1
        elif sentiment == "negative":
            trend_neg[b] += 1

    # Recent feedback: take last 6 rows (or fewer) from dataset end.
    for row in rows[-6:][::-1]:
        recent_rows.append(
            {
                "sentiment": (row.get("sentiment") or "neutral").strip().lower(),
                "text": (row.get("review_text") or "").strip(),
                "platform": (row.get("platform") or "Unknown").strip(),
                "rating": _safe_int(row.get("customer_rating") or "0", 0),
                "response_time_hours": _safe_int(row.get("response_time_hours") or "0", 0),
            }
        )

    pos = sentiment_counts["positive"]
    neu = sentiment_counts["neutral"]
    neg = sentiment_counts["negative"]
    avg_rating = (rating_sum / total) if total else 0.0
    csat = (avg_rating / 5.0) * 100.0 if avg_rating else 0.0

    def pct(count: int) -> float:
        return (count / total) * 100.0 if total else 0.0

    # Top topics (product categories).
    top_topics = sorted(category_counts.items(), key=lambda kv: kv[1], reverse=True)[:5]
    top_topics_10 = sorted(category_counts.items(), key=lambda kv: kv[1], reverse=True)[:10]
    # Top sources (platform).
    top_sources = sorted(platform_counts.items(), key=lambda kv: kv[1], reverse=True)[:6]
    top_platforms_10 = sorted(platform_counts.items(), key=lambda kv: kv[1], reverse=True)[:10]

    avg_response_h = (response_time_sum / total) if total else 0.0
    top_regions = sorted(region_counts.items(), key=lambda kv: kv[1], reverse=True)[:8]

    labels = [f"Period {i+1}" for i in range(trend_bins)]

    data = {
        "kpis": {
            "total": total,
            "positive": {"count": pos, "pct": round(pct(pos), 1)},
            "neutral": {"count": neu, "pct": round(pct(neu), 1)},
            "negative": {"count": neg, "pct": round(pct(neg), 1)},
            "avg_rating": round(avg_rating, 2),
            "csat": round(csat, 1),
        },
        "charts": {
            "trend": {
                "labels": labels,
                "positive": trend_pos,
                "neutral": trend_neu,
                "negative": trend_neg,
            },
            "sentiment_distribution": {
                "labels": ["Positive", "Neutral", "Negative"],
                "values": [pos, neu, neg],
            },
            "sources": {
                "labels": [k for k, _ in top_sources],
                "values": [v for _, v in top_sources],
            },
            "topics": {
                "labels": [k.title() for k, _ in top_topics],
                "values": [v for _, v in top_topics],
            },
        },
        "recent_feedback": recent_rows,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "insights": {
            "avg_response_hours": round(avg_response_h, 1),
            "complaints_yes": complaints_yes,
            "issues_unresolved": issues_unresolved,
            "unique_platforms": len(platform_counts),
            "platforms_top10": [{"name": k, "count": v} for k, v in top_platforms_10],
            "topics_top10": [{"name": k.title(), "count": v} for k, v in top_topics_10],
            "regions_top": [{"name": k.title(), "count": v} for k, v in top_regions],
            "genders": [{"name": k.title(), "count": v} for k, v in sorted(gender_counts.items(), key=lambda x: -x[1])],
            "age_groups": [{"name": k, "count": v} for k, v in sorted(age_group_counts.items(), key=lambda x: -x[1])],
        },
    }

    _CACHE["mtime"] = mtime
    _CACHE["dashboard"] = data
    return data


@app.route("/")
def index():
    """
    Render the Customer Feedback Analytics landing page.
    """
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"], strict_slashes=False)
@app.route("/Login", methods=["GET", "POST"], strict_slashes=False)
def login():
    """
    Show login form (GET) or validate credentials (POST).
    Only username "masood" and password "1234" are accepted.
    """
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if username == VALID_USERNAME and password == VALID_PASSWORD:
            session["user"] = username
            return redirect(url_for("dashboard"))
        flash("Invalid username or password. Access denied.", "error")
        return render_template("login.html")

    if session.get("user"):
        return redirect(url_for("dashboard"))
    return render_template("login.html")


def _require_login():
    """Return username or None if not authenticated."""
    return session.get("user")


@app.route("/dashboard")
def dashboard():
    """
    Authenticated analytics dashboard (after successful login).
    """
    username = _require_login()
    if not username:
        return redirect(url_for("login"))
    dashboard_data = build_dashboard_data()
    return render_template(
        "dashboard.html",
        username=username,
        active_page="dashboard",
        dashboard_data_json=json.dumps(dashboard_data),
    )


@app.route("/feedback")
def page_feedback():
    """Summary: feedback volume and channels (dataset)."""
    username = _require_login()
    if not username:
        return redirect(url_for("login"))
    data = build_dashboard_data()
    return render_template("summary_feedback.html", username=username, active_page="feedback", data=data)


@app.route("/sentiment")
def page_sentiment():
    """Summary: sentiment distribution and ratings."""
    username = _require_login()
    if not username:
        return redirect(url_for("login"))
    data = build_dashboard_data()
    return render_template("summary_sentiment.html", username=username, active_page="sentiment", data=data)


@app.route("/topics")
def page_topics():
    """Summary: product categories / topics."""
    username = _require_login()
    if not username:
        return redirect(url_for("login"))
    data = build_dashboard_data()
    return render_template("summary_topics.html", username=username, active_page="topics", data=data)


@app.route("/customers")
def page_customers():
    """Summary: regions and demographics."""
    username = _require_login()
    if not username:
        return redirect(url_for("login"))
    data = build_dashboard_data()
    return render_template("summary_customers.html", username=username, active_page="customers", data=data)


@app.route("/reports")
def page_reports():
    """Summary: export-oriented KPI snapshot."""
    username = _require_login()
    if not username:
        return redirect(url_for("login"))
    data = build_dashboard_data()
    return render_template("summary_reports.html", username=username, active_page="reports", data=data)


@app.route("/alerts")
def page_alerts():
    """Summary: complaints and risk signals."""
    username = _require_login()
    if not username:
        return redirect(url_for("login"))
    data = build_dashboard_data()
    return render_template("summary_alerts.html", username=username, active_page="alerts", data=data)


@app.route("/settings")
def page_settings():
    """Account and app preferences (static)."""
    username = _require_login()
    if not username:
        return redirect(url_for("login"))
    return render_template("summary_settings.html", username=username, active_page="settings")


@app.route("/logout")
def logout():
    """Clear session and return to login."""
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    # Development entry point (supports `python app.py`).
    app.run(debug=True, host="0.0.0.0")
