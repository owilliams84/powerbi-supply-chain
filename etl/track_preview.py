"""Draw page 07 without Power BI, check its HTML against HTML Content Secure's published rules, and
write the DAX that checks the live model.

    python etl/track_preview.py [out.html]

The figures are counted in pandas from data/, for all years and for each one, then put through the
same templates the DAX measures use. etl/checks/verify_track.dax holds the finished HTML and asks
the model whether its measures return exactly that, so nothing in the check comes from DAX.
"""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd

from track_templates import CSS, DOTS, MAX_DAY, T, fill

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
WORDS = ["none", "one", "two", "three", "four", "five", "six"]

# https://html-content.com/docs/sanitization, version 2.0: only what this page uses is listed.
ALLOWED_TAGS = {"div", "h1", "h2", "p", "span", "b", "i", "br", "table", "thead", "tbody", "tr", "th", "td"}
ALLOWED_ATTRS = {"class", "style", "scope"}
ALLOWED_AT_RULES = {"media", "keyframes"}
BLOCKED_CSS = re.compile(r"url\(|expression\(|attr\(|behavior\s*:|javascript:|vbscript:|data:|progid:", re.I)


def half_up(x: float, places: int = 0) -> float:
    """DAX's FORMAT rounds halves away from zero; Python's f-strings round them to even."""
    return int(x * 10 ** places + 0.5 + 1e-9) / 10 ** places


def pct(x: float) -> str:
    return f"{half_up(100 * x):.0f}%"


def load() -> pd.DataFrame:
    f = pd.concat([pd.read_csv(p) for p in sorted(DATA.glob("fact_order_line_*.csv"))], ignore_index=True)
    mode = pd.read_csv(DATA / "dim_shipping_mode.csv")[["ModeKey", "ShippingMode"]]
    out = pd.read_csv(DATA / "dim_outcome.csv")[["OutcomeKey", "IsCancelled"]]
    f = f.merge(mode, on="ModeKey").merge(out, on="OutcomeKey")
    f = f[f.IsCancelled == "No"].drop_duplicates("OrderID")
    return f.assign(Year=f.Date.str[:4].astype(int), Late=f.IsLate == "Yes")


def panels(s: pd.DataFrame, period: str) -> dict[str, str]:
    lanes, modes = [], []
    for (promise, name), g in s.groupby(["PromisedDays", "ShippingMode"]):
        days, given = [], 0
        for d in range(MAX_DAY + 1):
            upto = int(DOTS * (g.ActualDays <= d).mean() + 0.5)
            if upto > given:
                days.append(fill("day", day=d, dots="<i></i>" * (upto - given)))
            given = upto
        assert given == DOTS, (name, given)
        words = "Promised same day" if promise == 0 else f"Promised in {promise} day{'s' if promise > 1 else ''}"
        lanes.append(fill("lane", promise=promise, name=name, words=words, orders=f"{len(g):,}", days="".join(days),
                          late=pct(g.Late.mean())))
        modes.append(fill("mode", name=name, promise=promise, average=f"{half_up(g.ActualDays.mean(), 1):.1f}",
                          late=f"{int(g.Late.sum()):,}"))
    second, standard = (s[s.ShippingMode == m] for m in ("Second Class", "Standard Class"))
    ratio = second.Late.mean() / standard.Late.mean()
    assert abs(second.ActualDays.mean() - standard.ActualDays.mean()) < 0.1 and abs(ratio - 2) < 0.15
    today = int(second.PromisedDays.iloc[0])
    late = {d: (second.ActualDays > d).mean() for d in range(today, MAX_DAY + 1)}
    assert abs(late[4] / late[today] - 0.5) < 0.05
    return {
        "Track Headline HTML": fill(
            "headline", title=f"{pct(s.Late.mean())} of orders arrive late, and the promise is the reason",
            sub="Second Class and Standard Class take the same time. Second Class is late twice as often because it "
                f"promises {WORDS[today]} days, not {WORDS[int(standard.PromisedDays.iloc[0])]}."),
        "Track Lanes HTML": fill("track", lanes="".join(lanes)),
        "Track What If HTML": fill("whatif", title="Promise four days and the late rate halves", rows="".join(
            fill("whatif_row", label=f"{d} days" + (", today" if d == today else ""), cls="now" if d == today else "then",
                 w=f"{half_up(100 * v, 1):.1f}", late=pct(v)) for d, v in late.items())),
        "Track Modes HTML": fill("modes", rows="".join(modes)),
        "Track Footnote": f"{period}: {len(s):,} shipped orders. Cancelled orders and suspected fraud are left out. "
                          "Source: DataCo, Mendeley Data, CC BY 4.0.",
    }


class Rules(HTMLParser):
    def __init__(self):
        super().__init__()
        self.open: list[str] = []

    def handle_starttag(self, tag, attrs):
        assert tag in ALLOWED_TAGS, f"<{tag}> is not one of the tags checked against the rules"
        for name, value in attrs:
            assert name in ALLOWED_ATTRS and not BLOCKED_CSS.search(value or ""), (tag, name, value)
        if tag != "br":
            self.open.append(tag)

    def handle_endtag(self, tag):
        assert self.open and self.open.pop() == tag, f"unbalanced </{tag}>"


def check(html: str) -> None:
    p = Rules()
    p.feed(html)
    p.close()
    assert not p.open, p.open


def main() -> None:
    assert not BLOCKED_CSS.search(CSS)
    assert set(re.findall(r"@([\w-]+)", CSS)) == ALLOWED_AT_RULES
    s = load()
    states = {"All years": (None, panels(s, "Jan 2015 to Jan 2018"))}
    for y, g in s.groupby("Year"):
        states[str(y)] = (y, panels(g, "Jan 2018 to Jan 2018" if y == 2018 else str(y)))
    rows = []
    for label, (y, built) in states.items():
        for name, text in built.items():
            check(text)
            assert '"' not in text
            value = f"[{name}]" if y is None else f"CALCULATE([{name}], 'Date'[Year] = {y})"
            rows.append(f'ROW("Check", "{label}: {name}", "Pass", {value} == "{text}")')
    check(T["empty"])
    (ROOT / "etl" / "checks" / "verify_track.dax").write_text(
        "// Page 07, Delivery in Motion: run in Power BI Desktop's DAX query view, after a refresh.\n"
        f"// {len(rows)} checks. Each compares a measure with the text worked out in pandas by etl/track_preview.py,\n"
        "// which wrote this file. Every row should say True.\n\n"
        "EVALUATE\nUNION(\n    " + ",\n    ".join(rows) + "\n)\n", encoding="utf-8", newline="\n")
    print(f"HTML and stylesheet pass the visual's published rules; {len(rows)} checks written")
    if len(sys.argv) > 1:
        import track_page
        import build_report
        boxes = []
        for v in track_page.build(build_report.masthead, build_report.slicer)[1]:
            if v["visual"]["visualType"] != track_page.HTML_VISUAL:
                continue
            pos = v["position"]
            name = v["visual"]["query"]["queryState"]["content"]["projections"][0]["nativeQueryRef"]
            card = name != "Track Headline HTML"
            doc = ("<!doctype html><style>body{margin:0}#htmlViewer{width:100vw;height:100vh;overflow:auto}</style>"
                   f"<style>{CSS}</style><div id='htmlViewer'><div id='htmlContent'><div>{states['All years'][1][name]}</div></div></div>")
            boxes.append(f'<iframe title="{name}" srcdoc="{doc.replace("&", "&amp;").replace(chr(34), "&quot;")}" '
                         f'style="position:absolute;left:{pos["x"]}px;top:{pos["y"]}px;width:{pos["width"]}px;'
                         f'height:{pos["height"]}px;box-sizing:border-box;border:{"1px solid #E5E5EA" if card else "0"};'
                         f'border-radius:4px;background:{"#fff" if card else "transparent"}"></iframe>')
        Path(sys.argv[1]).write_text(
            "<!doctype html><meta charset='utf-8'><body style='margin:0;width:1440px;height:900px;background:#F5F5F7;"
            "position:relative'><div style='height:60px;background:#000'></div>" + "".join(boxes), encoding="utf-8")


if __name__ == "__main__":
    main()
