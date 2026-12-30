"""Page 07, Delivery in Motion - the report half. Called from build_report.py.

Page 02's finding, shown as movement by the HTML Content Secure visual from AppSource. Page 02
stays as it is: its tables sort and export, and it does not depend on an installed visual.
"""

from __future__ import annotations

from milestone_pbir import CARD, MUTED, RULE, Fields, colour, dynamic_text, lit, no_chrome, obj, page, visual
from track_templates import CSS

PAGE_NAME = "pgInMotion"
REF = "07 / DELIVERY IN MOTION"
# HTML Content Secure (HTML Content (lite) before version 2.0). Certified, free, from AppSource.
HTML_VISUAL = "htmlContent443BE3AD55E043BF878BED274D3A6865"
F = Fields("Track Metrics")
# One line, and no single quotes: the setting is stored as a quoted literal in visual.json.
CSS_LITERAL = " ".join(CSS.split("\n"))
assert "'" not in CSS_LITERAL

VISUALS = ["A headline with the late rate and the reason for it",
           "Every delivery against its promise, in motion",
           "Second Class late rate under a longer promise",
           "Days promised and taken, by mode"]


def html(name, x, y, w, h, z, measure: str, alt: str, card: bool = True) -> dict:
    chrome = no_chrome()
    if card:
        chrome["background"] = obj(show=lit(True), color=colour(CARD), transparency=lit(0.0))
        chrome["border"] = obj(show=lit(True), color=colour(RULE), radius=lit(4))
    chrome["general"] = obj(altText=lit(alt))
    return visual(
        name, HTML_VISUAL, x, y, w, h, z,
        query={"queryState": {"content": {"projections": [F.m(measure)]}}},
        objects={
            "stylesheet": obj(stylesheet=lit(CSS_LITERAL)),
            "contentFormatting": obj(noDataMessage=lit("No shipped orders for this selection.")),
            # Without this the visual treats the report as one made in version 1.6 and applies the
            # old version's default styles.
            "compatibility": obj(legacyRendering=lit(False)),
        },
        container=chrome)


def build(masthead, slicer) -> tuple[dict, list[dict]]:
    """masthead and slicer are build_report's own, so the page matches the others."""
    # No title or standfirst: the headline measure is both.
    v = [n for n in masthead("Track", "", "", REF) if n["name"] not in ("vTitleTrack", "vStandTrack")]
    v += [
        html("vHeadTrack", 24, 72, 1200, 82, 100, "Track Headline HTML",
             "Headline: the share of orders that arrive late, and why", card=False),
        slicer("vYearTrack", 1264, 70, 152, 84, 200, "Date", "Year", "YEAR"),
        html("vLanesTrack", 24, 164, 1392, 476, 300, "Track Lanes HTML",
             "Four lanes, one for each shipping mode. Dots move along a line of days and turn red when they pass the promised day"),
        html("vWhatIfTrack", 24, 656, 740, 196, 310, "Track What If HTML",
             "Share of Second Class orders late under a promise of two to six days"),
        html("vModesTrack", 780, 656, 636, 196, 320, "Track Modes HTML",
             "Days promised, average days taken and late orders for each shipping mode"),
        dynamic_text("vFootTrack", 18, 858, 1398, 28, 400, F.expr("Track Footnote"), size=9.0, color=MUTED),
    ]
    return page(PAGE_NAME, "Delivery in motion"), v
