"""Report — top-level container for pages and an optional semantic model."""

from __future__ import annotations
from typing import List, Optional


class Report:
    """
    A Power BI report.

    Contains pages and a reference to a SemanticModel. The renderer uses
    this to generate the complete PBIP project folder.
    """

    def __init__(
        self,
        name: str,
        semantic_model: Optional["SemanticModel"] = None,  # noqa: F821
        theme: str = "CY24SU08",
        description: Optional[str] = None,
    ) -> None:
        self.name = name
        self.semantic_model = semantic_model
        self.theme = theme
        self.description = description
        self.pages: List["Page"] = []  # noqa: F821

    def add_page(self, page: "Page") -> "Report":  # noqa: F821
        self.pages.append(page)
        return self

    def report_json(self) -> dict:
        """Top-level report.json (PBIR-Legacy compat layer / report metadata)."""
        return {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/1.0.0/schema.json",
            "themeCollection": {"baseTheme": {"name": self.theme}},
            "datasetReference": {
                "byPath": {"path": f"../{self.name}.SemanticModel"}
            },
        }

    def __repr__(self) -> str:
        return f"Report(name={self.name!r}, pages={len(self.pages)})"
