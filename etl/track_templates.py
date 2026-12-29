"""The HTML and CSS behind page 07, Delivery in Motion.

One copy, used twice: etl/track_model.py turns each template into a DAX expression, and
etl/track_preview.py fills the same template in Python from data/ to draw and check the page.

The page is drawn by HTML Content Secure, the certified AppSource visual, so there are no scripts.
The movement is CSS keyframes, which that visual allows. How it works:

* Each dot already sits where it finishes. Its animation only says where it starts, so a viewer
  who has asked their computer for less motion gets the finished chart straight away.
* Every dot travels at the same speed, so the time it takes is the days its order took.
* Every dot is black. A red layer over the late zone, blended with "lighten", turns whatever is
  black beneath it red and leaves the pale background alone, so a dot changes exactly as it crosses
  the line and no colour has to be timed.
* The measures only count: they write a lane's promise (p2), a day (d5) and how many dots. All of
  the geometry is in the stylesheet, which sits in the visual's Stylesheet setting.
"""

from __future__ import annotations

import re

DOTS = 25                                   # dots in each lane, so one dot is 4% of its orders
MAX_DAY = 6
START, FIRST, STEP, SPEED = 226, 290, 138, 400   # px, px, px a day, px a second


def at(day: int) -> int:
    return FIRST + day * STEP


def _track_css() -> str:
    out = []
    for d in range(MAX_DAY + 1):
        far = at(d) - START
        out.append(f".d{d} {{ left: {at(d) - 50}px; }}")
        out.append(f".d{d} i {{ animation-name: go{d}; animation-duration: {far / SPEED:.2f}s; }}")
        out.append(f"@keyframes go{d} {{ from {{ transform: translateX(-{far}px); }} }}")
    for p in range(MAX_DAY + 1):
        line = at(p) + STEP // 2
        out.append(f".p{p} .zone {{ left: {line}px; width: {at(MAX_DAY) + STEP // 2 - line}px; }}")
        out.append(f".p{p}::after {{ left: {line + 3}px; width: {at(MAX_DAY) + STEP // 2 - line - 3}px; }}")
    # A scattered start, so a column does not set off as one block.
    for k in range(1, DOTS + 1):
        out.append(f".day i:nth-child({k}) {{ animation-delay: {0.3 + (k * 7 % DOTS) * 0.035:.2f}s; }}")
    return "\n".join(out)


CSS = """
* { box-sizing: border-box; }
#htmlContent { font-family: "Segoe UI", sans-serif; color: #3A3A3C; }
h1, h2, p { margin: 0; }
h1 { font-size: 28px; line-height: 1.25; font-weight: 600; color: #000000; }
.sub { margin-top: 4px; font-size: 15px; line-height: 1.4; }
.panel { position: relative; padding: 12px 18px; }
h2 { font-size: 17px; line-height: 1.35; font-weight: 600; color: #000000; }
.note { margin: 1px 0 8px; font-size: 13px; line-height: 1.4; color: #636366; }
.axis { position: absolute; left: 0; right: 0; top: 62px; font-size: 13px; line-height: 18px; color: #636366; }
.axis span { position: absolute; width: 100px; text-align: center; }
.lanes { position: absolute; left: 0; right: 0; top: 86px; }
.lane { position: relative; height: 96px; border-top: 1px solid #E5E5EA; isolation: isolate; }
.lane::after { content: ""; position: absolute; top: 0; bottom: 0; background: #B3261E; mix-blend-mode: lighten; pointer-events: none; }
.zone { position: absolute; top: 0; bottom: 0; background: #FBF0EF; border-left: 3px solid #FF6A00; }
.who { position: absolute; left: 18px; top: 16px; font-size: 13px; line-height: 1.4; color: #636366; }
.who b { display: block; font-size: 17px; line-height: 24px; font-weight: 600; color: #000000; }
.day { position: absolute; top: 7px; width: 100px; display: grid; grid-auto-flow: column; grid-template-rows: repeat(5, 14px); gap: 3px 4px; justify-content: center; }
.day i { display: block; width: 14px; height: 14px; border-radius: 50%; background: #000000; animation-timing-function: linear; animation-fill-mode: backwards; }
.rate { position: absolute; left: 1222px; top: 20px; font-size: 13px; line-height: 18px; color: #636366; }
.rate b { display: block; font-size: 28px; line-height: 32px; font-weight: 600; color: #B3261E; }
table { width: 100%; table-layout: fixed; border-collapse: separate; border-spacing: 0; font-variant-numeric: tabular-nums; }
th, td { height: 30px; padding: 0 8px; border-top: 1px solid #E5E5EA; text-align: right; font-size: 14px; font-weight: 400; }
th:first-child { text-align: left; }
thead th { height: 26px; border-top: 0; font-size: 12px; color: #636366; }
.bars th, .bars td { height: 23px; padding: 0; border-top: 0; }
.bars td { font-weight: 600; color: #000000; }
.bars i { display: block; height: 14px; background: #C7C7CC; }
.bars .now { background: #B3261E; }
""".strip() + "\n" + _track_css() + "\n@media (prefers-reduced-motion: reduce) { .day i { animation: none !important; } }"

_AXIS = "".join(f"<span style='left:{at(d) - 50}px'>{'Same day' if d == 0 else '1 day' if d == 1 else f'{d} days'}</span>"
                for d in range(MAX_DAY + 1))

T = {
    "headline": "<h1>{title}</h1><p class='sub'>{sub}</p>",
    "track": ("<div class='panel'><h2>Every delivery against its promise</h2><p class='note'>Each dot is 4% of that "
              "mode's orders. The orange line is the promise: a dot that passes it is late.</p></div>"
              "<div class='axis'>" + _AXIS + "</div><div class='lanes'>{lanes}</div>"),
    "lane": ("<div class='lane p{promise}'><div class='zone'></div><div class='who'><b>{name}</b>{words}<br>{orders} orders</div>"
             "{days}<div class='rate'><b>{late}</b>late</div></div>"),
    "day": "<div class='day d{day}'>{dots}</div>",
    "whatif": ("<div class='panel'><h2>{title}</h2><p class='note'>Second Class orders late, if the promise were longer</p>"
               "<table class='bars'><tbody>{rows}</tbody></table></div>"),
    "whatif_row": ("<tr><th scope='row' style='width:20%'>{label}</th><td style='width:70%'><i class='{cls}' style='width:{w}%'></i></td>"
                   "<td style='width:10%'>{late}</td></tr>"),
    "modes": ("<div class='panel'><h2>What each mode promises, and takes</h2><table><thead><tr><th scope='col' style='width:34%'>Days</th>"
              "<th scope='col' style='width:22%'>Promised</th><th scope='col' style='width:22%'>Average</th>"
              "<th scope='col' style='width:22%'>Late orders</th></tr></thead><tbody>{rows}</tbody></table></div>"),
    "mode": "<tr><th scope='row'>{name}</th><td>{promise}</td><td>{average}</td><td>{late}</td></tr>",
    "empty": "<div class='panel'><p class='note'>No shipped orders for this selection.</p></div>",
}


def dax(key: str, **expr: str) -> str:
    """The template as one DAX string expression, each {slot} replaced by the DAX given for it."""
    out = []
    for i, part in enumerate(re.split(r"\{(\w+)\}", T[key])):
        if i % 2:
            out.append(expr.pop(part))
        elif part:
            assert '"' not in part, key
            out.append(f'"{part}"')
    assert not expr, f"{key}: unused {list(expr)}"
    return " & ".join(out)


def fill(key: str, **value) -> str:
    """The template as finished HTML."""
    return re.sub(r"\{(\w+)\}", lambda m: str(value[m[1]]), T[key])
