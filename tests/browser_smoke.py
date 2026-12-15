"""Explicit headless browser smoke; synthetic audio only, no mic/camera permission."""
from pathlib import Path
import subprocess,sys,time,io,wave,math,struct
from urllib.request import urlopen
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
URL="http://127.0.0.1:8765"

def tone():
    b=io.BytesIO()
    with wave.open(b,"wb") as w:
        w.setparams((1,2,16000,0,"NONE","not compressed"))
        w.writeframes(b"".join(struct.pack("<h",int(6000*math.sin(2*math.pi*220*i/16000))) for i in range(32000)))
    return {"name":"synthetic.wav","mimeType":"audio/wav","buffer":b.getvalue()}

def main():
    proc=subprocess.Popen([sys.executable,"-m","uvicorn","vocal_lab.api:app","--host","127.0.0.1","--port","8765"],cwd=ROOT)
    try:
        for _ in range(60):
            try:
                with urlopen(URL+"/api/health",timeout=.5):break
            except OSError:time.sleep(.25)
        else:raise RuntimeError("server unavailable")
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            page=browser.new_page()
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(URL)
            expect(page.locator("#exercises button").first).to_be_visible()
            page.locator("#file").set_input_files(tone())
            expect(page.locator("#status")).to_contain_text("分析完成",timeout=30000)
            expect(page.locator("#metrics")).to_contain_text("中位音高")
            page.goto(URL+"/song.html")
            for field in ("#reference","#user"):page.locator(field).set_input_files(tone())
            page.locator("#segments").fill("0,1,第一句\n1,2,第二句")
            page.locator("#confirm").check()
            page.locator("#analyze").click()
            expect(page.locator("#results")).to_contain_text("第一句",timeout=30000)
            expect(page.locator("#results")).to_contain_text("第二句")
            page.goto(URL+"/piano.html")
            expect(page.locator("#keys button")).to_have_count(88)
            page.goto(URL+"/anatomy.html")
            expect(page.locator("#topics button")).to_have_count(4)
            for path in ("profile.html","coach.html","curriculum.html","teacher.html","annotate.html"):
                page.goto(URL+"/"+path)
                expect(page.locator("h1")).to_be_visible()
            assert not errors,errors
            browser.close()
    finally:
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=="__main__":main()
