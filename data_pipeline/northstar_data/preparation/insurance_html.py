"""Published insurance comparison table/accordion parser, retained from D1."""

from html.parser import HTMLParser


class Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self.heading = ""
        self.heading_tag = None
        self.table = None
        self.row = None
        self.cell = None
        self.scenario_tag = None

    def handle_starttag(self, tag, attrs):
        if tag in {"h2", "h3", "h4", "h5", "h6"}:
            self.heading_tag = tag
            self.heading = ""
        if "x-acc-header-text" in dict(attrs).get("class", "").split():
            self.scenario_tag = tag
            self.heading = ""
        if tag == "table":
            self.table = {"heading": self.heading, "rows": []}
        if tag == "tr" and self.table is not None:
            self.row = []
        if tag in {"th", "td"} and self.row is not None:
            self.cell = ""

    def handle_data(self, text):
        if self.heading_tag or self.scenario_tag:
            self.heading += text
        if self.cell is not None:
            self.cell += text

    def handle_endtag(self, tag):
        if tag == self.heading_tag:
            self.heading_tag = None
        if tag == self.scenario_tag:
            self.scenario_tag = None
        if tag in {"th", "td"} and self.cell is not None:
            self.row.append(" ".join(self.cell.split()))
            self.cell = None
        if tag == "tr" and self.row is not None:
            self.table["rows"].append(self.row)
            self.row = None
        if tag == "table" and self.table is not None:
            self.tables.append(self.table)
            self.table = None
