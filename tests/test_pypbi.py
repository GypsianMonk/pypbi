"""Tests for PyPBI — verifying PBIP/PBIR/TMDL output correctness."""

import json
import os
import tempfile
import pytest

from pypbi import (
    Report, Page, SemanticModel,
    Table, Column, Measure, Relationship,
    BarChart, LineChart, PieChart, AreaChart, ScatterChart,
    Card, TableVisual, MatrixVisual, SlicerVisual, GaugeVisual,
    PBIPRenderer,
)


@pytest.fixture
def simple_report(tmp_path):
    model = SemanticModel("Sales")
    t = Table("Sales", source="sales.csv")
    t.add_column(Column("region", data_type="string"))
    t.add_column(Column("revenue", data_type="double", summarize_by="sum"))
    t.add_measure(Measure("Total Revenue", "SUM(Sales[revenue])", format_string='"$"#,0.00'))
    model.add_table(t)

    report = Report("TestReport", semantic_model=model)
    page = Page("Overview")
    page.add_visual(Card(measure="[Total Revenue]", title="Revenue", x=0, y=0, width=300, height=120))
    page.add_visual(BarChart(category="Sales[region]", values="[Total Revenue]", title="By Region",
                             x=0, y=140, width=600, height=300))
    report.add_page(page)
    return report, tmp_path


def test_pbip_file_generated(simple_report):
    report, tmp_path = simple_report
    out = str(tmp_path / "out")
    pbip_path = PBIPRenderer().render(report, output_dir=out)
    assert os.path.exists(pbip_path)
    with open(pbip_path) as f:
        data = json.load(f)
    assert data["version"] == "1.0"
    assert any("report" in a for a in data["artifacts"])


def test_report_json_generated(simple_report):
    report, tmp_path = simple_report
    out = str(tmp_path / "out")
    PBIPRenderer().render(report, output_dir=out)
    rj = os.path.join(out, "TestReport.Report", "definition", "report.json")
    assert os.path.exists(rj)
    with open(rj) as f:
        data = json.load(f)
    assert "$schema" in data
    assert "datasetReference" in data
    assert "SemanticModel" in data["datasetReference"]["byPath"]["path"]


def test_page_json_generated(simple_report):
    report, tmp_path = simple_report
    out = str(tmp_path / "out")
    PBIPRenderer().render(report, output_dir=out)
    pages_dir = os.path.join(out, "TestReport.Report", "definition", "pages")
    page_dirs = os.listdir(pages_dir)
    assert len(page_dirs) == 1
    page_json = os.path.join(pages_dir, page_dirs[0], "page.json")
    with open(page_json) as f:
        data = json.load(f)
    assert data["displayName"] == "Overview"
    assert data["width"] == 1280
    assert data["height"] == 720


def test_visual_json_count(simple_report):
    report, tmp_path = simple_report
    out = str(tmp_path / "out")
    PBIPRenderer().render(report, output_dir=out)
    pages_dir = os.path.join(out, "TestReport.Report", "definition", "pages")
    page_dir = os.path.join(pages_dir, os.listdir(pages_dir)[0])
    visuals_dir = os.path.join(page_dir, "visuals")
    visual_ids = os.listdir(visuals_dir)
    assert len(visual_ids) == 2  # card + bar chart


def test_card_visual_json(simple_report):
    report, tmp_path = simple_report
    out = str(tmp_path / "out")
    PBIPRenderer().render(report, output_dir=out)
    pages_dir = os.path.join(out, "TestReport.Report", "definition", "pages")
    page_dir = os.path.join(pages_dir, os.listdir(pages_dir)[0])
    visuals_dir = os.path.join(page_dir, "visuals")
    for vid in os.listdir(visuals_dir):
        vj = os.path.join(visuals_dir, vid, "visual.json")
        with open(vj) as f:
            data = json.load(f)
        if data["visual"]["visualType"] == "card":
            assert "position" in data
            assert data["position"]["width"] == 300
            assert "title" in data["visual"]["visualContainerObjects"]
            return
    pytest.fail("Card visual not found")


def test_bar_chart_field_refs(simple_report):
    report, tmp_path = simple_report
    out = str(tmp_path / "out")
    PBIPRenderer().render(report, output_dir=out)
    pages_dir = os.path.join(out, "TestReport.Report", "definition", "pages")
    page_dir = os.path.join(pages_dir, os.listdir(pages_dir)[0])
    visuals_dir = os.path.join(page_dir, "visuals")
    for vid in os.listdir(visuals_dir):
        vj = os.path.join(visuals_dir, vid, "visual.json")
        with open(vj) as f:
            data = json.load(f)
        if "Column" in data["visual"]["visualType"].lower() or "Bar" in data["visual"]["visualType"]:
            qs = data["visual"]["query"]["queryState"]
            assert "Category" in qs
            assert "Y" in qs
            # Category field should reference 'region' column on 'Sales' entity
            cat_field = qs["Category"][0]["field"]
            assert "Column" in cat_field
            assert cat_field["Column"]["Property"] == "region"
            assert cat_field["Column"]["Expression"]["SourceRef"]["Entity"] == "Sales"
            # Y field should reference the measure
            y_field = qs["Y"][0]["field"]
            assert "Measure" in y_field
            assert y_field["Measure"]["Property"] == "Total Revenue"
            return


def test_tmdl_table_file(simple_report):
    report, tmp_path = simple_report
    out = str(tmp_path / "out")
    PBIPRenderer().render(report, output_dir=out)
    tmdl = os.path.join(out, "TestReport.SemanticModel", "definition", "tables", "Sales.tmdl")
    assert os.path.exists(tmdl)
    content = open(tmdl).read()
    assert content.startswith("table Sales")
    assert "column region" in content
    assert "column revenue" in content
    assert "measure 'Total Revenue'" in content
    assert "SUM(Sales[revenue])" in content
    assert "formatString" in content


def test_tmdl_model_file(simple_report):
    report, tmp_path = simple_report
    out = str(tmp_path / "out")
    PBIPRenderer().render(report, output_dir=out)
    model_tmdl = os.path.join(out, "TestReport.SemanticModel", "definition", "model.tmdl")
    content = open(model_tmdl).read()
    assert "model Model" in content
    assert "ref table Sales" in content


def test_relationships_tmdl(tmp_path):
    model = SemanticModel("Sales")
    customers = Table("Customers", source="customers.csv")
    customers.add_column(Column("customer_id", data_type="int64"))
    orders = Table("Orders", source="orders.csv")
    orders.add_column(Column("customer_id", data_type="int64"))
    orders.add_column(Column("amount", data_type="double", summarize_by="sum"))
    model.add_table(customers)
    model.add_table(orders)
    model.add_relationship(Relationship(
        from_table="Orders", from_column="customer_id",
        to_table="Customers", to_column="customer_id",
        cardinality="manyToOne",
    ))

    report = Report("RelTest", semantic_model=model)
    report.add_page(Page("Page1"))
    out = str(tmp_path / "out")
    PBIPRenderer().render(report, output_dir=out)
    rel_tmdl = os.path.join(out, "RelTest.SemanticModel", "definition", "relationships.tmdl")
    assert os.path.exists(rel_tmdl)
    content = open(rel_tmdl).read()
    assert "relationships" in content
    assert "Orders.customer_id" in content
    assert "Customers.customer_id" in content
    assert "manyToOne" in content


def test_all_visual_types_generate(tmp_path):
    report = Report("AllVisuals")
    page = Page("Page1")
    visuals = [
        Card(measure="[Val]", x=0, y=0, width=200, height=100),
        BarChart(category="T[cat]", values="[Val]", x=0, y=110, width=400, height=200),
        LineChart(axis="T[date]", values="[Val]", x=0, y=320, width=400, height=200),
        PieChart(legend="T[cat]", values="[Val]", x=410, y=0, width=300, height=200),
        AreaChart(axis="T[date]", values="[Val]", x=410, y=210, width=300, height=200),
        ScatterChart(x_axis="[Val]", y_axis="[Val2]", x=0, y=530, width=300, height=200),
        TableVisual(columns=["T[cat]", "[Val]"], x=310, y=530, width=400, height=200),
        MatrixVisual(rows=["T[cat]"], columns=["T[date]"], values=["[Val]"],
                     x=720, y=0, width=400, height=200),
        SlicerVisual(field="T[cat]", x=720, y=210, width=200, height=200),
        GaugeVisual(value="[Val]", x=720, y=420, width=200, height=200),
    ]
    for v in visuals:
        page.add_visual(v)
    report.add_page(page)

    out = str(tmp_path / "out")
    PBIPRenderer().render(report, output_dir=out)

    pages_dir = os.path.join(out, "AllVisuals.Report", "definition", "pages")
    page_dir = os.path.join(pages_dir, os.listdir(pages_dir)[0])
    visuals_dir = os.path.join(page_dir, "visuals")

    # All 10 visuals should have been written
    written = os.listdir(visuals_dir)
    assert len(written) == 10

    # Each visual.json must be valid JSON with required keys
    for vid in written:
        vj = os.path.join(visuals_dir, vid, "visual.json")
        with open(vj) as f:
            data = json.load(f)
        assert "$schema" in data
        assert "position" in data
        assert "visual" in data
        assert "visualType" in data["visual"]


def test_multi_page_report(tmp_path):
    report = Report("Multi")
    report.add_page(Page("Page 1"))
    report.add_page(Page("Page 2"))
    report.add_page(Page("Page 3"))

    out = str(tmp_path / "out")
    PBIPRenderer().render(report, output_dir=out)

    pages_dir = os.path.join(out, "Multi.Report", "definition", "pages")
    assert len(os.listdir(pages_dir)) == 3


def test_no_semantic_model(tmp_path):
    """Report without a semantic model should still generate a valid stub."""
    report = Report("Stub")
    report.add_page(Page("P1"))
    out = str(tmp_path / "out")
    PBIPRenderer().render(report, output_dir=out)
    assert os.path.exists(os.path.join(out, "Stub.SemanticModel", "definition", "model.tmdl"))


def test_hidden_page(tmp_path):
    report = Report("Hidden")
    report.add_page(Page("Visible"))
    report.add_page(Page("Hidden", hidden=True))
    out = str(tmp_path / "out")
    PBIPRenderer().render(report, output_dir=out)
    pages_dir = os.path.join(out, "Hidden.Report", "definition", "pages")
    for pd in os.listdir(pages_dir):
        pj_path = os.path.join(pages_dir, pd, "page.json")
        with open(pj_path) as f:
            data = json.load(f)
        if data["displayName"] == "Hidden":
            assert data.get("visibility") == 1
