"""
Sales Dashboard — a complete Power BI report generated from Python.

Run:
    python examples/sales_dashboard.py

Then open  output/Sales Dashboard.pbip  in Power BI Desktop.
"""

import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pypbi import (
    Report, Page, SemanticModel,
    Table, Column, Measure, Relationship,
    BarChart, LineChart, PieChart, Card,
    TableVisual, SlicerVisual, GaugeVisual,
    PBIPRenderer,
)

# ── 1. Semantic Model ──────────────────────────────────────────────────────────
model = SemanticModel("Sales", description="Regional sales performance model")

# Sales fact table
sales = Table("Sales", source="sales.csv")
sales.add_column(Column("month",   data_type="dateTime"))
sales.add_column(Column("region",  data_type="string"))
sales.add_column(Column("revenue", data_type="double",  summarize_by="sum"))
sales.add_column(Column("cost",    data_type="double",  summarize_by="sum"))
sales.add_column(Column("units",   data_type="int64",   summarize_by="sum"))

# DAX measures
sales.add_measure(Measure(
    "Total Revenue",
    "SUM(Sales[revenue])",
    format_string='"$"#,0.00',
))
sales.add_measure(Measure(
    "Total Cost",
    "SUM(Sales[cost])",
    format_string='"$"#,0.00',
))
sales.add_measure(Measure(
    "Profit",
    "SUM(Sales[revenue]) - SUM(Sales[cost])",
    format_string='"$"#,0.00',
))
sales.add_measure(Measure(
    "Profit Margin %",
    "DIVIDE(Sales[Profit], Sales[Total Revenue])",
    format_string="0.0%",
))
sales.add_measure(Measure(
    "Units Sold",
    "SUM(Sales[units])",
    format_string="#,0",
))

model.add_table(sales)

# ── 2. Report ──────────────────────────────────────────────────────────────────
report = Report("Sales Dashboard", semantic_model=model)

# ── Page 1: Overview ──────────────────────────────────────────────────────────
overview = Page("Overview")

# KPI row — 3 cards across the top
overview.add_visual(Card(
    measure="[Total Revenue]", title="Total Revenue",
    x=20, y=20, width=360, height=120,
))
overview.add_visual(Card(
    measure="[Profit]", title="Profit",
    x=400, y=20, width=360, height=120,
))
overview.add_visual(Card(
    measure="[Units Sold]", title="Units Sold",
    x=780, y=20, width=360, height=120,
))

# Region slicer on the left
overview.add_visual(SlicerVisual(
    field="Sales[region]", style="list", title="Region",
    x=20, y=160, width=180, height=340,
))

# Revenue by region bar chart
overview.add_visual(BarChart(
    category="Sales[region]", values="[Total Revenue]",
    title="Revenue by Region",
    x=220, y=160, width=500, height=340,
))

# Profit margin gauge
overview.add_visual(GaugeVisual(
    value="[Profit Margin %]", title="Profit Margin",
    x=740, y=160, width=400, height=340,
))

# Revenue trend line chart across the bottom
overview.add_visual(LineChart(
    axis="Sales[month]", values="[Total Revenue]",
    title="Revenue over Time",
    x=20, y=520, width=1220, height=180,
))

report.add_page(overview)

# ── Page 2: Breakdown ─────────────────────────────────────────────────────────
breakdown = Page("Breakdown")

# Pie chart by region
breakdown.add_visual(PieChart(
    legend="Sales[region]", values="[Total Revenue]",
    donut=True, title="Revenue Share by Region",
    x=20, y=20, width=520, height=380,
))

# Data table
breakdown.add_visual(TableVisual(
    columns=["Sales[month]", "Sales[region]", "[Total Revenue]", "[Profit]", "[Units Sold]"],
    title="Sales Detail",
    x=560, y=20, width=700, height=680,
))

# Cost vs Revenue bar (stacked)
breakdown.add_visual(BarChart(
    category="Sales[region]", values="[Total Cost]",
    title="Cost by Region",
    x=20, y=420, width=520, height=280,
))

report.add_page(breakdown)

# ── 3. Render ─────────────────────────────────────────────────────────────────
output_dir = os.path.join(os.path.dirname(__file__), "..", "output", "Sales Dashboard")
pbip_path = PBIPRenderer().render(report, output_dir=output_dir)

print(f"\nDone! Open this file in Power BI Desktop:")
print(f"  {pbip_path}")
