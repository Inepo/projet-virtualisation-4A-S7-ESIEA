from app import app

client = app.test_client()


def test_global_stats_match_subject():
    s = client.get("/api/stats").get_json()["stats"]
    assert s["jobs"] == 1500
    assert s["avg_salary"] == 194892.0
    assert round(s["avg_demand"], 1) == 87.5
    assert s["remote_pct"] == 75.4
    assert s["llm_pct"] == 21.8


def test_filter_country():
    s = client.get("/api/stats?country=France").get_json()["stats"]
    assert s["jobs"] == 66


def test_filter_both():
    data = client.get("/api/stats?country=USA&job_category=Research").get_json()
    assert data["filters"] == {"country": "USA", "job_category": "Research"}
    assert data["stats"]["jobs"] > 0


def test_empty_filter_means_all():
    s = client.get("/api/stats?country=&job_category=").get_json()["stats"]
    assert s["jobs"] == 1500


def test_unknown_filter_returns_400():
    r = client.get("/api/stats?country=Atlantis")
    assert r.status_code == 400
    assert "allowed" in r.get_json()


def test_charts_and_jobs():
    c = client.get("/api/charts").get_json()
    assert c["salary_by_category"][0]["category"] == "Architecture"
    assert c["top_countries"][0] == {"country": "USA", "count": 515}
    j = client.get("/api/jobs?limit=5").get_json()
    assert len(j["jobs"]) == 5 and j["total"] == 1500
