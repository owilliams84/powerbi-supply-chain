# Supply chain delivery - a Power BI model you can review

Three years of a sports and outdoor retailer's orders - 180,519 order lines on 65,752 orders,
January 2015 to January 2018, shipped to 164 countries - rebuilt as a Power BI star schema:
net sales and margin, cancellations, and delivery performance against the lead time each
shipping mode promises.

The whole project is text. The semantic model is TMDL, the report is PBIR, and both are generated
by the Python in `etl/`, so every measure, relationship and visual can be read and diffed in a
pull request.

![Delivery](screenshots/delivery.png)

## What it finds

- **First Class is late on every order.** It promises one day and takes two - all 9,602 shipped
  First Class orders. Across all modes, 57% of shipped orders arrive late.
- **Second Class and Standard Class deliver identically.** Both take 2 to 6 days in equal
  proportions. Second Class promises two days and is late 80% of the time; Standard promises four
  and is late 40%. The late rate is set by the promise, not the network.
- **The column called Sales is not revenue.** It is price x quantity before discount, on every
  order including the cancelled ones. Summed, it overstates net sales on shipped orders by 16%.

## What the source gets wrong, and what the model does about it

| Problem | Evidence | Decision |
|---|---|---|
| Revenue sits in a column not called Sales | `Sales` = price x quantity; `Order Item Total` = Sales less discount | Net Sales measure on `Order Item Total`, shipped orders only; the gross figure kept beside it |
| Misnamed columns | `Order Profit Per Order` is per line; `Benefit per order` and `Sales per customer` are exact copies of other columns | Duplicates dropped, names corrected in the model |
| The late flag is a status | `Late_delivery_risk` is 1 exactly when Delivery Status is "Late delivery"; 1,650 cancelled orders are late by their own dates but never flagged | Delivery measures use the status and exclude cancellations; the naive day-based rate is shown for comparison |
| The last four months are a different generator | From 3 October 2017: one line per order (was 1-5), 68-69 orders a day, 100 of 101 products replaced by 17 new ones | Flagged on the date table as a separate series; shown on its own page |
| Market is a calendar | In 26 of 37 months every order goes to a single market | Shown as a relay on page 04; no market comparison is built on it |
| Payment type decides order status | Cash is always Closed; every suspected fraud is a bank transfer | Recorded; no fraud pattern read into it |
| Countries in Spanish | "Estados Unidos", "Alemania", "Reino Unido" | Translated in `etl/country_names.py`; the build fails on an unknown name |
| Discount rate disagrees with discount amount | 10,029 lines differ by up to $10 | Measures use the amounts, which reconcile to the line total |
| Stray whitespace | "South of  USA ", "Health and Beauty " | Trimmed and collapsed |
| Placeholder customers | 65,150 lines are "Mary", 64,104 "Smith"; email and password masked | Names, addresses, zip codes and coordinates dropped; segment and store kept |

The profit column is flat - about 19% of lines lose money whatever the discount, department,
mode or market - so the report shows where profit is and does not claim to explain the losses.

## Model

| Table | Grain | Rows |
|---|---|---|
| `Order Lines` | order line, one partition per year | 180,519 |
| `Date` | day, marked date table, with the series flag | 1,127 |
| `Product` | product, with the catalogue it belongs to | 118 |
| `Customer` | customer: segment and store only | 20,652 |
| `Geography` | market, region, country (English) | 167 |
| `Shipping Mode` | mode and promised days | 4 |
| `Outcome` | payment type x order status x delivery status | 23 |

Order-level fields repeat on every line of an order; the ETL proves they never vary within one,
so order measures are distinct counts off the line fact and averages are taken per order, not
per line.

## The calendar page

Page 06 is late deliveries as a heat-mapped calendar: late orders by the day the order was
placed, with the orders shipped that day in the corner of each cell. Buttons zoom out from a
Monday-first month grid to the months of a year, the quarters of every year, and the years.

![The calendar page, day view](screenshots/calendar.png)

It is a native matrix, not a custom visual - nothing to install, and it behaves the same in the
Service. Each cell is an SVG measure, so it can carry a label, a value and a second figure; shade
is a rank among the cells on screen, in five bands, because on a linear scale one outlier day
turns the rest of the month the same pale blue. The four views are four matrices swapped by
bookmarks, and the Month and Year dropdowns are cut off (`visualInteractions`) from the views
where they mean nothing. A part year is never the subject of a year-on-year claim, and a
year-earlier figure stops at the same day of the year.

The page is generated by `etl/milestone_calendar.py` from `etl/calendar_config.py`; the same
module drives the calendar in three other reports.

Every cell of all four views - 1,181 of them, value and shade band - is read out of the live
model and diffed against pandas with no DAX involved: 2,362 checks, no mismatches. The first
run had one: a year with a single month of data shaded as the lowest band, because
`DIVIDE(BLANK, 0, alt)` returns blank, not `alt`.

```
python etl/calendar_check.py --queries calendar_queries.json
powershell -File etl/calendar_verify.ps1 -QueriesFile calendar_queries.json > calendar_dump.txt
python etl/calendar_check.py --compare calendar_dump.txt
```

### Page 07: delivery in motion

Page 02's finding, shown as movement. Each shipping mode is a lane along a line of days, and 25
dots stand for its orders. They all travel at the same speed, so the time a dot takes is the days
its order took, and it turns red as it crosses the promise. Second Class and Standard Class cover
exactly the same days; only the line moves.

- **Drawn by [HTML Content Secure](https://html-content.com/)**, a free AppSource visual certified
  by Microsoft. It runs no scripts and loads nothing from outside. The movement is CSS. Desktop
  downloads the visual when the report opens, so the first open needs an internet connection.
- **The measures only count.** They write how many dots finish on each day; the geometry and the
  movement are in the visual's Stylesheet setting (`etl/track_templates.py`).
- **The finished chart is the default.** The animation only says where a dot starts, so a computer
  set to reduce motion shows the end state straight away.
- **The dots are quantiles**, rounded so each lane always has 25. The rates beside them are exact.
- **What it gives up.** Its table does not sort or export, and an exported page may catch the dots
  before they arrive. Page 02 has the same figures in native visuals.

`etl/track_preview.py` counts every figure in pandas, draws the page without Power BI and writes
`etl/checks/verify_track.dax`: 25 checks that the model returns exactly that HTML, for all years
and for each one.

## Headline cards and the market relay

Page 01 opens with five cards, and page 04 has a row for each market and a square for each month,
deeper orange for a bigger share of the month's net sales. Both are DAX measures that return HTML, like page 07.

- **Each card is the latest twelve months in view against the twelve before**, so a slicer never leaves
  a part-year compared with a full one. Where there is no earlier year the card says so.
- **What they give up.** They do not sort, export or cross-filter. The tables and slicers are native.

`etl/html_panels.py` holds the templates and the stylesheet. `etl/html_panels_preview.py` works every
figure out again in pandas, draws the panels without Power BI and writes
`etl/checks/verify_html_panels.dax`: 25 checks that the model returns exactly that HTML, for the slicer choices listed in the file.

## Build

```
python etl/build_star_schema.py --source <folder holding DataCoSupplyChainDataset.csv>
python etl/build_model.py            # TMDL - partitions read data/ from this repo on GitHub
python etl/build_report.py           # PBIR
python etl/track_preview.py          # page 07: check its HTML, write its DAX checks
python etl/html_panels_preview.py    # pages 01 and 04: the same
powershell -File etl/check_tmdl.ps1  # parse the TMDL with Desktop's own serializer
```

The 96 MB source is not committed. Download `DataCoSupplyChainDataset.csv` from the Mendeley
Data page below; the build checks its SHA-256 against the published file before reading it.
`etl/verify_measures.py` recomputes ten measures in pandas by year, shipping mode, market and
department and diffs them against the live model.

## Source and licence

Constante, Fabian; Silva, Fernando; Pereira, António (2019), "DataCo SMART SUPPLY CHAIN FOR BIG
DATA ANALYSIS", Mendeley Data, V5, [doi:10.17632/8gx2fvg2k6.5](https://doi.org/10.17632/8gx2fvg2k6.5),
licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The CSVs in `data/` are
derived from it: columns dropped, whitespace trimmed, countries translated and the table split
into a star schema. Code: see `LICENSE`.

Built by [Milestone BI](https://milestonebi.com/supply-chain/).

### Metric definitions: the model documents itself

![Metric definitions page](screenshots/definitions.png)

The last page is a data dictionary nobody maintains. Three calculated tables read the model's own
metadata with `INFO.VIEW.MEASURES()` at refresh, so the page lists every measure with the
description stored on it, its formula line by line, the measures it is built from and everything
that calls it. Pick a measure and it says what else moves if that measure changes.

- 90 measures, all with a written description (37 had none before this page). The
  build fails on a measure without one.
- 123 calls from one measure to another, found in DAX by searching each formula for the other
  names. The same parse written independently in Python finds the same 123.
- The formula is split into one row per line (`PATHITEM` over the line breaks) because a formula
  in a single cell cannot scroll.

The page is a kit, `etl/milestone_dictionary.py`; the per-report part is `etl/definitions_config.py`.


### About and How to use

The report opens on two pages in front of page 01. About says what each page answers, what the
data is and where it stops, with a coverage line read from the model by a hidden measure,
`About Data Coverage`. How to use covers getting around, filtering, each page's buttons and
slicers, and what the colours mean. Both are generated by `etl/report_help.py`; their text sits
in `etl/build_report.py` beside the pages it describes. The Definitions page lists it too,
under Report visuals, as it lists every measure in the model.
