from fastapi.testclient import TestClient
from vocal_lab.api import app
def test_pages():
    c=TestClient(app)
    for name in ("","song.html","piano.html","profile.html","coach.html","annotate.html","song.mjs","audio-tools.mjs","song-page.js","piano-page.js","style.css","anatomy.html","curriculum.html","teacher.html","agent-page.js","teacher-page.js","vision.mjs"):
        r=c.get("/"+name)
        assert r.status_code==200 and len(r.content)>100
    css=c.get("/style.css").text
    assert not css.startswith("undefined") and "grid-template-columns" in css
