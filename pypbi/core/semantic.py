"""
Semantic model objects — map to TMDL files in the .SemanticModel/definition/ folder.

TMDL (Tabular Model Definition Language) is Power BI's text-based format for
describing tables, columns, measures, and relationships.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional, Literal

DataType = Literal["string", "int64", "double", "boolean", "dateTime", "decimal"]
CardinalityType = Literal["oneToMany", "manyToOne", "manyToMany", "oneToOne"]


@dataclass
class Column:
    """A column in a Power BI table."""
    name: str
    data_type: DataType = "string"
    source_column: Optional[str] = None          # physical column name in source
    format_string: Optional[str] = None
    is_hidden: bool = False
    summarize_by: str = "none"                   # none | sum | avg | count | min | max

    def to_tmdl(self) -> str:
        src = self.source_column or self.name
        lines = [f"\tcolumn {self.name}"]
        lines.append(f"\t\tdataType: {self.data_type}")
        lines.append(f"\t\tsourceColumn: {src}")
        if self.format_string:
            lines.append(f"\t\tformatString: {self.format_string}")
        if self.is_hidden:
            lines.append("\t\tisHidden")
        if self.summarize_by != "none":
            lines.append(f"\t\tsummarizeBy: {self.summarize_by}")
        return "\n".join(lines)


@dataclass
class Measure:
    """A DAX measure."""
    name: str
    expression: str
    format_string: Optional[str] = None
    description: Optional[str] = None
    is_hidden: bool = False

    def to_tmdl(self) -> str:
        expr_lines = self.expression.strip().split("\n")
        if len(expr_lines) == 1:
            dax = expr_lines[0]
        else:
            dax = "\n\t\t\t".join(expr_lines)

        lines = [f"\tmeasure '{self.name}' = {dax}"]
        if self.format_string:
            lines.append(f"\t\tformatString: {self.format_string}")
        if self.description:
            lines.append(f"\t\tdescription: {self.description}")
        if self.is_hidden:
            lines.append("\t\tisHidden")
        return "\n".join(lines)


@dataclass
class Table:
    """
    A table in the semantic model.

    `source` is the M-query source expression. For CSV files you can pass
    a filename and the library generates an appropriate M query.
    For SQL, pass an M query string directly.
    """
    name: str
    source: Optional[str] = None      # filepath (csv/xlsx) or raw M expression
    m_expression: Optional[str] = None  # if provided, used as-is in TMDL
    columns: List[Column] = field(default_factory=list)
    measures: List[Measure] = field(default_factory=list)
    is_hidden: bool = False
    description: Optional[str] = None

    def add_column(self, col: Column) -> "Table":
        self.columns.append(col)
        return self

    def add_measure(self, measure: Measure) -> "Table":
        self.measures.append(measure)
        return self

    def _build_m_expression(self) -> str:
        """Generate M expression from source path if not provided explicitly."""
        if self.m_expression:
            return self.m_expression
        if not self.source:
            return f'Table.FromRows({{}})'

        src = self.source
        if src.lower().endswith(".csv"):
            return (
                f'let\n'
                f'    Source = Csv.Document(File.Contents("{src}"), '
                f'[Delimiter=",", Columns=null, Encoding=1252, QuoteStyle=QuoteStyle.None]),\n'
                f'    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true])\n'
                f'in\n'
                f'    #"Promoted Headers"'
            )
        if src.lower().endswith((".xlsx", ".xls")):
            return (
                f'let\n'
                f'    Source = Excel.Workbook(File.Contents("{src}"), null, true),\n'
                f'    Sheet = Source{{[Item="{self.name}",Kind="Sheet"]}}[Data],\n'
                f'    #"Promoted Headers" = Table.PromoteHeaders(Sheet, [PromoteAllScalars=true])\n'
                f'in\n'
                f'    #"Promoted Headers"'
            )
        # Treat as raw M expression
        return src

    def to_tmdl(self) -> str:
        lines = [f"table {self.name}"]
        if self.description:
            lines.append(f"\tdescription: {self.description}")
        if self.is_hidden:
            lines.append("\tisHidden")

        # M partition
        m_expr = self._build_m_expression()
        lines.append(f"\tpartition {self.name} = m")
        lines.append("\t\tmode: import")
        lines.append("\t\tsource =")
        for m_line in m_expr.split("\n"):
            lines.append(f"\t\t\t{m_line}")

        for col in self.columns:
            lines.append(col.to_tmdl())
        for measure in self.measures:
            lines.append(measure.to_tmdl())

        return "\n".join(lines)


@dataclass
class Relationship:
    """A relationship between two tables."""
    from_table: str
    from_column: str
    to_table: str
    to_column: str
    cardinality: CardinalityType = "manyToOne"
    is_active: bool = True
    cross_filtering_behavior: str = "singleDirection"

    def to_tmdl(self) -> str:
        lines = [
            f"\trelationship {self.from_table}_{self.from_column}_to_{self.to_table}",
            f"\t\tfromColumn: {self.from_table}.{self.from_column}",
            f"\t\ttoColumn: {self.to_table}.{self.to_column}",
            f"\t\tcardinality: {self.cardinality}",
        ]
        if not self.is_active:
            lines.append("\t\tisActive: false")
        if self.cross_filtering_behavior != "singleDirection":
            lines.append(f"\t\tcrossFilteringBehavior: {self.cross_filtering_behavior}")
        return "\n".join(lines)


class SemanticModel:
    """
    The Power BI semantic model — generates the .SemanticModel/definition/ folder
    containing model.tmdl, relationships.tmdl, and a tables/ subfolder with one
    .tmdl file per table.
    """

    def __init__(self, name: str, description: Optional[str] = None) -> None:
        self.name = name
        self.description = description
        self.tables: List[Table] = []
        self.relationships: List[Relationship] = []
        self.compatibility_level: int = 1567

    def add_table(self, table: Table) -> "SemanticModel":
        self.tables.append(table)
        return self

    def add_relationship(self, rel: Relationship) -> "SemanticModel":
        self.relationships.append(rel)
        return self

    def model_tmdl(self) -> str:
        """Top-level model.tmdl content."""
        lines = [
            "model Model",
            f"\tcompatibilityLevel: {self.compatibility_level}",
        ]
        if self.description:
            lines.append(f"\tdescription: {self.description}")
        # Reference each table
        for table in self.tables:
            lines.append(f"\tref table {table.name}")
        return "\n".join(lines) + "\n"

    def relationships_tmdl(self) -> str:
        """relationships.tmdl content."""
        if not self.relationships:
            return ""
        lines = ["relationships"]
        for rel in self.relationships:
            lines.append(rel.to_tmdl())
        return "\n".join(lines) + "\n"

    def table_tmdl(self, table: Table) -> str:
        """Per-table TMDL file content — Table.to_tmdl() already starts with 'table Name'."""
        return table.to_tmdl() + "\n"

    def database_tmdl(self) -> str:
        """database.tmdl file content."""
        return (
            f"database {self.name}\n"
            f"\tcompatibilityLevel: {self.compatibility_level}\n"
        )
