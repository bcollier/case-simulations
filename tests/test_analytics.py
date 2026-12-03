"""Class analytics (fogline/analytics.py) and its admin route."""
from fogline import analytics, store
from helpers import ADMIN_KEY

ADMIN = {"X-Admin-Key": ADMIN_KEY}


def test_sample_data_is_deterministic_and_plausible():
    a, b = analytics.sample_runs(), analytics.sample_runs.__wrapped__()
    assert [r["id"] for r in a] == [r["id"] for r in b]
    assert 400 <= len(a) <= 520 and all(r["synthetic"] for r in a)
    s = analytics.summarize(list(a), 50)
    k = s["kpis"]
    assert 0.7 < k["completion"] < 0.95
    assert k["gain"]["lo"] > 0                      # the game teaches something
    assert 0.2 < k["all_weather"] < 0.7
    funnel = [f["count"] for f in s["funnel"]]
    assert funnel == sorted(funnel, reverse=True)   # nobody reaches a later phase without the earlier ones
    by_facts = s["investigation"]["by_facts"]
    assert by_facts[-1]["all_weather"] > by_facts[0]["all_weather"]   # finding more facts goes with better outcomes
    assert len(s["learning"]["by_course"]) == len(analytics.SECTIONS)


def test_sample_runs_never_touch_the_store(client):
    client.get("/api/admin/analytics?source=sample", headers=ADMIN)
    assert not [r for r in store.all_runs() if r.get("synthetic")]
    real = client.get("/api/admin/analytics?source=real", headers=ADMIN).json()
    assert real["n_runs"] == 0 and real["kpis"]["completion"] is None


def test_real_mode_summarizes_actual_runs(client):
    for name in ("Ana", "Ben"):
        rid = client.post("/api/runs", json={"first_name": name, "last_name": "Student", "course": "45-884"}).json()["id"]
        client.post(f"/api/runs/{rid}/phase", json={"to": "pre"})
        client.post(f"/api/runs/{rid}/pre", json={"answers": {}})
    d = client.get("/api/admin/analytics?source=real", headers=ADMIN).json()
    assert d["n_runs"] == 2 and d["options"]["courses"] == ["45-884"]
    assert d["funnel"][1]["count"] == 2 and d["kpis"]["finished"] == 0


def test_filters_and_protection(client):
    assert client.get("/api/admin/analytics?source=sample").status_code == 403
    assert client.get("/api/admin/analytics?source=other", headers=ADMIN).status_code == 400
    d = client.get("/api/admin/analytics?source=sample&course=Exec%20Ed", headers=ADMIN).json()
    assert d["n_runs"] == 26 and len(d["options"]["courses"]) == 4
    d = client.get("/api/admin/analytics?source=sample&semester=Fall%202025", headers=ADMIN).json()
    assert {s["section"].split(" · ")[1] for s in d["learning"]["by_course"]} == {"Fall 2025"}


def test_mean_ci_and_histogram():
    ci = analytics.mean_ci([1, 2, 3, 4])
    assert ci["mean"] == 2.5 and ci["lo"] < 2.5 < ci["hi"]
    assert analytics.mean_ci([])["mean"] is None
    assert [b["count"] for b in analytics.histogram([0, 1, 1, 5], [0, 1, 2, 3])] == [1, 2, 1]
