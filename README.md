# PyPBI

**Generate real Power BI files from Python.**

PyPBI writes a complete `.pbip` project folder — including PBIR report JSON, TMDL semantic model files, pages, visuals, measures, relationships, and M-query data sources — that opens natively in **Power BI Desktop**.

No GUI. No copy-paste. Pure Python.

```python
from pypbi import Report, Page, SemanticModel, Table, Column, Measure
from pypbi import BarChart, LineChart, Card
from pypbi import PBIPRenderer

# Define the data model
model = SemanticModel("Sales")
sales = Table("Sales", source="sales.csv")
sales.add_column(Column("region",  data_type="string"))
sales.add_column(Column("revenue", data_type="double", summarize_by="sum"))
sales.add_measure(Measure("Total Revenue", "SUM(Sales[revenue])", format_string='"$"#,0.00'))
model.add_table(sales)

# Build the report
report = Report("Sales Dashboard", semantic_model=model)
page = Page("Overview")
page.add_visual(Card(measure="[Total Revenue]", title="Total Revenue", x=20, y=20, width=360, height=120))
page.add_visual(BarChart(category="Sales[region]", values="[Total Revenue]", title="Revenue by Region",
                          x=20, y=160, width=800, height=340))
page.add_visual(LineChart(axis="Sales[month]", values="[Total Revenue]", title="Revenue over Time",
                           x=20, y=520, width=1220, height=180))
report.add_page(page)

# Generate the PBIP project
PBIPRenderer().render(report, output_dir="./output/Sales Dashboard")
# → Open  output/Sales Dashboard/Sales Dashboard.pbip  in Power BI Desktop
```

## How it works

Microsoft introduced the **PBIP** (Power BI Project) format — a folder of plain text files that Power BI Desktop reads natively:

```
Sales Dashboard/
├── Sales Dashboard.pbip              ← open this in Power BI Desktop
├── Sales Dashboard.Report/
│   └── definition/
│       ├── report.json               ← theme & dataset reference
│       └── pages/
│           └── Overview/
│               ├── page.json         ← page size & metadata
│               └── visuals/
│                   └── <id>/
│                       └── visual.json  ← one file per visual (PBIR format)
└── Sales Dashboard.SemanticModel/
    └── definition/
        ├── model.tmdl                ← model metadata
        ├── relationships.tmdl        ← table relationships
        └── tables/
            └── Sales.tmdl            ← columns, measures, M query (TMDL format)
```

PyPBI generates all of these files from Python objects. Power BI Desktop validates and renders them.

## Installation

```bash
pip install pypbi
```

Zero runtime dependencies — stdlib only.

## Visual types

| Class | Power BI Visual |
|---|---|
| `Card` | Card / KPI card |
| `BarChart` | Clustered column / bar chart |
| `LineChart` | Line chart |
| `AreaChart` | Area chart |
| `PieChart` | Pie chart (set `donut=True` for donut) |
| `ScatterChart` | Scatter chart |
| `TableVisual` | Table |
| `MatrixVisual` | Matrix (pivot table) |
| `SlicerVisual` | Slicer |
| `GaugeVisual` | Gauge |

## Data sources

```python
# CSV
Table("Sales", source="sales.csv")

# Excel
Table("Sales", source="sales.xlsx")

# Raw M expression (SQL, APIs, SharePoint, etc.)
Table("Sales", m_expression="""
let
    Source = Sql.Database("server", "database"),
    Sales = Source{[Schema="dbo",Item="Sales"]}[Data]
in
    Sales
""")
```

## DAX measures

```python
from pypbi import Measure

table.add_measure(Measure("Total Revenue", "SUM(Sales[revenue])", format_string='"$"#,0.00'))
table.add_measure(Measure("Profit Margin", "DIVIDE([Profit], [Total Revenue])", format_string="0.0%"))
table.add_measure(Measure("YOY Growth", """
VAR CurrentYear = CALCULATE([Total Revenue], YEAR(Sales[date]) = YEAR(TODAY()))
VAR PriorYear   = CALCULATE([Total Revenue], YEAR(Sales[date]) = YEAR(TODAY()) - 1)
RETURN DIVIDE(CurrentYear - PriorYear, PriorYear)
""", format_string="0.0%"))
```

## Relationships

```python
from pypbi import Relationship

model.add_relationship(Relationship(
    from_table="Orders", from_column="customer_id",
    to_table="Customers", to_column="customer_id",
    cardinality="manyToOne",
))
```

## CLI

```bash
pypbi create MySalesDashboard        # scaffold a new dashboard script
pypbi build MySalesDashboard.py      # generate the PBIP project
```

## Full example

See [`examples/sales_dashboard.py`](examples/sales_dashboard.py) for a complete 2-page report with 10 visuals, 5 DAX measures, and a CSV data source.

## Requirements

- Power BI Desktop (free) to open the generated `.pbip` files
- Python 3.10+
- No other dependencies

## Roadmap

- [ ] Conditional formatting
- [ ] Report-level and visual-level filters
- [ ] Bookmarks
- [ ] Custom themes (JSON theme files)
- [ ] `pypbi deploy` — publish to Power BI Service via REST API
- [ ] `pypbi from-pbix` — parse an existing `.pbix` and convert to Python code

## License

MIT
