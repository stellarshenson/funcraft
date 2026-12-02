"""Browser run of the rebuilt page against the stub service (serve_harness.py): every page, Settings tab and state at
1280 light, 1280 dark and 390 light, each action driven through the page. Screenshots go to screens/ under the
mockup's names (wip/voice-mockup/screens) plus <name>-<state> for the states the mockup set has no shot of. Every
shot records the horizontal overflow and the contrast of every visible text node; results go to browser-run.json.

Run with the system python3 (playwright): python3 browser_run.py; exit 1 when a check fails.
"""
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parent
P = Path("/home/lab/workspace/private/funcraft/leftenant_voice")
SCREENS = HERE / "screens"
PASSWORD = "test-password"
REFERENCE = P / "wip/voice-platform/build/reference-4s.wav"
SHORT_REFERENCE = P / "wip/voice-platform/build/reference-1s.wav"
SAMPLE = ("Brothers, we stand upon the wall and we do not yield. Let the tide come. Let it break upon us as it has "
          "broken a thousand times before, and let it find us standing.")
SCRATCH = os.environ.get("SCRATCH_DIR", tempfile.gettempdir())
VARIANTS = [("1280-light", 1280, 900, "light"), ("1280-dark", 1280, 900, "dark"), ("390-light", 390, 844, "light")]

# Every visible text node's colour against the backgrounds composited beneath it; a running primary button counts,
# a disabled control does not.
CONTRAST_JS = """() => {
  const parse = (c) => {
    let m = c.match(/^rgba?\\(([^)]+)\\)/);
    if (m) { const p = m[1].split(/[\\s,\\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; }
    m = c.match(/^color\\(srgb ([^)]+)\\)/);
    if (m) { const p = m[1].split(/[\\s\\/]+/).filter(Boolean).map(Number); return [p[0] * 255, p[1] * 255, p[2] * 255, p.length > 3 ? p[3] : 1]; }
    return null;
  };
  const over = (top, bottom) => [0, 1, 2].map((i) => top[i] * top[3] + bottom[i] * (1 - top[3])).concat([1]);
  const lum = (c) => { const ch = c.slice(0, 3).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]; };
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  const backdrop = (el) => {
    const chain = [];
    for (let e = el; e; e = e.parentElement) chain.unshift(e);
    let bg = parse(getComputedStyle(document.documentElement).colorScheme === 'dark' ? 'rgb(18, 18, 18)' : 'rgb(255, 255, 255)');
    let gradient = false;
    for (const e of chain) {
      const cs = getComputedStyle(e);
      const c = parse(cs.backgroundColor);
      if (c && c[3] > 0) bg = over(c, bg);
      // the login page's soft gradient lies under the card, never under text
      if (cs.backgroundImage !== 'none' && !e.classList.contains('p-login')) gradient = true;
    }
    return { bg, gradient };
  };
  const out = [];
  const seen = new Set();
  const measure = (el, text) => {
    if (!el.checkVisibility({ opacityProperty: true, visibilityProperty: true })) return;
    const rect = el.getBoundingClientRect();
    if (rect.width <= 1 || rect.height <= 1) return;
    if (el.closest('button:disabled:not([aria-busy="true"]), input:disabled, select:disabled, textarea:disabled')) return;
    const cs = getComputedStyle(el);
    const { bg, gradient } = backdrop(el);
    const fg = over(parse(cs.color), bg);
    const value = Math.round(ratio(fg, bg) * 100) / 100;
    const key = text + '|' + value;
    if (seen.has(key)) return;
    seen.add(key);
    out.push({ text: text.slice(0, 50), ratio: value, color: cs.color, size: cs.fontSize, weight: cs.fontWeight, gradient });
  };
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const text = node.textContent.trim();
    const el = node.parentElement;
    if (!text || el.closest('script, style, noscript, option, title')) continue;
    measure(el, text);
  }
  for (const el of document.querySelectorAll('select, input[type=text], input:not([type]), textarea')) {
    if (el.value) measure(el, '[value] ' + el.value);
  }
  return out;
}"""

OVERFLOW_JS = "document.documentElement.scrollWidth - window.innerWidth"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Run:
    """One variant: a fresh harness service, a browser context in the variant's size and theme, and its records."""

    def __init__(self, browser, variant):
        self.name, self.width, self.height, self.theme = variant
        self.folder = HERE / "run" / self.name
        self.folder.mkdir(parents=True, exist_ok=True)
        self.port = free_port()
        self.base = f"http://127.0.0.1:{self.port}"
        env = dict(os.environ, PATH=f"{P / 'wip/s2pro-service/verify/bin'}:{os.environ['PATH']}")
        self.log = (self.folder / "service.log").open("w")
        # a fresh data folder per run, so no token or voice of an earlier run shows; it holds sparse model caches, so it
        # lives in the session's temporary folder, where no move to the trash expands them
        self.data = Path(tempfile.mkdtemp(prefix=f"voice-portal-{self.name}-", dir=SCRATCH))
        self.service = subprocess.Popen([str(P / ".venv-fish/bin/python"), str(HERE / "serve_harness.py"), str(self.port),
                                         str(self.data)], env=env, stdout=self.log,
                                        stderr=subprocess.STDOUT, start_new_session=True)
        self.context = browser.new_context(viewport={"width": self.width, "height": self.height},
                                           color_scheme=self.theme, device_scale_factor=1)
        self.page = self.context.new_page()
        self.errors = []
        self.page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.held = []
        self.records = {}
        self.actions = {}
        for _ in range(60):
            try:
                self.page.request.get(self.base + "/health")
                break
            except Exception:
                time.sleep(0.5)

    def close(self):
        self.context.close()
        os.killpg(self.service.pid, signal.SIGTERM)
        self.service.wait(timeout=30)
        self.log.close()

    def stub(self, path):
        assert self.page.request.post(self.base + path).ok, path

    def hold(self, pattern, method="POST"):
        """Hold every `method` request to `pattern` until release(), so the running state stays on screen."""
        def handler(route):
            if route.request.method == method:
                self.held.append(route)
            else:
                route.continue_()
        self.page.route(pattern, handler)
        return pattern

    def release(self, pattern):
        while self.held:
            self.held.pop().continue_()
        self.page.unroute(pattern)

    def shot(self, stem, *, only=None):
        if only and self.name != only:
            return
        self.page.wait_for_timeout(250)
        record = {"overflow": self.page.evaluate(OVERFLOW_JS), "texts": self.page.evaluate(CONTRAST_JS)}
        record["low"] = [t for t in record["texts"] if t["ratio"] < 4.5]
        # a viewport as tall as the page, so the sticky bars sit where they end; measured again until the height holds
        height = 0
        for _ in range(5):
            if height == max(self.height, self.page.evaluate("document.documentElement.scrollHeight")):
                break
            height = max(self.height, self.page.evaluate("document.documentElement.scrollHeight"))
            self.page.set_viewport_size({"width": self.width, "height": height})
            self.page.wait_for_timeout(150)
        path = SCREENS / f"{stem}-{self.name}.png"
        self.page.screenshot(path=str(path), animations="allow")
        self.page.set_viewport_size({"width": self.width, "height": self.height})
        record["screen"] = str(path)
        self.records[stem] = record

    def go(self, route):
        self.page.evaluate(f"location.hash = '#/{route}'")
        self.page.wait_for_timeout(200)

    def outcome(self, selector, kind, timeout=15000):
        expect(self.page.locator(f"{selector} [data-kind='{kind}']")).to_be_visible(timeout=timeout)
        return self.page.inner_text(selector)


def drive(run: Run) -> None:
    page, act = run.page, run.actions

    # Login: empty, refused, running, then the portal
    page.goto(run.base + "/#/render")
    expect(page.locator("#login-section")).to_be_visible()
    run.shot("login")
    page.fill("#login-password", "wrong")
    page.click("#login-button")
    expect(page.locator("#login-banner")).to_be_visible()
    act["login_refused"] = page.inner_text("#login-banner")
    run.shot("login-refused")
    page.fill("#login-password", PASSWORD)
    held = run.hold("**/login")
    page.click("#login-button")
    expect(page.locator("#login-button[aria-busy='true']")).to_be_visible()
    run.shot("login-running")
    run.release(held)
    expect(page.locator("#app-section")).to_be_visible()
    act["after_login_page"] = page.evaluate("location.hash")

    # Settings, Hugging Face: empty, refused, running, done
    run.go("settings/hf")
    expect(page.locator("#token-state")).to_contain_text("Not set")
    run.shot("settings-empty")
    page.fill("#token-input", "hf_wrong_value")
    page.click("#token-save")
    act["hf_refused"] = run.outcome("#token-outcome", "error")
    run.shot("settings-refused")
    page.fill("#token-input", "hf_valid_owner")
    held = run.hold("**/settings/hf-token")
    page.click("#token-save")
    run.outcome("#token-outcome", "busy")
    run.shot("settings-running")
    run.release(held)
    act["hf_saved"] = run.outcome("#token-outcome", "ok")
    act["hf_badge"] = page.inner_text("#token-state")
    run.shot("settings")

    # Settings, API tokens: empty, running, done, refused
    run.go("settings/api")
    expect(page.locator("#api-token-empty")).to_be_visible()
    run.shot("settings-api-empty")
    for name in ("home-assistant", "laptop-cli"):
        assert page.request.post(run.base + "/tokens", data={"name": name}).status == 201
    page.fill("#api-token-name", "batch-render")
    held = run.hold("**/tokens")
    page.click("#api-token-create")
    run.outcome("#api-token-outcome", "busy")
    run.shot("settings-api-running")
    run.release(held)
    act["token_created"] = run.outcome("#api-token-outcome", "ok")
    act["token_shown"] = page.input_value("#api-token-value").startswith("vtts_")
    act["token_rows"] = page.locator("#api-token-list [role=row]").count()
    run.shot("settings-api")
    page.fill("#api-token-name", "home-assistant")
    page.click("#api-token-create")
    act["token_refused"] = run.outcome("#api-token-outcome", "error")
    run.shot("settings-api-refused")
    page.locator("#api-token-list [role=row]", has_text="laptop-cli").locator("button").click()
    page.locator("#api-token-list [role=row]", has_text="laptop-cli").locator("button", has_text="Confirm").click()
    act["token_deleted"] = run.outcome("#api-token-list-outcome", "ok")

    # Settings, Voices: empty, refused, running, done
    run.go("settings/voices")
    expect(page.locator("#voice-list")).to_contain_text("No cloned voices yet.")
    run.shot("settings-voices-empty")
    page.fill("#upload-name", "short")
    page.set_input_files("#upload-file", str(SHORT_REFERENCE))
    page.fill("#upload-text", "Too short.")
    page.click("#upload-button")
    act["clone_refused"] = run.outcome("#upload-outcome", "error")
    run.shot("settings-voices-refused")
    page.fill("#upload-name", "kingdurin")
    page.set_input_files("#upload-file", str(REFERENCE))
    page.fill("#upload-text", "The gate holds until the last of us falls.")
    held = run.hold("**/voices")
    page.click("#upload-button")
    run.outcome("#upload-outcome", "busy")
    run.shot("settings-voices-running")
    run.release(held)
    act["cloned"] = run.outcome("#upload-outcome", "ok")
    run.shot("settings-voices")

    # Voice rendering: empty, engine line, refused, running, done with three renders this session
    run.go("render")
    expect(page.locator("#voice-cards input")).to_have_count(2)
    run.shot("render-empty")
    page.locator("#engine-seg label", has_text="AuK-Flash").click()
    act["engine_hint"] = page.inner_text("#engine-hint")
    run.shot("render-engine", only="1280-light")
    page.locator("#engine-seg label", has_text="S2 Pro").click()
    page.fill("#speak-text", SAMPLE)
    run.stub("/stub/speak-fail?on=1")
    page.click("#speak-button")
    act["render_refused"] = run.outcome("#speak-outcome", "error")
    act["render_refused_card"] = page.evaluate("document.getElementById('render-result').dataset.state")
    run.shot("render-refused")
    run.stub("/stub/speak-fail?on=0")
    for text, voice in (("Light the beacons on the eastern towers.", "grimaldus"),
                        ("The gate holds until the last of us falls.", "kingdurin")):
        page.fill("#speak-text", text)
        page.locator("#voice-cards label", has_text=voice).click()
        page.click("#speak-button")
        run.outcome("#speak-outcome", "ok")
    page.locator("#voice-cards label", has_text="grimaldus").click()
    page.fill("#speak-text", SAMPLE)
    held = run.hold("**/speak")
    page.click("#speak-button")
    expect(page.locator("#render-result [data-when='running']")).to_be_visible()
    run.shot("render-running")
    run.release(held)
    act["render_done"] = run.outcome("#speak-outcome", "ok")
    page.wait_for_function("document.getElementById('player').duration > 0")
    act["player_seconds"] = page.evaluate("document.getElementById('player').duration")
    act["download_href"] = page.get_attribute("#download", "href")[:5]
    act["session_renders"] = page.locator("#recent-list li").count()
    page.evaluate("document.getElementById('player').pause(); document.getElementById('player').currentTime = 1.2")
    run.shot("render-done")
    page.click("#recent-list li:nth-child(3) button")
    act["replay_facts"] = page.inner_text("#result-facts")

    # Transcription: empty, chosen file, refused, running while the model loads, done
    run.go("transcribe")
    run.shot("transcribe-empty")
    page.set_input_files("#transcribe-file", str(REFERENCE))
    expect(page.locator("#transcribe-chosen")).to_be_visible()
    page.wait_for_function("document.getElementById('transcribe-file-facts').textContent.includes(':')")
    act["recording_facts"] = page.inner_text("#transcribe-file-facts")
    run.shot("transcribe-file", only="1280-light")
    page.set_input_files("#transcribe-file", {"name": "council-briefing.m4a", "mimeType": "audio/mp4", "buffer": b"not audio" * 100})
    page.click("#transcribe-button")
    act["transcribe_refused"] = run.outcome("#transcribe-outcome", "error")
    run.shot("transcribe-refused")
    page.set_input_files("#transcribe-file", str(REFERENCE))
    page.fill("#transcribe-context", "Helsreach, Grimaldus")
    run.stub("/stub/asr-unload")
    page.wait_for_timeout(2300)
    page.click("#transcribe-button")
    expect(page.locator("#step-load[data-step='active']")).to_be_visible(timeout=10000)
    act["transcribe_waiting"] = page.inner_text("#transcribe-outcome")
    act["asr_badge_loading"] = page.inner_text("#asr-badge")
    run.shot("transcribe-running")
    act["transcribe_done"] = run.outcome("#transcribe-outcome", "ok", timeout=30000)
    act["transcript"] = page.inner_text("#transcribe-result")
    act["transcript_chips"] = page.inner_text("#transcript-chips")
    run.shot("transcribe-done")
    run.context.grant_permissions(["clipboard-read", "clipboard-write"])
    page.click("#transcript-copy")
    expect(page.locator("#transcript-copy")).to_have_text("Copied")
    act["transcript_copy"] = page.evaluate("navigator.clipboard.readText()")

    # Settings, Models: empty, refused, running, done
    run.go("settings/models")
    expect(page.locator("#model-list li")).to_have_count(2)
    run.shot("settings-models-empty")
    run.stub("/stub/unload-fail?on=1")
    s2pro = page.locator("#model-list li", has_text="S2 Pro")
    s2pro.locator("button").click()
    s2pro.locator("button", has_text="Confirm").click()
    act["model_refused"] = run.outcome("#model-list li:nth-child(1) .p-out", "error")
    run.shot("settings-models-refused")
    run.stub("/stub/unload-fail?on=0")
    page.reload()
    expect(page.locator("#model-list li")).to_have_count(2)
    nemotron = page.locator("#model-list li", has_text="Nemotron")
    nemotron.locator("button").click()
    held = run.hold("**/models/nemotron", "DELETE")
    nemotron.locator("button", has_text="Confirm").click()
    run.outcome("#model-list li:nth-child(2) .p-out", "busy")
    run.shot("settings-models-running")
    run.release(held)
    act["model_deleted"] = run.outcome("#model-list li:nth-child(2) .p-out", "ok")
    expect(page.locator("#model-list li:nth-child(2)")).to_contain_text("Not downloaded")
    act["models_total"] = page.inner_text("#models-total")
    run.shot("settings-models")

    # Transcription after the cache delete: the download step, then the transcript
    run.go("transcribe")
    page.set_input_files("#transcribe-file", str(REFERENCE))
    page.click("#transcribe-button")
    expect(page.locator("#step-download[data-step='active']")).to_be_visible(timeout=10000)
    act["transcribe_downloading"] = page.inner_text("#transcribe-outcome")
    run.shot("transcribe-downloading")
    act["transcribe_after_download"] = run.outcome("#transcribe-outcome", "ok", timeout=30000)

    # The account menu, Log out, then a 401 that returns to the login box and a new login without the old error
    page.click("#account-button")
    expect(page.locator("#account-menu")).to_be_visible()
    page.click("#logout-button")
    expect(page.locator("#login-section")).to_be_visible()
    act["logout_banner"] = page.inner_text("#login-banner")
    act["renders_after_logout"] = page.locator("#recent-list li").count()
    page.fill("#login-password", PASSWORD)
    page.click("#login-button")
    expect(page.locator("#app-section")).to_be_visible()
    act["page_after_relogin"] = page.evaluate("location.hash")
    run.go("settings/hf")
    run.context.clear_cookies()
    page.fill("#token-input", "hf_valid_again")
    page.click("#token-save")
    expect(page.locator("#login-section")).to_be_visible()
    act["401_banner"] = page.inner_text("#login-banner")
    page.fill("#login-password", PASSWORD)
    page.click("#login-button")
    expect(page.locator("#app-section")).to_be_visible()
    act["stale_errors_after_relogin"] = page.locator("#app-section [data-kind='error']").count()
    act["console_errors"] = run.errors


def main() -> int:
    SCREENS.mkdir(parents=True, exist_ok=True)
    results = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path="/usr/bin/google-chrome")
        for variant in VARIANTS:
            run = Run(browser, variant)
            try:
                drive(run)
                results[run.name] = {"ok": True, "actions": run.actions, "shots": run.records}
            except Exception as error:
                run.page.screenshot(path=str(run.folder / "failure.png"))
                results[run.name] = {"ok": False, "error": repr(error)[:2000], "actions": run.actions, "shots": run.records}
            finally:
                run.close()
        browser.close()
    summary = {}
    for name, result in results.items():
        shots = result["shots"]
        summary[name] = {
            "ok": result["ok"], "error": result.get("error", ""), "shots": len(shots),
            "overflow": {stem: r["overflow"] for stem, r in shots.items() if r["overflow"] > 0},
            "low_contrast": {stem: r["low"] for stem, r in shots.items() if r["low"]},
            "lowest": min((t["ratio"] for r in shots.values() for t in r["texts"] if not t["gradient"]), default=None),
            # Chrome logs every refused request as "Failed to load resource"; the run drives refusals on purpose
            "script_errors": [e for e in result["actions"].get("console_errors") or [] if not e.startswith("Failed to load resource")],
            "refused_requests": len([e for e in result["actions"].get("console_errors") or [] if e.startswith("Failed to load resource")]),
        }
    (HERE / "browser-run.json").write_text(json.dumps({"summary": summary, "results": results}, indent=1))
    print(json.dumps(summary, indent=1))
    failed = any(not s["ok"] or s["overflow"] or s["low_contrast"] or s["script_errors"] for s in summary.values())
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
