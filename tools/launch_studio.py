"""Start local backend and open default browser. No public binding or remote access."""
import argparse,subprocess,sys,time,webbrowser
from urllib.request import urlopen
def main():
    p=argparse.ArgumentParser();p.add_argument("--port",type=int,default=8765);p.add_argument("--no-browser",action="store_true")
    a=p.parse_args()
    if not 1024<=a.port<=65535:p.error("invalid port")
    url=f"http://127.0.0.1:{a.port}"
    proc=subprocess.Popen([sys.executable,"-m","uvicorn","vocal_lab.api:app","--host","127.0.0.1","--port",str(a.port)])
    try:
        for _ in range(60):
            if proc.poll() is not None:raise RuntimeError("Backend exited; inspect logs")
            try:
                with urlopen(url+"/api/health",timeout=.5) as r:
                    if r.status==200:break
            except OSError:time.sleep(.25)
        else:raise RuntimeError("Backend did not respond")
        if not a.no_browser:webbrowser.open(url)
        print("Vocal Lab: "+url+" | Ctrl+C stops backend",flush=True)
        proc.wait()
    except KeyboardInterrupt:pass
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=="__main__":main()
