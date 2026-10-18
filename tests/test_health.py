from app import app


def test_health_ok():
    r = app.test_client().get("/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok"}


def test_served_by_header():
    r = app.test_client().get("/health")
    assert "X-Served-By" in r.headers


def test_index_shows_infra():
    r = app.test_client().get("/")
    assert r.status_code == 200
    
    html = r.get_data(as_text=True)
    assert "Page servie par" in html
    assert "local" in html
