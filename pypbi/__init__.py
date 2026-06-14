"""
PyPBI — Generate real Power BI files (.pbip + PBIR + TMDL) from Python.

Usage:
    from pypbi import Report, Page, SemanticModel, Table, Column, Measure
    from pypbi.report.visuals import BarChart, LineChart, Card, Table as TableVisual
    from pypbi.renderer import PBIPRenderer

    model = SemanticModel("Sales")
    sales_table = Table("Sales", source="sales.csv")
    sales_table.add_column(Column("region", data_type="string"))
    sales_table.add_column(Column("revenue", data_type="double"))
    sales_table.add_measure(Measure("Total Revenue", "SUM(Sales[revenue])"))
    model.add_table(sales_table)

    report = Report("Sales Dashboard", semantic_model=model)
    page = Page("Overview")
    page.add_visual(Card(x=0, y=0, width=240, height=120, measure="[Total Revenue]"))
    page.add_visual(BarChart(x=240, y=0, width=480, height=300,
                             category="Sales[region]", values="[Total Revenue]"))
    report.add_page(page)

    PBIPRenderer().render(report, output_dir="./MyReport")
    # Opens natively in Power BI Desktop
"""

from pypbi.core.report import Report
from pypbi.core.page import Page
from pypbi.core.semantic import SemanticModel, Table, Column, Measure, Relationship
from pypbi.report.visuals import (
    BarChart, LineChart, PieChart, AreaChart, ScatterChart,
    Card, TableVisual, MatrixVisual, SlicerVisual, GaugeVisual,
)
from pypbi.renderer.pbip import PBIPRenderer

__version__ = "0.1.0"

__all__ = [
    "Report", "Page",
    "SemanticModel", "Table", "Column", "Measure", "Relationship",
    "BarChart", "LineChart", "PieChart", "AreaChart", "ScatterChart",
    "Card", "TableVisual", "MatrixVisual", "SlicerVisual", "GaugeVisual",
    "PBIPRenderer",
]
