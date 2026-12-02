"""Independent verification driver: python3 verify_run.py BASE_URL. Writes screens/ and verify-run.json."""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
BASE = sys.argv[1]; HERE = Path(__file__).resolve().parent; P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
REF = P / "wip/voice-platform/build/reference-4s.wav"
VARS = [("1280-light",1280,900,"light"),("1280-dark",1280,900,"dark"),("390-light",390,844,"light")]
JS = """() => {
 const P=c=>{const m=c.match(/rgba?\\(([^)]+)\\)/);if(m){const p=m[1].split(/[\\s,\\/]+/).filter(Boolean).map(Number);return [p[0],p[1],p[2],p.length>3?p[3]:1]}
  const s=c.match(/color\\(srgb ([^)]+)\\)/);if(s){const p=s[1].split(/[\\s\\/]+/).filter(Boolean).map(Number);return [p[0]*255,p[1]*255,p[2]*255,p.length>3?p[3]:1]}return null};
 const ov=(t,b)=>[0,1,2].map(i=>t[i]*t[3]+b[i]*(1-t[3])).concat([1]);
 const L=c=>{const h=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*h[0]+.7152*h[1]+.0722*h[2]};
 const R=(a,b)=>{const [x,y]=[L(a),L(b)].sort((p,q)=>q-p);return (x+.05)/(y+.05)};
 const out=[];const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
 while(w.nextNode()){const n=w.currentNode,t=n.textContent.trim(),el=n.parentElement;if(!t||el.closest('script,style,option,title'))continue;
  if(!el.checkVisibility({opacityProperty:true,visibilityProperty:true}))continue;const r=el.getBoundingClientRect();if(r.width<=1||r.height<=1)continue;
  if(el.closest('button:disabled:not([aria-busy="true"]), input:disabled, select:disabled, textarea:disabled'))continue;
  let bg=P(getComputedStyle(document.documentElement).colorScheme==='dark'?'rgb(18,18,18)':'rgb(255,255,255)');const ch=[];for(let e=el;e;e=e.parentElement)ch.unshift(e);
  for(const e of ch){const c=P(getComputedStyle(e).backgroundColor);if(c&&c[3]>0)bg=ov(c,bg)}
  const cs=getComputedStyle(el);let fg=P(cs.color);fg=ov(fg,bg);out.push([t.slice(0,40),Math.round(R(fg,bg)*100)/100])}
 return {overflow:document.documentElement.scrollWidth-document.documentElement.clientWidth,low:out.filter(x=>x[1]<4.5)}}"""
res={}
def shot(page,name,tag):
    page.screenshot(path=str(HERE/"screens"/f"{name}-{tag}.png"))
    r=page.evaluate(JS); res[f"{name}-{tag}"]=r
with sync_playwright() as pw:
    b=pw.chromium.launch() if True else None
    for tag,w,h,scheme in VARS:
        ctx=b.new_context(viewport={"width":w,"height":h},color_scheme=scheme); page=ctx.new_page(); errs=[]
        page.on("pageerror",lambda e:errs.append(str(e)))
        page.goto(BASE+"/"); page.wait_for_selector("#login-password"); shot(page,"login",tag)
        page.fill("#login-password","wrong"); page.click("#login-button"); page.wait_for_timeout(700); shot(page,"login-refused",tag)
        page.fill("#login-password","test-password"); page.click("#login-button"); page.wait_for_selector("#app-section:not([hidden])")
        page.wait_for_timeout(800); shot(page,"render-empty",tag)
        page.fill("#speak-text","Brothers, we stand upon the wall."); page.click("#speak-button"); page.wait_for_timeout(150); shot(page,"render-running",tag)
        page.wait_for_selector("#render-result:not([hidden])",timeout=20000); page.wait_for_timeout(800); shot(page,"render-done",tag)
        for pg,nm in [("transcribe","transcribe-empty")]:
            page.goto(BASE+"/#/transcribe"); page.reload(); page.wait_for_timeout(700); shot(page,nm,tag)
        page.set_input_files("#transcribe-file",str(REF)); page.wait_for_timeout(300); shot(page,"transcribe-file",tag)
        page.click("#transcribe-button"); page.wait_for_timeout(100); shot(page,"transcribe-running",tag)
        page.wait_for_function("document.querySelector('#transcript') && document.querySelector('#transcript').textContent.includes('Brothers')",timeout=20000); page.wait_for_timeout(500); shot(page,"transcribe-done",tag)
        for t in ["hf","api","voices","models"]:
            page.goto(BASE+f"/#/settings/{t}"); page.reload(); page.wait_for_timeout(900); shot(page,"settings" if t=="hf" else f"settings-{t}",tag)
        page.goto(BASE+"/#/settings/hf"); page.fill("#token-input","bad"); page.click("#token-save"); page.wait_for_timeout(900); shot(page,"settings-refused",tag)
        page.fill("#token-input","hf_valid1"); page.click("#token-save"); page.wait_for_timeout(900); shot(page,"settings-done",tag)
        page.goto(BASE+"/#/settings/api"); page.reload(); page.wait_for_timeout(600); page.fill("#api-token-name","ci"); page.click("#api-token-create"); page.wait_for_timeout(900); shot(page,"settings-api-done",tag)
        res.setdefault("_errors",{})[tag]=errs; ctx.close()
    # 401 return and same-session checks
    ctx=b.new_context(); page=ctx.new_page(); page.goto(BASE+"/"); page.fill("#login-password","test-password"); page.click("#login-button")
    page.wait_for_selector("#app-section:not([hidden])"); ctx.clear_cookies(); page.goto(BASE+"/#/settings/models"); page.reload(); page.wait_for_timeout(1200)
    res["_401_login_visible"]=page.is_visible("#login-section"); ctx.close()
    # light dark title/script versions
    ctx=b.new_context(); page=ctx.new_page(); page.goto(BASE+"/"); res["_links"]=page.evaluate("[...document.querySelectorAll('link[rel=stylesheet],script[src]')].map(e=>e.href||e.src)")
    b.close()
(HERE/"verify-run.json").write_text(json.dumps(res,indent=1))
print({k:(v if k.startswith('_') else (v['overflow'],len(v['low']))) for k,v in res.items()})
