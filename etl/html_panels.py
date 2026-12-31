"""HTML panels on pages 01, Overview (the headline cards) and 04, Markets (which market sold when).
Templates, stylesheet and the measures that fill them. Installed by etl/build_model.py, placed by
etl/build_report.py, and worked out a second time in pandas by etl/html_panels_preview.py.
"""

from __future__ import annotations

from pathlib import Path

import milestone_kpi as kpi
from milestone_html import BASE_CSS, STILL, dax, fmt
from milestone_pbir import add_table_refs, measure as M, measure_table_tmdl, write_lines

ENTITY = "Panel Metrics"
CARDS_MEASURE, RELAY_MEASURE = "Overview Cards HTML", "Market Relay HTML"
HELP = {"vKpiOvr": "Headline cards against the year before", "vRelay": "Which market each month's sales went to"}

CARDS = [kpi.card("Net sales", "Net Sales", "money"), kpi.card("Orders", "Orders", "count"),
         kpi.card("Margin", "Margin %", "share"), kpi.card("Shipped late", "Late Rate %", "share", "down"),
         kpi.card("Cancelled", "Cancellation Rate %", "share", "down")]

# In the order they first sold, with the names spelled out.
MARKETS = [("LATAM", "Latin America"), ("Europe", "Europe"), ("Pacific Asia", "Pacific Asia"),
           ("USCA", "US and Canada"), ("Africa", "Africa")]
NAMES, ACROSS, WIDEST = 120, 740, 44   # px for the names, for all the months, and for one month at most
RELAY_CSS = BASE_CSS + """
.mk { display: flex; gap: 3px; height: 38px; align-items: center; } .mk p { width: 117px; font-size: 14px; color: #000000; }
.mk i { height: 30px; background: #F0F0F2; position: relative; }
.mk b { position: absolute; left: 0; top: 0; width: 100%; height: 100%; background: #FF6A00; opacity: var(--o); animation: on .3s calc(.2s + var(--i) * .07s) backwards; }
@keyframes on { from { opacity: 0; transform: scaleY(.2); } }
.yr { position: relative; height: 22px; font-size: 13px; color: #636366; } .yr span { position: absolute; top: 4px; }
""" + STILL

T = {
    "relay": "<div class='panel'><h2>{title}</h2><p class='note'>Share of net sales by month. The deeper the orange, "
             "the bigger the share.</p>{rows}<div class='yr'>{years}</div></div>",
    "row": "<div class='mk'><p>{name}</p>{cells}</div>",
    "cell": "<i style='width:{w}px' title='{name}, {month}: {share}% of sales'><b style='--i:{i};--o:{o}'></b></i>",
    "year": "<span style='left:{x}px'>{year}</span>",
}


def relay_dax() -> str:
    markets = ", ".join(f'{{{i}, "{m}", "{n}"}}' for i, (m, n) in enumerate(MARKETS)).replace("{", "(").replace("}", ")")
    return f"""
VAR _markets = {{{markets}}}
VAR _start = MIN('Date'[Month Start])
VAR _months =
    FILTER(
        ADDCOLUMNS(
            VALUES('Date'[Month Start]),
            "@All", CALCULATE([Net Sales], REMOVEFILTERS('Geography')),
            "@Sold", CALCULATE(COUNTROWS(FILTER(VALUES('Geography'[Market]), [Net Sales] > 0)), REMOVEFILTERS('Geography'))
        ),
        [@All] > 0
    )
VAR _n = COUNTROWS(_months)
VAR _one = COUNTROWS(FILTER(_months, [@Sold] = 1)) + 0
VAR _w = MIN({WIDEST}, INT({ACROSS} / _n) - 3)
VAR _placed = ADDCOLUMNS(_months, "@I", RANKX(_months, 'Date'[Month Start], , ASC) - 1)
VAR _title =
    SWITCH(
        TRUE(),
        _n = 1 && _one = 1, "Every sale this month went to a single market",
        _n = 1, "This month's sales were shared between markets",
        _one = _n, "One market at a time: all " & _n & " months sold to a single market",
        _one = 0, "None of these " & _n & " months sold to a single market",
        IF(2 * _one > _n, "One market at a time: ", "") & _one & " of " & _n & " months sold to a single market"
    )
VAR _rows =
    CONCATENATEX(
        _markets,
        VAR _market = [Value2]
        VAR _name = [Value3]
        VAR _cells =
            CONCATENATEX(
                _placed,
                VAR _share = ROUND(DIVIDE(CALCULATE([Net Sales], REMOVEFILTERS('Geography'), 'Geography'[Market] = _market), [@All]) + 0, 9)
                RETURN
                    {dax(T['cell'], w='_w', i='[@I]', o=fmt('_share', '0.00'), name='_name', month=fmt("'Date'[Month Start]", 'mmmm yyyy'), share=fmt('100 * _share'))},
                "",
                'Date'[Month Start], ASC
            )
        RETURN
            {dax(T['row'], name='_name', cells='_cells')},
        "",
        [Value1], ASC
    )
VAR _years =
    CONCATENATEX(
        FILTER(_placed, [@I] = 0 || MONTH('Date'[Month Start]) = 1),
        {dax(T['year'], x=f'{NAMES} + [@I] * (_w + 3)', year="YEAR('Date'[Month Start])")},
        "",
        'Date'[Month Start], ASC
    )
RETURN
    IF(_n > 0, {dax(T['relay'], title='_title', rows='_rows', years='_years')})"""


def measures() -> list[dict]:
    return [
        M(CARDS_MEASURE, kpi.cards_dax(CARDS, "MAX('Date'[Date])"), None,
          "Page 01's headline cards as HTML: net sales, orders, margin, late and cancelled, for the twelve months to the "
          "last month in view, with the change on the twelve months before."),
        M(RELAY_MEASURE, relay_dax(), None,
          "Page 04's moving chart as HTML: each market's share of net sales in every month in view. It always compares "
          "all five markets, so a click on a market or country does not change it."),
    ]


def install_model(defn: Path, tag) -> None:
    write_lines(defn / "tables" / f"{ENTITY}.tmdl", measure_table_tmdl(
        ENTITY, measures(), tag, "HTML panels on pages 01 and 04. Generated by etl/html_panels.py - edit that, not this."))
    add_table_refs(defn / "model.tmdl", [ENTITY], after="ref table 'Track Metrics'")
