import json
import re

import pytest
from fastapi.testclient import TestClient

from jatayu.api import create_app


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(db_path=tmp_path / "t.sqlite", audio_dir=tmp_path / "audio"))


def _incident(client):
    return client.post("/api/incidents", json={}).json()["id"]


def test_text_flow_and_verify(client):
    inc = _incident(client)
    r = client.post("/api/utterances", data={"incident_id": inc, "text": "aspirin 300 mg PO"})
    assert r.status_code == 200 and r.json()["entries"][0]["drug"]["value"] == "aspirin"
    assert client.get("/api/audit/verify").json()["ok"] is True
    assert [row["seq"] for row in client.get(f"/api/audit?incident_id={inc}").json()] == [1]


def test_blank_text_422(client):
    inc = _incident(client)
    assert client.post("/api/utterances", data={"incident_id": inc, "text": "   "}).status_code == 422


def test_unknown_incident_404(client):
    assert client.post("/api/utterances", data={"incident_id": "nope", "text": "aspirin"}).status_code == 404


def test_bad_audio_400(client):
    inc = _incident(client)
    r = client.post("/api/utterances", data={"incident_id": inc}, files={"audio": ("x.webm", b"junk", "audio/webm")})
    assert r.status_code == 400 and r.json()["detail"] == "could not decode audio"


def test_page_has_no_external_urls(client):
    html = client.get("/").text
    assert "Decision-support demo, not a clinical device." in html
    assert not re.search(r"(src|href)=\"https?://", html)


def test_health(client):
    body = client.get("/api/health").json()
    assert body["ok"] is True and body["offline"] is True


def test_extractor_choice(client):
    inc = _incident(client)
    for name in ("rules", "hybrid"):
        r = client.post("/api/utterances", data={"incident_id": inc, "text": "aspirin 300 mg PO", "extractor": name})
        assert r.status_code == 200, (name, r.text)
        assert r.json()["entries"][0]["drug"]["value"] == "aspirin"
    assert client.post("/api/utterances", data={"incident_id": inc, "text": "x", "extractor": "magic"}).status_code == 422
    # round 9: LLM-only is experimental and off the demo path
    r = client.post("/api/utterances", data={"incident_id": inc, "text": "aspirin 300 mg PO", "extractor": "llm"})
    assert r.status_code == 403 and "experimental" in r.text
    h = client.get("/api/health").json()
    assert h["extractors"] == ["rules", "hybrid"] and h["experimental"] == [] and h["default_extractor"] == "rules"


def test_llm_only_needs_the_experimental_switch(tmp_path, monkeypatch):
    """The model is a stub (round 27): this test is about the switch and the path of an LLM-only request. With the real model it failed
    whenever the GPU was nearly full. The real model is run by test_llm.py, test_llm_extractor.py and test_hybrid.py."""
    from jatayu import config
    from jatayu.llm import LlmRunner
    answer = {"entries": [{"context": "given", "drug": "aspirin", "dose": "300", "unit": "mg", "route": "PO"}]}

    class Stub:
        def create_chat_completion(self, **kw):
            assert "aspirin 300 mg PO" in kw["messages"][1]["content"]
            return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(answer)}}]}

    monkeypatch.setattr(LlmRunner, "_load", lambda self: Stub())
    monkeypatch.setattr(config, "EXPERIMENTAL", True)
    c = TestClient(create_app(db_path=tmp_path / "t.sqlite", audio_dir=tmp_path / "audio"))
    assert c.get("/api/health").json()["experimental"] == ["llm"]
    r = c.post("/api/utterances", data={"incident_id": _incident(c), "text": "aspirin 300 mg PO", "extractor": "llm"})
    assert r.status_code == 200 and r.json()["entries"][0]["drug"]["value"] == "aspirin"


def test_default_extractor_is_rules_and_others_stay_selectable():
    """Round 5: rules is the default (the LLM added nothing measurable on dev; DECISIONS 2026-11-03)."""
    import re
    from pathlib import Path

    from jatayu import config
    assert config.DEFAULT_EXTRACTOR == "rules"
    ui = Path(__file__).resolve().parents[1].joinpath("web/src/screens/Capture.tsx").read_text()
    assert 'useState<Extractor>("rules")' in ui and "experimental" in ui  # LLM-only only when the server offers it


def test_llm_mode_without_model_is_503_and_hybrid_falls_back(tmp_path, monkeypatch):
    from jatayu import config
    monkeypatch.setattr(config, "LLM_MODEL_PATH", tmp_path / "missing.gguf")
    monkeypatch.setattr(config, "EXPERIMENTAL", True)
    c = TestClient(create_app(db_path=tmp_path / "t.sqlite", audio_dir=tmp_path / "audio"))
    inc = _incident(c)
    assert c.post("/api/utterances", data={"incident_id": inc, "text": "aspirin 300 mg", "extractor": "llm"}).status_code == 503
    r = c.post("/api/utterances", data={"incident_id": inc, "text": "aspirin 300 mg", "extractor": "hybrid"}).json()
    assert r["entries"][0]["drug"]["value"] == "aspirin" and r["warnings"][0].startswith("llm unavailable")
