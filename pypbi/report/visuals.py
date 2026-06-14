"""
PBIR visual definitions — generate valid visual.json files for Power BI.

Coordinates use Power BI's canvas units (1 unit ≈ 1px on a 1280×720 canvas).
Each visual maps to a visual.json file in:
  <report>.Report/definition/pages/<page>/visuals/<id>/visual.json
"""

from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


def _new_id() -> str:
    return str(uuid.uuid4())


@dataclass
class Position:
    x: int
    y: int
    width: int
    height: int
    z: int = 0

    def to_dict(self) -> dict:
        return {"x": self.x, "y": self.y, "z": self.z,
                "width": self.width, "height": self.height}


class Visual:
    """Base class for all PBIR visuals."""

    visual_type: str = "visual"

    def __init__(
        self,
        x: int, y: int, width: int, height: int,
        title: Optional[str] = None,
        id: Optional[str] = None,
        z: int = 0,
    ) -> None:
        self.id = id or _new_id()
        self.position = Position(x, y, width, height, z)
        self.title = title
        self._filters: List[dict] = []

    def _base_config(self) -> dict:
        """Shared visual config properties."""
        config: dict = {}
        if self.title:
            config["title"] = {
                "show": True,
                "text": {"expr": {"Literal": {"Value": f"'{self.title}'"}}}
            }
        return config

    def to_visual_json(self) -> dict:
        """Generate the visual.json dict for this visual."""
        raise NotImplementedError

    def _wrap(self, visual_body: dict) -> dict:
        """Wrap a visual body in the PBIR visual.json envelope."""
        doc: dict = {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visual/1.0.0/schema.json",
            "name": self.id,
            "position": self.position.to_dict(),
            "visual": visual_body,
        }
        if self._filters:
            doc["filters"] = self._filters
        return doc

    def add_filter(self, filter_dict: dict) -> "Visual":
        self._filters.append(filter_dict)
        return self


# ---------------------------------------------------------------------------
# Card
# ---------------------------------------------------------------------------

class Card(Visual):
    """KPI card visual — displays a single measure value."""

    visual_type = "card"

    def __init__(self, measure: str, **kwargs):
        """
        `measure` is a DAX measure reference, e.g. "[Total Revenue]"
        or a full qualified ref "Sales[Total Revenue]".
        """
        super().__init__(**kwargs)
        self.measure = measure

    def to_visual_json(self) -> dict:
        body = {
            "visualType": "card",
            "query": {
                "queryState": {
                    "Values": {
                        "projections": [
                            {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": ""}},
                                                   "Property": self.measure.strip("[]'")}}}
                        ]
                    }
                }
            },
            "visualContainerObjects": self._base_config(),
        }
        return self._wrap(body)


# ---------------------------------------------------------------------------
# Bar Chart
# ---------------------------------------------------------------------------

class BarChart(Visual):
    """Clustered bar chart visual."""

    visual_type = "barChart"

    def __init__(
        self,
        category: str,        # e.g. "Sales[region]"
        values: str,          # e.g. "[Total Revenue]"
        legend: Optional[str] = None,
        orientation: str = "vertical",   # vertical | horizontal
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.category = category
        self.values = values
        self.legend = legend
        self.orientation = orientation

    def _field_ref(self, ref: str) -> dict:
        """Convert "Table[Column]" or "[Measure]" to a PBIR field reference."""
        if "[" in ref and not ref.startswith("["):
            table, col = ref.split("[", 1)
            col = col.rstrip("]")
            return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}}
        else:
            measure_name = ref.strip("[]'")
            return {"Measure": {"Expression": {"SourceRef": {"Entity": ""}}, "Property": measure_name}}

    def to_visual_json(self) -> dict:
        visual_type = "clusteredBarChart" if self.orientation == "horizontal" else "clusteredColumnChart"
        projections: Dict[str, list] = {
            "Category": [{"field": self._field_ref(self.category)}],
            "Y": [{"field": self._field_ref(self.values)}],
        }
        if self.legend:
            projections["Series"] = [{"field": self._field_ref(self.legend)}]

        body = {
            "visualType": visual_type,
            "query": {"queryState": projections},
            "visualContainerObjects": self._base_config(),
        }
        return self._wrap(body)


# ---------------------------------------------------------------------------
# Line Chart
# ---------------------------------------------------------------------------

class LineChart(Visual):
    """Line chart visual."""

    visual_type = "lineChart"

    def __init__(self, axis: str, values: str, legend: Optional[str] = None, **kwargs):
        super().__init__(**kwargs)
        self.axis = axis
        self.values = values
        self.legend = legend

    def _field_ref(self, ref: str) -> dict:
        if "[" in ref and not ref.startswith("["):
            table, col = ref.split("[", 1)
            return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col.rstrip("]")}}
        return {"Measure": {"Expression": {"SourceRef": {"Entity": ""}}, "Property": ref.strip("[]'")}}

    def to_visual_json(self) -> dict:
        projections: Dict[str, list] = {
            "Category": [{"field": self._field_ref(self.axis)}],
            "Y": [{"field": self._field_ref(self.values)}],
        }
        if self.legend:
            projections["Series"] = [{"field": self._field_ref(self.legend)}]

        body = {
            "visualType": "lineChart",
            "query": {"queryState": projections},
            "visualContainerObjects": self._base_config(),
        }
        return self._wrap(body)


# ---------------------------------------------------------------------------
# Area Chart
# ---------------------------------------------------------------------------

class AreaChart(Visual):
    """Area chart visual."""

    visual_type = "areaChart"

    def __init__(self, axis: str, values: str, **kwargs):
        super().__init__(**kwargs)
        self.axis = axis
        self.values = values

    def _field_ref(self, ref: str) -> dict:
        if "[" in ref and not ref.startswith("["):
            table, col = ref.split("[", 1)
            return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col.rstrip("]")}}
        return {"Measure": {"Expression": {"SourceRef": {"Entity": ""}}, "Property": ref.strip("[]'")}}

    def to_visual_json(self) -> dict:
        body = {
            "visualType": "areaChart",
            "query": {"queryState": {
                "Category": [{"field": self._field_ref(self.axis)}],
                "Y": [{"field": self._field_ref(self.values)}],
            }},
            "visualContainerObjects": self._base_config(),
        }
        return self._wrap(body)


# ---------------------------------------------------------------------------
# Pie Chart
# ---------------------------------------------------------------------------

class PieChart(Visual):
    """Pie / donut chart visual."""

    visual_type = "pieChart"

    def __init__(self, legend: str, values: str, donut: bool = False, **kwargs):
        super().__init__(**kwargs)
        self.legend = legend
        self.values = values
        self.donut = donut

    def _field_ref(self, ref: str) -> dict:
        if "[" in ref and not ref.startswith("["):
            table, col = ref.split("[", 1)
            return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col.rstrip("]")}}
        return {"Measure": {"Expression": {"SourceRef": {"Entity": ""}}, "Property": ref.strip("[]'")}}

    def to_visual_json(self) -> dict:
        visual_type = "donutChart" if self.donut else "pieChart"
        body = {
            "visualType": visual_type,
            "query": {"queryState": {
                "Category": [{"field": self._field_ref(self.legend)}],
                "Y": [{"field": self._field_ref(self.values)}],
            }},
            "visualContainerObjects": self._base_config(),
        }
        return self._wrap(body)


# ---------------------------------------------------------------------------
# Scatter Chart
# ---------------------------------------------------------------------------

class ScatterChart(Visual):
    """Scatter chart visual."""

    visual_type = "scatterChart"

    def __init__(self, x_axis: str, y_axis: str, details: Optional[str] = None, **kwargs):
        super().__init__(**kwargs)
        self.x_axis = x_axis
        self.y_axis = y_axis
        self.details = details

    def _field_ref(self, ref: str) -> dict:
        if "[" in ref and not ref.startswith("["):
            table, col = ref.split("[", 1)
            return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col.rstrip("]")}}
        return {"Measure": {"Expression": {"SourceRef": {"Entity": ""}}, "Property": ref.strip("[]'")}}

    def to_visual_json(self) -> dict:
        projections: Dict[str, list] = {
            "X": [{"field": self._field_ref(self.x_axis)}],
            "Y": [{"field": self._field_ref(self.y_axis)}],
        }
        if self.details:
            projections["Details"] = [{"field": self._field_ref(self.details)}]

        body = {
            "visualType": "scatterChart",
            "query": {"queryState": projections},
            "visualContainerObjects": self._base_config(),
        }
        return self._wrap(body)


# ---------------------------------------------------------------------------
# Table Visual
# ---------------------------------------------------------------------------

class TableVisual(Visual):
    """Table visual — shows raw/aggregated rows."""

    visual_type = "tableEx"

    def __init__(self, columns: List[str], **kwargs):
        """columns: list of "Table[Column]" or "[Measure]" refs."""
        super().__init__(**kwargs)
        self.columns = columns

    def _field_ref(self, ref: str) -> dict:
        if "[" in ref and not ref.startswith("["):
            table, col = ref.split("[", 1)
            return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col.rstrip("]")}}
        return {"Measure": {"Expression": {"SourceRef": {"Entity": ""}}, "Property": ref.strip("[]'")}}

    def to_visual_json(self) -> dict:
        body = {
            "visualType": "tableEx",
            "query": {"queryState": {
                "Values": [{"field": self._field_ref(c)} for c in self.columns]
            }},
            "visualContainerObjects": self._base_config(),
        }
        return self._wrap(body)


# ---------------------------------------------------------------------------
# Matrix Visual
# ---------------------------------------------------------------------------

class MatrixVisual(Visual):
    """Matrix visual (pivot table style)."""

    visual_type = "pivotTable"

    def __init__(self, rows: List[str], columns: List[str], values: List[str], **kwargs):
        super().__init__(**kwargs)
        self.rows = rows
        self.columns_fields = columns
        self.values = values

    def _field_ref(self, ref: str) -> dict:
        if "[" in ref and not ref.startswith("["):
            table, col = ref.split("[", 1)
            return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col.rstrip("]")}}
        return {"Measure": {"Expression": {"SourceRef": {"Entity": ""}}, "Property": ref.strip("[]'")}}

    def to_visual_json(self) -> dict:
        body = {
            "visualType": "pivotTable",
            "query": {"queryState": {
                "Rows": [{"field": self._field_ref(r)} for r in self.rows],
                "Columns": [{"field": self._field_ref(c)} for c in self.columns_fields],
                "Values": [{"field": self._field_ref(v)} for v in self.values],
            }},
            "visualContainerObjects": self._base_config(),
        }
        return self._wrap(body)


# ---------------------------------------------------------------------------
# Slicer
# ---------------------------------------------------------------------------

class SlicerVisual(Visual):
    """Slicer visual for filtering."""

    visual_type = "slicer"

    def __init__(self, field: str, style: str = "dropdown", **kwargs):
        """
        field: "Table[Column]" ref.
        style: dropdown | list | between | relative (date)
        """
        super().__init__(**kwargs)
        self.field = field
        self.style = style

    def _field_ref(self, ref: str) -> dict:
        if "[" in ref and not ref.startswith("["):
            table, col = ref.split("[", 1)
            return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col.rstrip("]")}}
        return {"Measure": {"Expression": {"SourceRef": {"Entity": ""}}, "Property": ref.strip("[]'")}}

    def to_visual_json(self) -> dict:
        body = {
            "visualType": "slicer",
            "query": {"queryState": {
                "Field": [{"field": self._field_ref(self.field)}]
            }},
            "singleVisualGroup": {"displayName": self.style},
            "visualContainerObjects": self._base_config(),
        }
        return self._wrap(body)


# ---------------------------------------------------------------------------
# Gauge
# ---------------------------------------------------------------------------

class GaugeVisual(Visual):
    """Gauge visual."""

    visual_type = "gauge"

    def __init__(self, value: str, target: Optional[str] = None,
                 min_value: Optional[str] = None, max_value: Optional[str] = None,
                 **kwargs):
        super().__init__(**kwargs)
        self.value = value
        self.target = target
        self.min_value = min_value
        self.max_value = max_value

    def _field_ref(self, ref: str) -> dict:
        if "[" in ref and not ref.startswith("["):
            table, col = ref.split("[", 1)
            return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col.rstrip("]")}}
        return {"Measure": {"Expression": {"SourceRef": {"Entity": ""}}, "Property": ref.strip("[]'")}}

    def to_visual_json(self) -> dict:
        state: Dict[str, list] = {
            "Y": [{"field": self._field_ref(self.value)}]
        }
        if self.target:
            state["TargetValue"] = [{"field": self._field_ref(self.target)}]
        if self.min_value:
            state["MinValue"] = [{"field": self._field_ref(self.min_value)}]
        if self.max_value:
            state["MaxValue"] = [{"field": self._field_ref(self.max_value)}]

        body = {
            "visualType": "gauge",
            "query": {"queryState": state},
            "visualContainerObjects": self._base_config(),
        }
        return self._wrap(body)
