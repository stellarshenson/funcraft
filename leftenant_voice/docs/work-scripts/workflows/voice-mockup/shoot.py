"""Screenshots and browser checks of the voice portal mockup, on a scratch copy served by its own serve.py.

Usage: python3 shoot.py <scratch-dir>
Writes the screenshots to P/wip/voice-mockup/screens/ and the check results to P/wip/voice-mockup/checks.json.
"""
import json
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

P = Path('/home/lab/workspace/private/funcraft/leftenant_voice')
PAGE = P / 'tmp/artefacts/voice-portal/voice-portal.html'
SERVE = Path('/home/lab/.claude/skills/artefact/scripts/serve.py')
OUT = P / 'wip/voice-mockup/screens'
CHECKS = P / 'wip/voice-mockup/checks.json'

# (file stem, route, state); the Settings stems without a tab show the Hugging Face tab
SHOTS = [
    ('login', 'login', 'empty'),
    ('render-empty', 'render', 'empty'),
    ('render-done', 'render', 'done'),
    ('transcribe-empty', 'transcribe', 'empty'),
    ('transcribe-running', 'transcribe', 'running'),
    ('transcribe-done', 'transcribe', 'done'),
    ('settings', 'settings', 'done'),
    ('settings-api', 'settings/api', 'done'),
    ('settings-voices', 'settings/voices', 'done'),
    ('settings-models', 'settings/models', 'done'),
    # After the Models delete above the Nemotron cache is absent, so the run starts with the download.
    ('transcribe-downloading', 'transcribe', 'running'),
]
VARIANTS = [('1280-light', 1280, 'light'), ('1280-dark', 1280, 'dark'), ('390-light', 390, 'light')]
ROUTES = ['login', 'render', 'transcribe', 'settings/hf', 'settings/api', 'settings/voices', 'settings/models']

# Every visible note box against every visible control and card, and against the other boxes.
OVERLAP_JS = """() => {
  const stage = document.getElementById('stage');
  const vis = el => el.getClientRects().length > 0;
  const rect = el => el.getBoundingClientRect();
  const hit = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
  const boxes = [...document.querySelectorAll('#agent-layer .agent-box')].filter(vis);
  const controls = [...document.querySelectorAll('#portal :is(button, textarea, input:not([type=radio]), select, a, .p-voice, .p-seg label, .p-card, .p-login-card)')].filter(vis);
  const sr = rect(stage);
  const out = [];
  boxes.forEach((b, i) => {
    const r = rect(b);
    const name = b.querySelector('.agent-label').textContent;
    if (r.left < sr.left - 1 || r.right > sr.right + 1 || r.top < sr.top - 1 || r.bottom > sr.bottom + 1) out.push(name + ' leaves the stage');
    controls.forEach(c => { if (hit(r, rect(c))) out.push(name + ' covers ' + (c.id || c.getAttribute('data-label') || c.className || c.tagName) + ' "' + (c.textContent || '').trim().slice(0, 30) + '"'); });
    boxes.forEach((o, j) => { if (j > i && hit(r, rect(o))) out.push(name + ' covers note ' + o.querySelector('.agent-label').textContent); });
  });
  return { boxes: boxes.length, overlaps: out };
}"""

LUM_JS = """(sel) => {
  const el = document.querySelector(sel);
  const cs = getComputedStyle(el);
  return { shadow: cs.boxShadow, color: cs.color, track: getComputedStyle(el.parentElement).backgroundColor };
}"""


def free_port() -> int:
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def rgb(text: str) -> tuple:
    nums = text[text.index('(') + 1:text.index(')')].replace(',', ' ').split()
    return tuple(float(n) for n in nums[:3])


def contrast(a: tuple, b: tuple) -> float:
    def lum(c):
        def ch(v):
            v /= 255
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        r, g, bl = (ch(x) for x in c)
        return 0.2126 * r + 0.7152 * g + 0.0722 * bl
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return round((la + 0.05) / (lb + 0.05), 2)


def goto(page, route, state=None):
    page.evaluate(f"location.hash = '#/{route}'")
    page.wait_for_timeout(150)
    if state:
        page.click(f'[data-state-set="{state}"]')
        page.wait_for_timeout(300)


def main(scratch: Path) -> None:
    scratch.mkdir(parents=True, exist_ok=True)
    shutil.copy(PAGE, scratch / PAGE.name)
    store = scratch / 'comments.json'
    if store.exists():
        store.unlink()
    OUT.mkdir(parents=True, exist_ok=True)
    port = free_port()
    log = open(scratch / 'serve.log', 'w')
    server = subprocess.Popen([sys.executable, str(SERVE), str(port), str(scratch)], stderr=log, stdout=log)
    base = f'http://127.0.0.1:{port}/{PAGE.name}'
    time.sleep(0.8)
    checks = {'overflow': {}, 'console_errors': [], 'external_requests': [], 'screens': [], 'notes': {}, 'changes': {}}
    ch = checks['changes']

    def watch(page):
        page.on('console', lambda m: m.type == 'error' and checks['console_errors'].append(m.text))
        page.on('pageerror', lambda e: checks['console_errors'].append(str(e)))
        page.on('request', lambda r: not r.url.startswith(f'http://127.0.0.1:{port}/')
                and not r.url.startswith('data:') and checks['external_requests'].append(r.url))

    def shot(page, path, full_phone):
        if full_phone:
            # A viewport as tall as the page, so the phone's sticky bottom bar sits at the bottom
            page.set_viewport_size({'width': 390, 'height': page.evaluate('document.documentElement.scrollHeight')})
            page.wait_for_timeout(150)
        page.locator('#stage').screenshot(path=str(path), animations='allow')
        if full_phone:
            page.set_viewport_size({'width': 390, 'height': 844})
        checks['screens'].append(str(path))

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path='/usr/bin/google-chrome')

            # 1. Portal screenshots: comments panel and agent notes closed, so the portal shows alone.
            for name, width, theme in VARIANTS:
                ctx = browser.new_context(viewport={'width': width, 'height': 900 if width > 600 else 844},
                                          color_scheme=theme, device_scale_factor=1)
                ctx.add_init_script(f"""try {{
                    localStorage.setItem('voice-mockup-comments-open', '0');
                    localStorage.setItem('voice-mockup-agent-notes', '0');
                    localStorage.setItem('voice-mockup-theme', '{theme}');
                }} catch (e) {{}}""")
                page = ctx.new_page()
                watch(page)
                page.goto(base + '#/login')
                page.wait_for_timeout(500)
                for stem, route, state in SHOTS:
                    goto(page, route, state)
                    checks['overflow'][f'{stem}-{name}'] = page.evaluate('document.documentElement.scrollWidth - window.innerWidth')
                    shot(page, OUT / f'{stem}-{name}.png', width < 600)
                if name == '1280-light':
                    goto(page, 'login', 'refused')
                    shot(page, OUT / 'login-refused-1280-light.png', False)
                    # Chosen file replaces the drop zone
                    goto(page, 'transcribe', 'empty')
                    ch['3_transcribe_disabled_without_file'] = page.evaluate('document.getElementById("transcribe-btn").disabled')
                    page.click('#drop [data-pick]')
                    page.wait_for_timeout(150)
                    ch['3_transcribe_enabled_with_file'] = not page.evaluate('document.getElementById("transcribe-btn").disabled')
                    ch['1_drop_hidden_with_file'] = not page.is_visible('#drop')
                    shot(page, OUT / 'transcribe-file-1280-light.png', False)
                ctx.close()

            # 2. Behaviour of the critique's changes, at 1280 and 390, light.
            ctx = browser.new_context(viewport={'width': 1280, 'height': 800}, color_scheme='light')
            ctx.add_init_script("""try { localStorage.setItem('voice-mockup-comments-open', '0');
                localStorage.setItem('voice-mockup-agent-notes', '0'); localStorage.setItem('voice-mockup-theme', 'light'); } catch (e) {}""")
            page = ctx.new_page()
            watch(page)
            # Engine line: the non-resident engine selected (a click on the radio itself, so no comment composer opens)
            page.goto(base + '#/render')
            page.wait_for_timeout(400)
            page.evaluate("document.querySelector('#engine-seg input[value=\"auk-flash\"]').click()")
            page.wait_for_timeout(150)
            ch['9_engine_hint'] = page.inner_text('#engine-hint')
            ch['9_speech_badge'] = page.inner_text('.p-top [data-badge="speech"]')
            shot(page, OUT / 'render-engine-1280-light.png', False)
            page.fill('#render-text', 'A short test line.')
            page.click('#render-btn')
            page.wait_for_timeout(300)
            ch['9_speech_badge_switching'] = page.inner_text('.p-top [data-badge="speech"]')
            page.wait_for_timeout(2000)
            ch['9_speech_badge_after_switch'] = page.inner_text('.p-top [data-badge="speech"]')
            ch['9_s2pro_models_badge_after_switch'] = page.inner_text('#s2pro-loaded')
            page.evaluate("document.querySelector('#engine-seg input[value=\"s2pro\"]').click()")
            goto(page, 'render', 'empty')
            goto(page, 'transcribe')
            goto(page, 'transcribe', 'running')
            ch['1_transcribe_btn_bottom_running_1280x800'] = page.evaluate(
                'Math.round(document.getElementById("transcribe-btn").getBoundingClientRect().bottom + scrollY)')
            ch['1_drop_visible_running'] = page.is_visible('#drop')
            goto(page, 'transcribe', 'done')
            ch['2_transcript'] = page.evaluate("""() => {
              const f = document.getElementById('transcribe-form').getBoundingClientRect();
              const t = document.getElementById('transcript').getBoundingClientRect();
              const x = getComputedStyle(document.querySelector('.p-transcript'));
              return { below_form: t.top >= f.bottom, same_width: Math.round(t.width) === Math.round(f.width),
                       text_max_width_px: x.maxWidth, overflow: x.overflowY,
                       actions_in_head: !!document.querySelector('#transcript .p-card-head [data-copy]') };
            }""")
            for mode in ('light', 'dark'):
                page.click(f'[data-mock="{mode}"]')
                page.wait_for_timeout(100)
                for sel in ('#engine-seg label:has(input:checked)', '[aria-labelledby="wording-label"] label:has(input:checked)'):
                    if 'engine' in sel:
                        goto(page, 'render')
                    else:
                        goto(page, 'transcribe')
                    v = page.evaluate(LUM_JS, sel)
                    ring = v['shadow'][v['shadow'].index('rgb'):]
                    ch[f'6_selected_segment_{mode}_{"engine" if "engine" in sel else "wording"}'] = {
                        'ring_vs_track': contrast(rgb(ring), rgb(v['track'])), 'text': v['color'], 'track': v['track']}
            page.click('[data-mock="light"]')
            goto(page, 'settings/api', 'done')
            ch['5_delete_button'] = page.evaluate("""() => { const cs = getComputedStyle(document.querySelector('#set-api [data-arm]'));
              return { color: cs.color, border: cs.borderTopColor, background: cs.backgroundColor, weight: cs.fontWeight, height: cs.height }; }""")
            ch['4_settings_tabs'] = {}
            for tab in ('hf', 'api', 'voices', 'models'):
                goto(page, f'settings/{tab}')
                ch['4_settings_tabs'][tab] = {
                    'shown': page.evaluate("[...document.querySelectorAll('.p-set')].filter(s => !s.hidden).map(s => s.id)"),
                    'page_height': page.evaluate('document.getElementById("portal").offsetHeight')}
            goto(page, 'settings/models', 'done')
            ch['7_after_nemotron_delete'] = page.inner_text('.p-top [data-badge="asr"]')
            ch['7_asr_badge_status'] = page.get_attribute('.p-top [data-badge="asr"]', 'data-status')
            page.click('[data-model="s2pro"] [data-arm]')
            page.click('[data-model="s2pro"] [data-arm]', delay=50)
            page.wait_for_timeout(1700)
            ch['7_after_s2pro_delete'] = page.inner_text('.p-top [data-badge="speech"]')
            ch['7_models_total'] = page.inner_text('#models-total')
            goto(page, 'transcribe', 'running')
            ch['8_download_step_visible'] = page.is_visible('[data-step-id="download"]')
            ch['8_asr_badge_running'] = page.inner_text('.p-top [data-badge="asr"]')
            goto(page, 'transcribe', 'done')
            ch['8_after_done_models'] = page.evaluate('document.querySelector("[data-model=nemotron]").dataset.state')
            ctx.close()

            ctx = browser.new_context(viewport={'width': 390, 'height': 844}, color_scheme='light')
            ctx.add_init_script("""try { localStorage.setItem('voice-mockup-agent-notes', '0'); localStorage.setItem('voice-mockup-theme', 'light'); } catch (e) {}""")
            page = ctx.new_page()
            watch(page)
            page.goto(base + '#/render')
            page.wait_for_timeout(400)
            page.fill('#render-text', 'A short test line.')
            page.click('#render-btn')
            page.wait_for_timeout(2700)
            ch['10_render_result_390'] = page.evaluate("""() => { const r = document.getElementById('render-result').getBoundingClientRect();
              return { top: Math.round(r.top), in_view: r.top >= 0 && r.top < innerHeight, focused: document.activeElement.textContent }; }""")
            goto(page, 'transcribe')
            page.click('#drop [data-pick]')
            page.click('#transcribe-btn')
            page.wait_for_timeout(3300)
            ch['10_transcript_390'] = page.evaluate("""() => { const r = document.getElementById('transcript').getBoundingClientRect();
              return { top: Math.round(r.top), in_view: r.top >= 0 && r.top < innerHeight, focused: document.activeElement.textContent }; }""")
            ctx.close()

            # 3. The owner's first view: comments panel and agent notes open. Note boxes must cover no control or card.
            for width, height, panel in ((1440, 1000, '1'), (1440, 1000, '0'), (1280, 800, '1'), (1280, 800, '0')):
                ctx = browser.new_context(viewport={'width': width, 'height': height}, color_scheme='light')
                ctx.add_init_script(f"""try {{ localStorage.setItem('voice-mockup-comments-open', '{panel}');
                    localStorage.setItem('voice-mockup-theme', 'light'); }} catch (e) {{}}""")
                page = ctx.new_page()
                watch(page)
                page.goto(base + '#/render')
                page.wait_for_timeout(600)
                key = f'{width}x{height}-panel-{"open" if panel == "1" else "closed"}'
                result = {'boxes': 0, 'overlaps': [], 'scrolled_overlaps': []}
                for route in ROUTES:
                    states = ['empty', 'running', 'refused'] if route == 'login' else ['empty', 'running', 'done', 'refused']
                    for state in states:
                        goto(page, route, state)
                        page.wait_for_timeout(100)
                        r = page.evaluate(OVERLAP_JS)
                        result['boxes'] += r['boxes']
                        result['overlaps'] += [f'{route} {state}: {o}' for o in r['overlaps']]
                        # Scrolled to the bottom, the sticky sidebar has slid down under the notes.
                        page.evaluate('window.scrollTo(0, document.documentElement.scrollHeight)')
                        page.wait_for_timeout(80)
                        r = page.evaluate(OVERLAP_JS)
                        result['scrolled_overlaps'] += [f'{route} {state}: {o}' for o in r['overlaps']]
                        page.evaluate('window.scrollTo(0, 0)')
                checks['notes'][key] = result
                if panel == '1':
                    for route in (['render', 'transcribe', 'settings/hf', 'settings/models'] if width == 1440 else ['render']):
                        goto(page, route, 'empty')
                        page.wait_for_timeout(200)
                        path = OUT / f'mockup-chrome-{route.replace("/", "-")}-{width}-light.png'
                        page.screenshot(path=str(path))
                        checks['screens'].append(str(path))
                ctx.close()
            legacy = OUT / 'mockup-chrome-1440-light.png'
            shutil.copy(OUT / 'mockup-chrome-render-1440-light.png', legacy)

            # 4. Comment layer: a click on the page header opens the composer; Save posts the record.
            ctx = browser.new_context(viewport={'width': 1440, 'height': 1000}, color_scheme='light')
            page = ctx.new_page()
            watch(page)
            page.goto(base + '#/render')
            page.wait_for_timeout(600)
            page.click('[data-view="render"] .p-head h1', position={'x': 20, 'y': 10})
            page.wait_for_timeout(200)
            checks['composer_open'] = page.is_visible('#composer')
            checks['composer_label'] = page.inner_text('#c-where')
            page.fill('#c-text', 'Self-check comment from the revise agent')
            page.click('#c-save')
            page.wait_for_timeout(800)
            checks['sync_line'] = page.inner_text('#sync')
            checks['pins_on_render'] = page.locator('#pins .pin').count()
            goto(page, 'settings/voices')
            page.click('[data-view="settings"] .p-head h1', position={'x': 20, 'y': 10})
            page.wait_for_timeout(200)
            checks['composer_label_settings_tab'] = page.inner_text('#c-where')
            page.fill('#c-text', 'Self-check comment on the Voices tab')
            page.click('#c-save')
            page.wait_for_timeout(800)
            checks['pins_on_settings_voices'] = page.locator('#pins .pin').count()
            goto(page, 'settings/hf')
            checks['pins_on_settings_hf'] = page.locator('#pins .pin').count()
            checks['agent_pins_on_settings_hf'] = page.locator('#agent-layer .agent-pin').count()
            checks['store_after_save'] = json.loads(store.read_text()) if store.exists() else None
            page.click('.p-side a[data-nav="render"]')
            page.wait_for_timeout(200)
            checks['nav_click_page'] = page.evaluate('document.getElementById("portal").dataset.page')
            page.fill('#render-text', 'A short test line.')
            page.click('#render-btn')
            page.wait_for_timeout(300)
            checks['render_running'] = page.evaluate('document.querySelector("[data-view=render]").dataset.state')
            page.wait_for_timeout(2000)
            checks['render_after'] = page.evaluate('document.querySelector("[data-view=render]").dataset.state')
            ctx.close()
            browser.close()
    finally:
        server.terminate()
        server.wait()
        log.close()
    checks['serve_log'] = (scratch / 'serve.log').read_text().splitlines()
    CHECKS.write_text(json.dumps(checks, indent=1))
    summary = {k: v for k, v in checks.items() if k not in ('screens', 'serve_log', 'notes')}
    summary['notes'] = {k: {'boxes': v['boxes'], 'overlaps': len(v['overlaps']), 'scrolled_overlaps': len(v['scrolled_overlaps'])}
                        for k, v in checks['notes'].items()}
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
