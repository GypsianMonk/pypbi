"""Page — a single report page, maps to a PBIR pages/<name>/ folder."""

from __future__ import annotations
import uuid
from typing import List, Optional


class Page:
    """
    A report page.

    Generates:
      pages/<name>/page.json     — page metadata (size, display name, filters)
      pages/<name>/visuals/<id>/visual.json  — one file per visual
    """

    # Power BI default canvas size (points)
    DEFAULT_WIDTH = 1280
    DEFAULT_HEIGHT = 720

    def __init__(
        self,
        display_name: str,
        width: int = DEFAULT_WIDTH,
        height: int = DEFAULT_HEIGHT,
        id: Optional[str] = None,
        hidden: bool = False,
    ) -> None:
        self.display_name = display_name
        self.width = width
        self.height = height
        self.id = id or str(uuid.uuid4())[:8]
        self.hidden = hidden
        self.visuals: List["Visual"] = []  # noqa: F821
        self._order: int = 0

    def add_visual(self, visual: "Visual") -> "Page":  # noqa: F821
        self.visuals.append(visual)
        return self

    def page_json(self, ordinal: int = 0) -> dict:
        doc = {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.0.0/schema.json",
            "name": self.id,
            "displayName": self.display_name,
            "displayOption": 0,
            "width": self.width,
            "height": self.height,
            "ordinal": ordinal,
            "visualContainers": [],
        }
        if self.hidden:
            doc["visibility"] = 1   # 0=visible 1=hidden
        return doc

    def __repr__(self) -> str:
        return f"Page(name={self.display_name!r}, visuals={len(self.visuals)})"
