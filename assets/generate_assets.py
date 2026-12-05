"""Regenerates every local image asset (logo, hero illustration, icons). Run: python assets/generate_assets.py
Only needs Pillow (already installed with Streamlit). Output is committed, so running this is optional."""
import os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); ICONS = os.path.join(HERE, "icons"); os.makedirs(ICONS, exist_ok=True)

# ---- 24x24 stroke icons (currentColor is recoloured at render time) ----
ICON = {
 "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
 "database": '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 11v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
 "bars": '<path d="M5 20V10M12 20V4M19 20v-7"/>',
 "sparkles": '<path d="M11 3l1.8 4.7L17.5 9.5l-4.7 1.8L11 16l-1.8-4.7L4.5 9.5l4.7-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
 "shield": '<path d="M12 3l8 3v6c0 4.5-3.2 8-8 9-4.8-1-8-4.5-8-9V6z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
 "input": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/>',
 "link": '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
 "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3c2.5 2.7 3.8 5.7 3.8 9S14.500 18.300 12 21c-2.500-2.700-3.800-5.700-3.800-9S9.500 5.700 12 3z"/>',
 "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
 "layers": '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5"/><path d="m3 17 9 5 9-5"/>',
 "history": '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l3 2"/>',
 "dashboard": '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>',
 "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 8h.01"/>',
 "home": '<path d="m3 11 9-8 9 8"/><path d="M5 10v10h14V10"/>',
 "check": '<path d="m5 13 4 4L19 7"/>',
 "x": '<path d="M6 6l12 12M18 6 6 18"/>',
 "alert": '<path d="M12 3 2 20h20z"/><path d="M12 10v4"/><path d="M12 17h.01"/>',
 "help": '<circle cx="12" cy="12" r="9"/><path d="M9.500 9.500a2.600 2.600 0 1 1 3.600 2.400c-.7.400-1.100 1-1.100 1.800"/><path d="M12 17h.01"/>',
 "hash": '<path d="M5 9h14M5 15h14M10 3 8 21M16 3l-2 21"/>',
 "file": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/><path d="M9 13h6M9 17h6"/>',
 "news": '<path d="M4 5h13v14H6a2 2 0 0 1-2-2z"/><path d="M17 9h3v8a2 2 0 0 1-2 2"/><path d="M7 9h7M7 13h7M7 16h4"/>',
 "book": '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5"/><path d="M9 7h6"/>',
 "cpu": '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="10" y="10" width="4" height="4"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>',
 "code": '<path d="m8 8-5 4 5 4"/><path d="m16 8 5 4-5 4"/><path d="m14 5-4 14"/>',
 "download": '<path d="M12 4v11"/><path d="m7 11 5 5 5-5"/><path d="M5 20h14"/>',
 "copy": '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
 "trash": '<path d="M4 7h16"/><path d="M9 7V4h6v3"/><path d="M6 7l1 13h10l1-13"/>',
 "arrow": '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
 "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.500"/>',
 "scale": '<path d="M12 3v18"/><path d="M5 7h14"/><path d="M5 7 2 14a3 3 0 0 0 6 0z"/><path d="M19 7l-3 7a3 3 0 0 0 6 0z"/><path d="M8 21h8"/>',
 "eye": '<path d="M2 12s3.600-7 10-7 10 7 10 7-3.600 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
}
for name, body in ICON.items():
    open(os.path.join(ICONS, f"{name}.svg"), "w", encoding="utf-8").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')

# ---- logo (shield + check + magnifier) ----
LOGO = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2f6bff"/><stop offset="1" stop-color="#0a2a66"/></linearGradient></defs>
<rect width="128" height="128" rx="30" fill="url(#g)"/>
<path d="M64 20 98 32v28c0 22-14 38-34 46-20-8-34-24-34-46V32z" fill="#fff" fill-opacity=".14" stroke="#fff" stroke-width="5" stroke-linejoin="round"/>
<path d="m46 62 13 13 24-27" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="88" cy="88" r="15" fill="#0a2a66" stroke="#7fb0ff" stroke-width="5"/><path d="m99 99 13 13" stroke="#7fb0ff" stroke-width="7" stroke-linecap="round"/></svg>'''
open(os.path.join(HERE, "logo.svg"), "w", encoding="utf-8").write(LOGO)
S = 512; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
grad = Image.new("RGBA", (S, S))
gp = grad.load()
for y in range(S):
    for x in range(S):
        t = (x + y) / (2 * S); gp[x, y] = (int(47 + (10 - 47) * t), int(107 + (42 - 107) * t), int(255 + (102 - 255) * t), 255)
mask = Image.new("L", (S, S), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, S, S), 120, fill=255); im.paste(grad, (0, 0), mask)
k = S / 128; P = lambda pts: [(x * k, y * k) for x, y in pts]
d.polygon(P([(64, 20), (98, 32), (98, 60), (92, 80), (64, 106), (36, 80), (30, 60), (30, 32)]), outline="white", width=int(5 * k))
d.line(P([(46, 62), (59, 75), (83, 48)]), fill="white", width=int(9 * k), joint="curve")
d.ellipse([(73 * k, 73 * k), (103 * k, 103 * k)], fill=(10, 42, 102), outline=(127, 176, 255), width=int(5 * k))
d.line(P([(99, 99), (112, 112)]), fill=(127, 176, 255), width=int(7 * k))
im.save(os.path.join(HERE, "logo.png"))
im.resize((64, 64), Image.LANCZOS).save(os.path.join(HERE, "favicon.png"))

# ---- hero illustration (static artwork, contains no data) ----
HERO = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 440">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".16"/><stop offset="1" stop-color="#ffffff" stop-opacity=".04"/></linearGradient>
<linearGradient id="card" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#eef3ff"/></linearGradient>
<filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#04122e" flood-opacity=".35"/></filter>
</defs>
<rect x="8" y="8" width="544" height="424" rx="34" fill="url(#bg)" stroke="#fff" stroke-opacity=".25"/>
<g stroke="#9fc2ff" stroke-width="2" stroke-dasharray="5 6" fill="none" opacity=".8">
<path d="M120 105C170 125 200 150 250 175"/><path d="M110 335C160 310 200 285 250 262"/><path d="M455 100C410 125 380 150 335 175"/><path d="M458 338C410 312 380 288 335 262"/></g>
<g filter="url(#sh)">
<rect x="205" y="95" width="150" height="250" rx="20" fill="url(#card)"/>
<rect x="225" y="120" width="70" height="10" rx="5" fill="#0a2a66"/>
<rect x="225" y="142" width="110" height="7" rx="3.5" fill="#c4d3f5"/><rect x="225" y="158" width="100" height="7" rx="3.5" fill="#c4d3f5"/><rect x="225" y="174" width="108" height="7" rx="3.5" fill="#c4d3f5"/>
<rect x="225" y="200" width="110" height="42" rx="12" fill="#e6f4ea"/><circle cx="246" cy="221" r="11" fill="#188038"/><path d="m240 221 5 5 8-9" stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/><rect x="264" y="212" width="58" height="8" rx="4" fill="#188038" opacity=".8"/><rect x="264" y="226" width="40" height="6" rx="3" fill="#188038" opacity=".4"/>
<rect x="225" y="256" width="110" height="10" rx="5" fill="#dbe5fb"/><rect x="225" y="256" width="82" height="10" rx="5" fill="#2563eb"/>
<rect x="225" y="282" width="52" height="30" rx="10" fill="#fef3e0"/><rect x="283" y="282" width="52" height="30" rx="10" fill="#fce8e6"/></g>
<g filter="url(#sh)">
<rect x="48" y="62" width="130" height="62" rx="16" fill="url(#card)"/><circle cx="76" cy="93" r="14" fill="#e8f0fe"/><path d="M69 93h14M76 86v14" stroke="#2563eb" stroke-width="3" stroke-linecap="round"/><rect x="98" y="82" width="62" height="8" rx="4" fill="#0a2a66"/><rect x="98" y="98" width="46" height="6" rx="3" fill="#c4d3f5"/>
<rect x="38" y="306" width="140" height="62" rx="16" fill="url(#card)"/><circle cx="66" cy="337" r="14" fill="#f3e5f5"/><path d="M59 337l5 5 9-10" stroke="#7b1fa2" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/><rect x="88" y="326" width="68" height="8" rx="4" fill="#0a2a66"/><rect x="88" y="342" width="50" height="6" rx="3" fill="#c4d3f5"/>
<rect x="382" y="62" width="130" height="62" rx="16" fill="url(#card)"/><circle cx="410" cy="93" r="14" fill="#e0f2f1"/><circle cx="410" cy="93" r="6" stroke="#00796b" stroke-width="3" fill="none"/><rect x="432" y="82" width="62" height="8" rx="4" fill="#0a2a66"/><rect x="432" y="98" width="46" height="6" rx="3" fill="#c4d3f5"/>
<rect x="384" y="308" width="140" height="62" rx="16" fill="url(#card)"/><circle cx="412" cy="339" r="14" fill="#eceff1"/><rect x="405" y="334" width="14" height="10" rx="2" fill="#5f6368"/><rect x="434" y="328" width="68" height="8" rx="4" fill="#0a2a66"/><rect x="434" y="344" width="50" height="6" rx="3" fill="#c4d3f5"/></g>
<g filter="url(#sh)"><circle cx="338" cy="326" r="38" fill="#0a2a66" stroke="#7fb0ff" stroke-width="8"/><path d="M366 354l32 32" stroke="#7fb0ff" stroke-width="14" stroke-linecap="round"/><path d="M322 326l12 12 22-26" stroke="#fff" stroke-width="8" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>
</svg>'''
open(os.path.join(HERE, "hero.svg"), "w", encoding="utf-8").write(HERO)
print("assets written:", len(os.listdir(ICONS)), "icons + logo.svg/png + favicon.png + hero.svg")
