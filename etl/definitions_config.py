"""Descriptions for the measures that had none in the model.
Read by the Metric definitions page.
"""

DESCRIPTIONS = {
    # Calendar Metrics
    "Cal Month Label": "Month and year selected on the Calendar page, as text such as 'September 2017'. Reads 'All months' or 'all years' where more than one is in view.",
    "Card Cal Total Day": "SVG card on the Calendar page's Day view: late orders in the selected month, the change on the same month a year earlier (a rise in red), shipped orders and the average per active day.",
    "Card Cal Total Month": "SVG card on the Calendar page's Month view: late orders in the selected year, ignoring the month, with the change on the year before (same period if a part year), shipped orders and the average per active day.",
    "Card Cal Total All": "SVG card on the Calendar page's Quarter and Year views: late orders across all years, ignoring the month and year selection, with shipped orders and the average per active day. No comparison is shown.",
    "Card Cal Peak Day": "SVG card on the Calendar page's Day view: the day with the most late orders and its date, with the average per active day, the days with no late orders and that day's share of the month.",
    "Card Cal Peak Month": "SVG card on the Calendar page's Month view: the month of the selected year with the most late orders, with the average per month, the smallest month and the worst month's share of the year.",
    "Card Cal Peak Quarter": "SVG card on the Calendar page's Quarter view: the single quarter with the most late orders across all years, with the average per quarter and the Q4 and Q1 shares of late orders, counted over whole years only.",
    "Card Cal Peak Year": "SVG card on the Calendar page's Year view: the whole year with the most late orders, with the average per year and the change in the latest and the second whole year on the year before each. Part years are left out.",
    "Title Cal Day": "Title of the calendar on the Day view: the selected month and year, its late orders and the number of active days. Follows the month and year selection.",
    "Title Cal Month": "Title of the calendar on the Month view: the selected year, its late orders and the month with the most. Ignores the month selection.",
    "Title Cal Quarter": "Title of the calendar on the Quarter view: the quarter of the year (Q1 to Q4) with the largest share of all late orders, counted over whole years only. Ignores the month and year selection.",
    "Title Cal Year": "Title of the calendar on the Year view: late orders in the latest whole year and the change on the first whole year. Part years are left out. Ignores the month and year selection.",
    "Title Cal Weekday": "Title of the weekday bars on the Calendar page: the weekday with the highest late orders per active day in the period on screen, or 'Nothing in this period' where there are none.",
    "Standfirst Cal Day": "Sentence under the Calendar page heading on the Day view: late orders and shipped orders for the selected month, the change on the same month a year earlier, the worst day and the days with no late orders.",
    "Standfirst Cal Month": "Sentence under the Calendar page heading on the Month view: late and shipped orders for the selected year, the change on the year before and the worst month's share of the year. Ignores the month selection.",
    "Standfirst Cal Quarter": "Sentence under the Calendar page heading on the Quarter view: the span of years with late orders, their late and shipped orders, and how to read the grid. Ignores the month and year selection.",
    "Standfirst Cal Year": "Sentence under the Calendar page heading on the Year view: the number of years with late orders and their late and shipped orders. Ignores the month and year selection.",

    # Metrics
    "Order Lines": "Count of order lines, on every order including cancelled ones.",
    "Units": "Sum of quantity across order lines, on every order including cancelled ones.",
    "Products Sold": "Distinct products appearing on order lines, cancelled orders included.",
    "Customers": "Distinct customers appearing on order lines, cancelled orders included.",
    "Overstatement": "Gross Sales (source column) less Net Sales: how much summing the source's 'Sales' column exceeds revenue, through discounts and cancelled orders.",
    "Overstatement %": "Overstatement divided by Net Sales.",
    "Discount": "Sum of the discount amount on order lines, shipped orders only (cancelled and suspected-fraud orders left out).",
    "Profit": "Sum of the source's profit column on order lines, shipped orders only (cancelled and suspected-fraud orders left out).",
    "Margin %": "Profit divided by Net Sales, shipped orders only.",
    "Average Order Value": "Net Sales divided by the number of shipped orders.",
    "Loss-Making Lines": "Count of order lines with profit below zero, on shipped orders only.",
    "Cancelled Value": "Sum of the net sales amount on orders that did not ship (cancelled and suspected fraud). None of it is counted in Net Sales.",
    "Cancellation Rate %": "Cancelled Orders divided by all orders. Suspected-fraud orders count as cancelled.",
    "Suspected Fraud Orders": "Distinct orders whose order status is suspected fraud.",
    "Shipped Orders": "Distinct orders that were not cancelled or flagged as suspected fraud.",
    "Late Orders": "Distinct shipped orders whose delivery status in the source says late. Cancelled orders are never counted.",
    "Early Orders": "Distinct shipped orders that took fewer days than promised (days late below zero).",
    "Cancelled but Late by Their Dates": "Distinct cancelled or suspected-fraud orders whose own day columns show more actual days than promised. They never shipped, so no late measure counts them.",
    "Average Promised Days": "Mean days promised per order, shipped orders only. Each order counts once, however many lines it has.",
    "Net Sales Jan-Sep PY": "Net Sales for January to September in the same period a year earlier. Blank in the first year.",
}
