"""
- Serveur web du dashboard AI Jobs Market.
- Le CSV est chargé UNE fois au démarrage du processus
"""

import json
import logging
import os
import socket
import time
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, g, jsonify, render_template, request

import analytics

# Configuration (variables d'environnement, injectees plus tard par Kubernetes)
DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data" / "ai_jobs_market_2025_2026.csv"
DATA_PATH = os.getenv("DATA_PATH", str(DEFAULT_DATA))
APP_TITLE = os.getenv("APP_TITLE", "AI Jobs Market Dashboard")      # ConfigMap
APP_VERSION = os.getenv("APP_VERSION", "1.0")                       # rolling update
CLUSTER_NAME = os.getenv("CLUSTER_NAME", "local")
POD_NAME = os.getenv("POD_NAME", socket.gethostname())
NODE_NAME = os.getenv("NODE_NAME", "local")
LOG_HEALTH = os.getenv("LOG_HEALTH", "1") == "1"

app = Flask(__name__)

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("ai-jobs")


# Chargement unique
df = analytics.load_data(DATA_PATH)

OPTIONS = analytics.filter_options(df)

log.info(json.dumps({"event": "data_loaded", "rows": len(df), "path": DATA_PATH}))


def infra():
    return {"cluster": CLUSTER_NAME, "pod": POD_NAME, "node": NODE_NAME,
            "version": APP_VERSION}



# DataFrame filtre selon ?country=...&job_category=... (vide = tout)
def filtered():
    country = request.args.get("country", "").strip() or None
    category = request.args.get("job_category", "").strip() or None
    
    return analytics.apply_filters(df, country, category), {
        "country": country, "job_category": category}



# Logs structures : une ligne JSON par requete
@app.before_request
def start_timer():
    g.start = time.perf_counter()



@app.after_request
def log_request(response):
    response.headers["X-Served-By"] = f"{CLUSTER_NAME}/{POD_NAME}/{NODE_NAME}"
    
    if request.path.startswith("/static"):
        return response
    
    if request.path == "/health" and not LOG_HEALTH:
        return response
    
    duration_ms = (time.perf_counter() - g.get("start", time.perf_counter())) * 1000
    
    log.info(json.dumps({
        "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "method": request.method,
        "route": request.path,
        "query": request.query_string.decode() or None,
        "status": response.status_code,
        "duration_ms": round(duration_ms, 1),
        "cluster": CLUSTER_NAME,
        "pod": POD_NAME,
        "node": NODE_NAME,
    }))
    
    return response



@app.errorhandler(ValueError)
def bad_filter(err):
    return jsonify({"error": str(err), "allowed": OPTIONS}), 400



# Routes
@app.get("/health")
def health():
    return {"status": "ok"}, 200



@app.get("/api/infra")
def api_infra():
    return jsonify(infra())



@app.get("/api/filters")
def api_filters():
    return jsonify(OPTIONS)



@app.get("/api/stats")
def api_stats():
    data, filters = filtered()
    return jsonify({"filters": filters, "stats": analytics.global_stats(data),
                    "served_by": infra()})



@app.get("/api/charts")
def api_charts():
    data, filters = filtered()
    return jsonify({
        "filters": filters,
        "salary_by_category": analytics.salary_by_category(data),
        "top_countries": analytics.top_countries(data),
        "top_skills": analytics.top_skills(data),
        "demand_by_category": analytics.demand_by_category(data),
        "remote_breakdown": analytics.remote_breakdown(data),
        "llm_premium": analytics.llm_premium(data),
    })



@app.get("/api/jobs")
def api_jobs():
    data, filters = filtered()
    try:
        limit = max(1, min(int(request.args.get("limit", 25)), 200))
    except ValueError:
        limit = 25
    return jsonify({"filters": filters, "total": int(len(data)),
                    "jobs": analytics.jobs_sample(data, limit)})



@app.get("/")
def index():
    return render_template("index.html", title=APP_TITLE, infra=infra(),
                           options=OPTIONS)



if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8000)), debug=True)
