"""Draw the HTML panels on pages 01 and 04 without Power BI, check them against HTML Content
Secure's published rules, and write the DAX that checks the live model.

    python etl/html_panels_preview.py [overview.html markets.html] [state, such as "2016"]

The figures are worked out in pandas from data/, for every year choice and some cross-filters, then
put through the templates the measures use. etl/checks/verify_html_panels.dax asks the model whether
its measures return exactly that text, so nothing in the check comes from DAX.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

import milestone_html as mh
import milestone_kpi as kpi
from html_panels import ACROSS, CARDS, CARDS_MEASURE, MARKETS, NAMES, RELAY_CSS, RELAY_MEASURE, T, WIDEST
from milestone_html import fill
from milestone_kpi import rounded

ROOT = Path(__file__).resolve().parents[1]


def load() -> pd.DataFrame:
    f = pd.concat(pd.read_csv(p, parse_dates=["Date"]) for p in sorted((ROOT / "data").glob("fact_order_line_*.csv")))
    for dim, key, columns in (("geography", "GeoKey", ["Market"]), ("outcome", "OutcomeKey", ["IsCancelled"]),
                              ("product", "ProductKey", ["Department"]), ("shipping_mode", "ModeKey", ["ShippingMode"])):
        f = f.merge(pd.read_csv(ROOT / "data" / f"dim_{dim}.csv")[[key] + columns], validate="m:1")
    f["Month"] = f.Date.dt.to_period("M").dt.to_timestamp()
    return f


def cards(f: pd.DataFrame, as_at: pd.Timestamp) -> str:
    def value(measure, a, b):
        d = f[(f.Date >= a) & (f.Date < b)]
        kept, orders = d[d.IsCancelled == "No"], d.OrderID.nunique()
        sales, shipped = kept.NetSales.sum(), kept.OrderID.nunique()
        late, dropped = kept[kept.IsLate == "Yes"].OrderID.nunique(), d[d.IsCancelled == "Yes"].OrderID.nunique()
        return {"Net Sales": sales, "Orders": orders, "Margin %": kept.Profit.sum() / sales if sales else None,
                "Late Rate %": late / shipped if late else None, "Cancellation Rate %": dropped / orders if dropped else None}[measure]
    return kpi.cards_html(CARDS, as_at, pd.Timestamp(2015, 1, 1), value)


def relay(f: pd.DataFrame) -> str:
    s = f[f.IsCancelled == "No"].pivot_table(index="Month", columns="Market", values="NetSales", aggfunc="sum").fillna(0)
    n, one = len(s), int(((s > 0).sum(axis=1) == 1).sum())
    w = min(WIDEST, ACROSS // n - 3)
    title = ("Every sale this month went to a single market" if n == one == 1 else "This month's sales were shared between markets" if n == 1
             else f"One market at a time: all {n} months sold to a single market" if one == n
             else f"None of these {n} months sold to a single market" if not one
             else f"{'One market at a time: ' if 2 * one > n else ''}{one} of {n} months sold to a single market")
    share = s.div(s.sum(axis=1), axis=0)
    return fill(T["relay"], title=title, rows="".join(
        fill(T["row"], name=name, cells="".join(
            fill(T["cell"], w=w, i=i, o=rounded(v, 2), name=name, month=f"{m:%B %Y}", share=rounded(100 * v))
            for i, (m, v) in enumerate((share[market] if market in share else share.iloc[:, 0] * 0).items())))
        for market, name in MARKETS),
        years="".join(fill(T["year"], x=NAMES + i * (w + 3), year=m.year) for i, m in enumerate(s.index) if i == 0 or m.month == 1))


def main() -> None:
    f = load()
    mh.check_css(kpi.CSS), mh.check_css(RELAY_CSS)
    states = [("No year picked", f, f, pd.Timestamp(2018, 1, 31), "")]
    for y in range(2015, 2019):
        as_at = pd.Timestamp(y, 12, 31) if y < 2018 else pd.Timestamp(2018, 1, 31)
        states.append((str(y), f, f[f.Date.dt.year == y], as_at, f"'Date'[Year] = {y}"))
    for d in ("Golf", "Fan Shop"):
        x = f[f.Department == d]
        states.append((f"2016, {d}", x, x[x.Date.dt.year == 2016], pd.Timestamp(2016, 12, 31), f"'Date'[Year] = 2016, 'Product'[Department] = \"{d}\""))
        states.append((d, x, x, pd.Timestamp(2018, 1, 31), f"'Product'[Department] = \"{d}\""))
    x = f[f.ShippingMode == "First Class"]
    states.append(("First Class", x, x, pd.Timestamp(2018, 1, 31), "'Shipping Mode'[Shipping Mode] = \"First Class\""))
    for y, m in ((2015, 3), (2016, 10)):
        states.append((f"Month {m} of {y}", f, f[f.Month == pd.Timestamp(y, m, 1)], pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(),
                       f"'Date'[Month Start] = DATE({y}, {m}, 1)"))
    rows, shown = [], {}
    for label, whole, seen, as_at, where in states:
        for name, text in ((CARDS_MEASURE, cards(whole, as_at)), (RELAY_MEASURE, relay(seen))):
            mh.check(text)
            shown[label, name] = text
            rows.append((f"{label}: {name}", f"CALCULATE([{name}]{', ' + where if where else ''})", text))
    rows.append((f"Africa clicked: {RELAY_MEASURE}", f"CALCULATE([{RELAY_MEASURE}], 'Geography'[Market] = \"Africa\")",
                 shown["No year picked", RELAY_MEASURE]))
    (ROOT / "etl" / "checks" / "verify_html_panels.dax").write_text(mh.checks_query(
        "// Pages 01 and 04, the HTML panels: run in Power BI Desktop's DAX query view, after a refresh.\n"
        f"// {len(rows)} checks. Each compares a measure with the text worked out in pandas by etl/html_panels_preview.py,\n"
        "// which wrote this file. Every row should say True.\n", rows), encoding="utf-8", newline="\n")
    print(f"HTML and stylesheets pass the visual's published rules; {len(rows)} checks written")
    if len(sys.argv) > 2:
        import build_report
        text = {n: t for (s, n), t in shown.items() if s == (sys.argv[3] if len(sys.argv) > 3 else "No year picked")}
        for path, page in zip(sys.argv[1:3], (build_report.page_overview, build_report.page_markets)):
            Path(path).write_text(mh.preview(page()[1], text), encoding="utf-8")


if __name__ == "__main__":
    main()
