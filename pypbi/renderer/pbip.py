"""
PBIP Renderer — writes a complete Power BI Project folder that opens
natively in Power BI Desktop.

Output structure:
  <output_dir>/
  ├── <name>.pbip                          ← project entry point
  ├── <name>.Report/
  │   ├── .platform
  │   └── definition/
  │       ├── report.json                  ← report metadata (theme, dataset ref)
  │       └── pages/
  │           └── <page_id>/
  │               ├── page.json            ← page metadata
  │               └── visuals/
  │                   └── <visual_id>/
  │                       └── visual.json  ← one file per visual
  └── <name>.SemanticModel/
      ├── .platform
      └── definition/
          ├── database.tmdl
          ├── model.tmdl
          ├── relationships.tmdl           ← (if relationships exist)
          └── tables/
              └── <TableName>.tmdl        ← one file per table
"""

from __future__ import annotations
import json
import os
from typing import Optional

from pypbi.core.report import Report
from pypbi.core.semantic import SemanticModel


class PBIPRenderer:
    """
    Generates a fully valid Power BI Project (.pbip) folder structure
    from a Report (and its linked SemanticModel).

    Usage:
        renderer = PBIPRenderer()
        renderer.render(report, output_dir="./MySalesReport")
        # Then open MySalesReport/<name>.pbip in Power BI Desktop
    """

    def render(self, report: Report, output_dir: str = ".") -> str:
        """
        Render the report to a PBIP project folder.

        Returns the path to the generated .pbip file.
        """
        name = report.name
        base = os.path.abspath(output_dir)
        os.makedirs(base, exist_ok=True)

        report_folder = os.path.join(base, f"{name}.Report")
        model_folder = os.path.join(base, f"{name}.SemanticModel")

        self._write_pbip_file(base, name)
        self._write_report(report, report_folder, name)

        if report.semantic_model is not None:
            self._write_semantic_model(report.semantic_model, model_folder, name)
        else:
            # Write an empty semantic model stub so Desktop doesn't error.
            self._write_empty_semantic_model(model_folder, name)

        pbip_path = os.path.join(base, f"{name}.pbip")
        print(f"[PyPBI] Generated: {pbip_path}")
        print(f"[PyPBI] Open in Power BI Desktop to view your report.")
        return pbip_path

    # ------------------------------------------------------------------ .pbip
    def _write_pbip_file(self, base: str, name: str) -> None:
        pbip = {
            "version": "1.0",
            "artifacts": [
                {"report": {"path": f"{name}.Report"}},
            ],
            "settings": {
                "enableTmdl": True
            }
        }
        self._write_json(os.path.join(base, f"{name}.pbip"), pbip)

    # ----------------------------------------------------------------- Report
    def _write_report(self, report: Report, folder: str, name: str) -> None:
        os.makedirs(folder, exist_ok=True)

        # .platform file (required by Power BI)
        self._write_json(os.path.join(folder, ".platform"), {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {
                "type": "Report",
                "displayName": report.name,
            },
            "config": {
                "logicalId": self._stable_guid(name + ".report"),
            }
        })

        definition = os.path.join(folder, "definition")
        os.makedirs(definition, exist_ok=True)

        # report.json
        self._write_json(os.path.join(definition, "report.json"), report.report_json())

        # pages/
        pages_dir = os.path.join(definition, "pages")
        os.makedirs(pages_dir, exist_ok=True)

        for ordinal, page in enumerate(report.pages):
            page_dir = os.path.join(pages_dir, f"{page.id}_{self._slugify(page.display_name)}")
            os.makedirs(page_dir, exist_ok=True)

            # page.json
            self._write_json(os.path.join(page_dir, "page.json"), page.page_json(ordinal))

            # visuals/
            if page.visuals:
                visuals_dir = os.path.join(page_dir, "visuals")
                os.makedirs(visuals_dir, exist_ok=True)

                for visual in page.visuals:
                    visual_dir = os.path.join(visuals_dir, visual.id)
                    os.makedirs(visual_dir, exist_ok=True)
                    self._write_json(
                        os.path.join(visual_dir, "visual.json"),
                        visual.to_visual_json()
                    )

    # ------------------------------------------------------------- SemanticModel
    def _write_semantic_model(self, model: SemanticModel, folder: str, report_name: str) -> None:
        os.makedirs(folder, exist_ok=True)

        # .platform
        self._write_json(os.path.join(folder, ".platform"), {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {
                "type": "SemanticModel",
                "displayName": model.name,
            },
            "config": {
                "logicalId": self._stable_guid(report_name + ".model"),
            }
        })

        definition = os.path.join(folder, "definition")
        os.makedirs(definition, exist_ok=True)

        # database.tmdl
        self._write_text(
            os.path.join(definition, "database.tmdl"),
            model.database_tmdl()
        )

        # model.tmdl
        self._write_text(
            os.path.join(definition, "model.tmdl"),
            model.model_tmdl()
        )

        # relationships.tmdl
        if model.relationships:
            self._write_text(
                os.path.join(definition, "relationships.tmdl"),
                model.relationships_tmdl()
            )

        # tables/
        if model.tables:
            tables_dir = os.path.join(definition, "tables")
            os.makedirs(tables_dir, exist_ok=True)
            for table in model.tables:
                self._write_text(
                    os.path.join(tables_dir, f"{table.name}.tmdl"),
                    model.table_tmdl(table)
                )

    def _write_empty_semantic_model(self, folder: str, report_name: str) -> None:
        """Write a minimal semantic model stub (empty, no tables)."""
        os.makedirs(folder, exist_ok=True)
        self._write_json(os.path.join(folder, ".platform"), {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {"type": "SemanticModel", "displayName": report_name},
            "config": {"logicalId": self._stable_guid(report_name + ".model")},
        })
        definition = os.path.join(folder, "definition")
        os.makedirs(definition, exist_ok=True)
        self._write_text(os.path.join(definition, "database.tmdl"),
                         f"database {report_name}\n\tcompatibilityLevel: 1567\n")
        self._write_text(os.path.join(definition, "model.tmdl"),
                         f"model Model\n\tcompatibilityLevel: 1567\n")

    # ----------------------------------------------------------------- helpers
    @staticmethod
    def _write_json(path: str, data: dict, indent: int = 2) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=indent, ensure_ascii=False)

    @staticmethod
    def _write_text(path: str, text: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    @staticmethod
    def _slugify(s: str) -> str:
        import re
        return re.sub(r"[^A-Za-z0-9_-]", "_", s)

    @staticmethod
    def _stable_guid(seed: str) -> str:
        import hashlib
        h = hashlib.md5(seed.encode()).hexdigest()
        return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"
