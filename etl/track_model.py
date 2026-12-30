"""The measures behind page 07, Delivery in Motion. Installed by etl/build_model.py.

Four measures return HTML for the HTML Content Secure visual; the markup and stylesheet are in
etl/track_templates.py. Counts and rates come from the hand-written measures in Metrics, so this
page cannot disagree with page 02.

The dots are quantiles: a lane's orders are lined up by days taken and every twenty-fifth is drawn.
A day gets INT(25 x share up to and including it + 0.5) dots, less those already given to earlier
days, so a lane always adds up to 25.
"""

from __future__ import annotations

from pathlib import Path

from milestone_pbir import add_table_refs, measure as M, measure_table_tmdl, write_lines
from track_templates import DOTS, MAX_DAY, dax

ENTITY = "Track Metrics"
SECOND = "'Shipping Mode'[Shipping Mode] = \"Second Class\""
STANDARD = "'Shipping Mode'[Shipping Mode] = \"Standard Class\""
MODES = "FILTER(VALUES('Shipping Mode'), [Shipped Orders] > 0)"


# en-US is pinned in every FORMAT so a width can never come out as "80,1%" on another locale.
def share(e: str) -> str:
    return f'FORMAT({e}, "0%", "en-US")'


def count(e: str) -> str:
    return f'FORMAT({e} + 0, "#,0", "en-US")'


def number_word(e: str) -> str:
    return f'SWITCH({e}, 0, "none", 1, "one", 2, "two", 3, "three", 4, "four", 5, "five", 6, "six", FORMAT({e}, "0"))'


def ready(body: str) -> str:
    return f"IF([Shipped Orders] > 0, {body}, {dax('empty')})"


def measures() -> list[dict]:
    return [
        M("Track Headline HTML", f"""
VAR _late = [Late Rate %]
VAR _secondDays = CALCULATE([Average Actual Days], {SECOND})
VAR _standardDays = CALCULATE([Average Actual Days], {STANDARD})
VAR _ratio = DIVIDE(CALCULATE([Late Rate %], {SECOND}), CALCULATE([Late Rate %], {STANDARD}))
VAR _secondPromise = CALCULATE(MAX('Shipping Mode'[Promised Days]), {SECOND})
VAR _standardPromise = CALCULATE(MAX('Shipping Mode'[Promised Days]), {STANDARD})
VAR _sameTime = ABS(_secondDays - _standardDays) < 0.1 && _ratio > 1
VAR _often = IF(ABS(_ratio - 2) < 0.15, "twice as often", FORMAT(_ratio, "0.0", "en-US") & " times as often")
VAR _title = {share('_late')} & " of orders arrive late" & IF(_sameTime, ", and the promise is the reason", "")
VAR _sub =
    IF(
        _sameTime,
        "Second Class and Standard Class take the same time. Second Class is late " & _often & " because it promises "
            & {number_word('_secondPromise')} & " days, not " & {number_word('_standardPromise')} & ".",
        "Second Class takes " & FORMAT(_secondDays, "0.0", "en-US") & " days on average and Standard Class "
            & FORMAT(_standardDays, "0.0", "en-US") & "."
    )
RETURN
    {ready(dax('headline', title='_title', sub='_sub'))}""", None,
          "Page 07's headline as HTML: the late rate, and why Second Class is late more often than Standard Class. "
          "It blames the promise only while the two modes take the same time, to within a tenth of a day."),

        M("Track Lanes HTML", f"""
VAR _lanes =
    CONCATENATEX(
        {MODES},
        VAR _promise = 'Shipping Mode'[Promised Days]
        VAR _shipped = [Shipped Orders]
        VAR _byDay =
            ADDCOLUMNS(
                GENERATESERIES(0, {MAX_DAY}),
                "@UpTo", VAR _d = [Value] RETURN DIVIDE(CALCULATE([Shipped Orders], 'Order Lines'[Actual Days] <= _d), _shipped) + 0,
                "@Before", VAR _d = [Value] RETURN DIVIDE(CALCULATE([Shipped Orders], 'Order Lines'[Actual Days] < _d), _shipped) + 0
            )
        VAR _days =
            CONCATENATEX(
                _byDay,
                VAR _dots = INT({DOTS} * [@UpTo] + 0.5) - INT({DOTS} * [@Before] + 0.5)
                VAR _marks = REPT("<i></i>", _dots)
                RETURN
                    IF(_dots > 0, {dax('day', day='[Value]', dots='_marks')}, ""),
                "",
                [Value], ASC
            )
        VAR _words =
            SWITCH(_promise, 0, "Promised same day", 1, "Promised in 1 day", "Promised in " & _promise & " days")
        VAR _name = 'Shipping Mode'[Shipping Mode]
        RETURN
            {dax('lane', promise='_promise', name='_name', words='_words', orders=count('_shipped'), days='_days', late=share('[Late Rate %] + 0'))},
        "",
        'Shipping Mode'[Promised Days], ASC
    )
RETURN
    {ready(dax('track', lanes='_lanes'))}""", None,
          "Page 07's moving chart as HTML: a lane for each shipping mode and 25 dots in each, placed by the days "
          "their orders took. The movement is in the visual's stylesheet; this measure only counts."),

        M("Track What If HTML", f"""
VAR _shipped = CALCULATE([Shipped Orders], {SECOND})
VAR _today = CALCULATE(MAX('Shipping Mode'[Promised Days]), {SECOND})
VAR _late =
    ADDCOLUMNS(
        GENERATESERIES(_today, {MAX_DAY}),
        "@Late", VAR _d = [Value] RETURN DIVIDE(CALCULATE([Shipped Orders], {SECOND}, 'Order Lines'[Actual Days] > _d), _shipped) + 0
    )
VAR _now = MAXX(FILTER(_late, [Value] = _today), [@Late])
VAR _four = MAXX(FILTER(_late, [Value] = 4), [@Late])
VAR _title = "Promise four days and " & IF(ABS(DIVIDE(_four, _now) - 0.5) < 0.05, "the late rate halves", {share('_four')} & " arrive late")
VAR _rows =
    CONCATENATEX(
        _late,
        VAR _label = [Value] & " days" & IF([Value] = _today, ", today", "")
        VAR _cls = IF([Value] = _today, "now", "then")
        VAR _w = FORMAT(100 * [@Late], "0.0", "en-US")
        RETURN
            {dax('whatif_row', label='_label', cls='_cls', w='_w', late=share('[@Late]'))},
        "",
        [Value], ASC
    )
RETURN
    IF(_shipped > 0, {dax('whatif', title='_title', rows='_rows')}, {dax('empty')})""", None,
          "Page 07's what-if as HTML: the share of Second Class orders that would be late under each promise from "
          "today's up to six days, with the days they took left as they were."),

        M("Track Modes HTML", f"""
VAR _rows =
    CONCATENATEX(
        {MODES},
        VAR _name = 'Shipping Mode'[Shipping Mode]
        VAR _promise = 'Shipping Mode'[Promised Days]
        VAR _average = FORMAT([Average Actual Days], "0.0", "en-US")
        RETURN
            {dax('mode', name='_name', promise='_promise', average='_average', late=count('[Late Orders]'))},
        "",
        'Shipping Mode'[Promised Days], ASC
    )
RETURN
    {ready(dax('modes', rows='_rows'))}""", None,
          "Page 07's table as HTML: days promised, average days taken and late orders for each shipping mode."),

        M("Track Footnote",
          '[Report Period] & ": " & FORMAT([Shipped Orders] + 0, "#,0", "en-US") & " shipped orders. Cancelled orders and '
          'suspected fraud are left out. Source: DataCo, Mendeley Data, CC BY 4.0."', None,
          "The line at the foot of page 07: the period, the shipped orders in it and what is left out."),
    ]


def install_model(defn: Path, tag) -> None:
    write_lines(defn / "tables" / f"{ENTITY}.tmdl", measure_table_tmdl(
        ENTITY, measures(), tag, "Measures behind page 07, Delivery in Motion. Generated by etl/track_model.py - edit that, not this."))
    add_table_refs(defn / "model.tmdl", [ENTITY], after="ref table 'Calendar Metrics'")
