"""WCAG contrast of the page's text tokens on the surfaces they sit on, light and dark."""
def rgb(h):
    h = h.lstrip("#"); return [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
def mix(a, b, t):  # t of a over b
    return [x * t + y * (1 - t) for x, y in zip(a, b)]
def lum(c):
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
def ratio(f, b):
    l1, l2 = sorted([lum(f), lum(b)], reverse=True); return (l1 + 0.05) / (l2 + 0.05)
T = {
 "light": dict(card="#ffffff", page="#f5f5f5", input="#f5f5f5", band="#eeeeee", f0=("#000000", 1), f1=("#000000", .87), f2=("#000000", .54),
   success="#388e3c", warn="#e65100", error="#d32f2f", info="#0097a7", brand1="#1976d2", brand2="#64b5f6",
   success_text="#1b5e20", warn_text="#bf360c", error_text="#b71c1c", link="#1565c0", info_text="#1565c0", placeholder="#707070", primary="#1976d2"),
 "dark": dict(card="#303841", page="#252b32", input="#252b32", band="#404b54", f0=("#c3c3c3", 1), f1=("#a5a5a5", 1), f2=("#7d8791", 1),
   success="#4caf50", warn="#ff9800", error="#f44336", info="#00bcd4", brand1="#2196f3", brand2="#64b5f6",
   success_text="#81c784", warn_text="#ffb74d", error_text="#ff8a80", link="#64b5f6", info_text="#90caf9", placeholder="#96a0a9", primary="#1976d2"),
}
for name, t in T.items():
    card = rgb(t["card"])
    font = lambda k, bg: mix(rgb(t[k][0]), bg, t[k][1])
    rows = [
      ("font0 on card", font("f0", card), card), ("font1 on card", font("f1", card), card),
      ("font1 on page", font("f1", rgb(t["page"])), rgb(t["page"])), ("font0 on band", font("f0", rgb(t["band"])), rgb(t["band"])),
      ("font0 on input", font("f0", rgb(t["input"])), rgb(t["input"])), ("placeholder on input", rgb(t["placeholder"]), rgb(t["input"])),
      ("white on primary", rgb("#ffffff"), rgb(t["primary"])), ("white on armed delete", rgb("#ffffff"), rgb("#d32f2f")),
      ("info_text on active tab", rgb(t["info_text"]), mix(rgb(t["brand1"]), card, .14)), ("link on card", rgb(t["link"]), card),
    ]
    for tone, text in (("success", "success_text"), ("warn", "warn_text"), ("error", "error_text"), ("brand2", "info_text")):
        rows.append((f"{text} on card", rgb(t[text]), card))
        rows.append((f"{text} on {tone} badge", rgb(t[text]), mix(rgb(t[tone]), card, .15)))
    rows.append(("font0 on idle badge", font("f0", card), mix(font("f2", card), card, .15)))
    for tone in ("success", "warn", "error", "info"):
        bg = mix(rgb(t[tone]), card, .15); rows.append((f"font0 on {tone} banner", font("f0", bg), bg))
    for label, f, b in rows:
        r = ratio(f, b); print(f"{name:5} {label:34} {r:5.2f} {'ok' if r >= 4.5 else 'LOW'}")
