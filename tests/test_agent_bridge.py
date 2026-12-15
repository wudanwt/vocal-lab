import httpx
from vocal_lab.agent_bridge import explain,ExplainRequest
from vocal_lab.coach import Evidence

def request(consent=True,comfort="none"):
    return ExplainRequest(consent=consent,evidence=Evidence(exercise="sustain",target_hz=220,quality=True,comfort=comfort,error_cents=80,iqr_cents=20,voiced_fraction=.9))
def test_agent(monkeypatch):
    monkeypatch.setenv("VOCAL_AGENT_URL","http://127.0.0.1:8766")
    monkeypatch.setenv("VOCAL_AGENT_KEY","test")
    def handler(r):
        assert r.url.path=="/v1/runs" and r.headers["authorization"]=="Bearer test"
        return httpx.Response(200,json={"answer":"E3"})
    t=httpx.MockTransport(handler)
    assert explain(request(),t)["answer"]=="E3"
    assert explain(request(False),t)["status"]=="blocked"
    assert explain(request(comfort="pain"),t)["status"]=="local_only"
