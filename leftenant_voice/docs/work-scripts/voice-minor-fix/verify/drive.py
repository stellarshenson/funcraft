import os, re, shutil, signal, subprocess, sys, tempfile, datetime
sys.path.insert(0, "tests/functional")
import support
from playwright.sync_api import sync_playwright, expect
tmp = tempfile.mkdtemp(dir="wip/voice-minor-fix/verify")
port = support.free_port()
env = dict(os.environ, S2PRO_PASSWORD=support.PASSWORD)
if support.FFMPEG_DIR: env["PATH"] = f"{support.FFMPEG_DIR}:{env['PATH']}"
p = subprocess.Popen([str(support.PYTHON), "tests/functional/stub_service.py", str(port), tmp+"/data"], env=env, stdout=open(tmp+"/log","w"), stderr=subprocess.STDOUT, start_new_session=True)
base = f"http://127.0.0.1:{port}"
try:
    support.wait_for(lambda: support.get_json(f"{base}/health")["status"]=="ok", 60, "stub")
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=shutil.which("google-chrome"))
        pg = b.new_context().new_page()
        pg.goto(base+"/#/transcribe"); pg.fill("#login-password", support.PASSWORD); pg.click("#login-button")
        expect(pg.locator("#app-section")).to_be_visible()
        js = """([sel, types, files]) => { const dt=new DataTransfer(); if(files) dt.items.add(new File(["x"],"a.wav",{type:"audio/wav"}));
          const el=document.querySelector(sel); const r={};
          for (const t of types){ const e=new DragEvent(t,{dataTransfer:dt,bubbles:true,cancelable:true}); r[t]=!el.dispatchEvent(e);} return r;}"""
        for sel in ["body","#page-transcribe","#transcribe-form","#drop","header","#page-render"]:
            print("file", sel, pg.evaluate(js,[sel,["dragover","drop"],True]))
        print("text on transcribe", pg.evaluate(js,["#page-transcribe",["dragover","drop"],False]))
        print("text on context", pg.evaluate(js,["#transcribe-context",["dragover","drop"],False]))
        pg.reload(); expect(pg.locator("#app-section")).to_be_visible()
        pg.evaluate("window.n=0;document.getElementById('transcribe-file').addEventListener('click',e=>{e.preventDefault();window.n++})")
        pg.click("#drop"); print("click box", pg.evaluate("window.n"))
        pg.click("#drop [data-pick]"); print("click button", pg.evaluate("window.n"))
        # real drag of text
        src = pg.locator("#page-transcribe header p"); src.click(click_count=3); src.drag_to(pg.locator("#transcribe-context"))
        print("text inserted", repr(pg.input_value("#transcribe-context")[:40]))
        pg.evaluate(js,["#page-transcribe",["dragover"],True]); print("over", pg.get_attribute("#transcribe-form","data-over"))
        # file drop with real file loaded
        pg.evaluate("""()=>{const dt=new DataTransfer();dt.items.add(new File(["RIFF"],"a.wav",{type:"audio/wav"}));
          document.querySelector('#page-transcribe').dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true,cancelable:true}));}""")
        print("after drop over", pg.get_attribute("#transcribe-form","data-over"), "drop hidden", pg.locator("#drop").is_hidden())
        pg.evaluate(js,["#page-transcribe",["dragover"],True]); print("over after pick", pg.get_attribute("#transcribe-form","data-over"))
        pg.goto(base+"/#/render"); pg.fill("#speak-text","Hello there."); pg.click("#speak-button")
        expect(pg.locator("#render-result")).to_have_attribute("data-state","done",timeout=60000)
        now=datetime.datetime.now().strftime("%H%M")
        print("names", pg.get_attribute("#download","download"), pg.get_attribute("#recent-list a[download]","download"), "now", now)
        b.close()
finally:
    os.killpg(p.pid, signal.SIGTERM); p.wait(30)
