"""Draws assets/banner.svg: a quiet December night over snowy mountains.

Edit PROFILE below and run `python scripts/banner.py`. The sky is seeded, so
the stars and snow land in the same places every time you regenerate.
"""

import random
from pathlib import Path
from xml.sax.saxutils import escape

PROFILE = {
    "label": "SOFTWARE ENGINEER  ·  AI & INDUSTRIAL SYSTEMS",
    "name": "Med Amine Rachdi",
    "role": "Full-Stack & AI Engineer",
    "tagline": "Building calm software for loud factories.",
    "stack": ["TYPESCRIPT", "NODE", "NEXT.JS", "REACT NATIVE", "PYTHON", "AWS", "INDUSTRIAL IOT"],
}

W, H = 1200, 340
FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
MOON = (1010, 96)

OUT = Path(__file__).resolve().parent.parent / "assets" / "banner.svg"


def stars(rng):
    out = []
    while len(out) < 90:
        x, y = rng.uniform(10, W - 10), rng.uniform(8, 230)
        if (x - MOON[0]) ** 2 + (y - MOON[1]) ** 2 < 70 ** 2:
            continue
        r = rng.choice([0.6, 0.7, 0.8, 1.0, 1.0, 1.2, 1.5])
        op = rng.uniform(0.35, 0.95)
        if rng.random() < 0.35:
            dur = rng.uniform(2.8, 6.5)
            begin = rng.uniform(0, 5)
            anim = (f'<animate attributeName="opacity" values="{op:.2f};0.15;{op:.2f}" '
                    f'dur="{dur:.1f}s" begin="-{begin:.1f}s" repeatCount="indefinite"/>')
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#dbe9ff" opacity="{op:.2f}">{anim}</circle>')
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#dbe9ff" opacity="{op:.2f}"/>')
    # a few brighter four-point glints
    for x, y in [(842, 46), (1132, 168), (690, 28), (1168, 40)]:
        out.append(
            f'<g transform="translate({x},{y})" opacity="0.85">'
            f'<path d="M0 -6 L1 -1 L6 0 L1 1 L0 6 L-1 1 L-6 0 L-1 -1Z" fill="#e8f1ff">'
            f'<animate attributeName="opacity" values="1;0.35;1" dur="{rng.uniform(4, 7):.1f}s" repeatCount="indefinite"/></path></g>'
        )
    return "\n    ".join(out)


def snow(rng):
    out = []
    for _ in range(46):
        x = rng.uniform(0, W)
        r = rng.choice([0.8, 1.0, 1.2, 1.5, 1.8, 2.2])
        dur = rng.uniform(11, 24) * (1.6 - r / 3)
        begin = rng.uniform(0, dur)
        drift = rng.uniform(8, 22)
        op = rng.uniform(0.35, 0.75)
        out.append(
            f'<circle cx="{x:.1f}" cy="-10" r="{r}" fill="#eef5ff" opacity="{op:.2f}">'
            f'<animate attributeName="cy" from="-10" to="{H + 10}" dur="{dur:.1f}s" begin="-{begin:.1f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="cx" values="{x:.1f};{x + drift:.1f};{x:.1f}" dur="{dur / 2:.1f}s" begin="-{begin:.1f}s" repeatCount="indefinite"/>'
            f'</circle>'
        )
    return "\n    ".join(out)


def pine(x, base, h):
    w = h * 0.46
    tiers = []
    for bot, top, s in [(0.10, 0.55, 1.0), (0.36, 0.80, 0.74), (0.60, 1.0, 0.5)]:
        ww = w * s
        tiers.append(f"M{x:.1f} {base - h * top:.1f} L{x + ww / 2:.1f} {base - h * bot:.1f} "
                     f"L{x - ww / 2:.1f} {base - h * bot:.1f}Z")
    trunk = f'<rect x="{x - 1.5:.1f}" y="{base - h * 0.1:.1f}" width="3" height="{h * 0.12:.1f}" fill="#040a18"/>'
    return f'<path d="{" ".join(tiers)}" fill="#040a18"/>{trunk}'


def landscape():
    back = ("M560 340 L560 300 L640 262 L700 236 L742 214 L790 236 L838 204 L880 178 "
            "L930 212 L975 192 L1030 150 L1085 196 L1130 182 L1200 214 L1200 340Z")
    back_snow = ("M862 190 L880 178 L898 192 L889 189 L880 194 L871 188Z "
                 "M1012 165 L1030 150 L1050 167 L1040 163 L1031 170 L1022 162Z "
                 "M727 222 L742 214 L756 224 L748 222 L741 227Z")
    mid = ("M420 340 L420 318 L520 300 L610 282 L690 266 L760 248 L820 262 L900 236 "
           "L960 252 L1040 226 L1110 248 L1200 236 L1200 340Z")
    front = ("M0 340 L0 322 C140 314 300 318 460 314 C620 310 760 300 880 290 "
             "C980 282 1080 280 1200 276 L1200 340Z")
    trees = "".join(pine(x, b, h) for x, b, h in [
        (902, 292, 38), (924, 290, 52), (948, 289, 34), (1062, 283, 46), (1084, 282, 62),
        (1106, 281, 40), (1150, 279, 30), (1172, 278, 44), (790, 299, 28), (812, 298, 36),
    ])
    return f"""<path d="{back}" fill="#122a5a" opacity="0.85"/>
    <path d="{back_snow}" fill="#c6dcff" opacity="0.22"/>
    <path d="{mid}" fill="#0b1c40"/>
    <path d="{front}" fill="#071230"/>
    <path d="M0 322 C140 314 300 318 460 314 C620 310 760 300 880 290 C980 282 1080 280 1200 276"
          fill="none" stroke="#a9c8f5" stroke-opacity="0.18" stroke-width="1.2"/>
    {trees}"""


def text_block():
    p = PROFILE
    stack = "  /  ".join(p["stack"])
    return f"""<rect x="64" y="66" width="44" height="4" rx="2" fill="url(#accent)"/>
    <text x="64" y="102" font-family="{FONT}" font-size="14" font-weight="600" letter-spacing="3" fill="#8fbfff">{escape(p["label"])}</text>
    <text x="62" y="160" font-family="{FONT}" font-size="54" font-weight="700" fill="#eef4ff">{escape(p["name"])}</text>
    <text x="64" y="199" font-family="{FONT}" font-size="22" font-weight="500" fill="#c4d6f5">{escape(p["role"])}</text>
    <text x="64" y="238" font-family="{FONT}" font-size="18" fill="#93abd2">{escape(p["tagline"])}</text>
    <text x="64" y="292" font-family="{FONT}" font-size="13.5" font-weight="600" letter-spacing="2.2" fill="#7b9bd0">{escape(stack)}</text>"""


def main():
    rng = random.Random(1212)
    mx, my = MOON
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(PROFILE['name'])}: {escape(PROFILE['role'])}">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#030817"/>
      <stop offset="0.55" stop-color="#0a1736"/>
      <stop offset="1" stop-color="#173264"/>
    </linearGradient>
    <radialGradient id="moonGlow" cx="{mx}" cy="{my}" r="190" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#9cc4ff" stop-opacity="0.32"/>
      <stop offset="0.45" stop-color="#5f8fe0" stop-opacity="0.10"/>
      <stop offset="1" stop-color="#5f8fe0" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="haze" cx="300" cy="360" r="520" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#2a5bb0" stop-opacity="0.22"/>
      <stop offset="1" stop-color="#2a5bb0" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#5aa8ff"/>
      <stop offset="1" stop-color="#bfe0ff"/>
    </linearGradient>
    <linearGradient id="shoot" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#dbe9ff" stop-opacity="0"/>
      <stop offset="1" stop-color="#ffffff" stop-opacity="0.9"/>
    </linearGradient>
    <mask id="crescent">
      <circle cx="{mx}" cy="{my}" r="34" fill="#fff"/>
      <circle cx="{mx + 15}" cy="{my - 10}" r="30" fill="#000"/>
    </mask>
    <filter id="soft" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="3"/>
    </filter>
    <clipPath id="card"><rect width="{W}" height="{H}" rx="18"/></clipPath>
  </defs>
  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="url(#sky)"/>
    <rect width="{W}" height="{H}" fill="url(#haze)"/>
    <rect width="{W}" height="{H}" fill="url(#moonGlow)"/>
    {stars(rng)}
    <g opacity="0">
      <g transform="rotate(21.8)"><line x1="-90" y1="0" x2="0" y2="0" stroke="url(#shoot)" stroke-width="1.4" stroke-linecap="round"/></g>
      <animateTransform attributeName="transform" type="translate" values="560 40; 760 120" keyTimes="0;1" dur="1.1s" begin="3s;shootEnd.end+9s" id="shootRun"/>
      <animate attributeName="opacity" values="0;1;0" dur="1.1s" begin="shootRun.begin" id="shootEnd"/>
    </g>
    <circle cx="{mx}" cy="{my}" r="34" fill="#e9f2ff" mask="url(#crescent)" filter="url(#soft)" opacity="0.55"/>
    <circle cx="{mx}" cy="{my}" r="34" fill="#eef5ff" mask="url(#crescent)"/>
    {landscape()}
    {text_block()}
    {snow(rng)}
  </g>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="18" fill="none" stroke="#24407a" stroke-opacity="0.7"/>
</svg>
"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg, encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
