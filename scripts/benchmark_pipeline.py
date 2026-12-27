"""No access to truth files in the inference or scoring path."""

import json, io
from pypdf import PdfReader
from src.extractor import MODEL
from src.extractor.pages import pages
from src.validator.desk import integrity, evaluate, read_csv, card

TEXT = "text_only_llm"
VISION = "vlm_deterministic"
SYSTEMS = [TEXT, VISION]
CAP = 12288
VERDICTS = ("DISCREPANCY", "ABSTAIN", "PASS")
BASELINE = """Independently audit the supplied study using its PDF text, raw CSV and split manifest. Return one JSON object {"verdict":"PASS" or "DISCREPANCY" or "ABSTAIN","findings":["brief reason"]}. Any proved contradiction or required seed missing/null is DISCREPANCY, including duplicate, overlapping or missing IDs. Compare trimmed string IDs. Otherwise if evidence is unavailable (including invisible plotted values), return ABSTAIN. Otherwise PASS. Verify every table and plotted value, use printed precision and specified scope. Do not infer invisible values."""
EXTRACT = """Transcribe all data rows of all tables and all numeric labels above bars or line points, from all images in order. Return only JSON {"claims":[{"page":1,"source_type":"table","metric":"n","column":"id","zone":"","reported_raw":"..."}]}. Use page number starting at 1. source_type table or figure. For Observations use metric n, for Mean use mean, Sample std use std, Macro F1 use macro_f1. Copy exact CSV field names. For charts use the field in the figure title or legend, accurately match series to colours, one claim per zone and series. zone is A, B, C or D, empty string for All. reported_raw must be a numeric string preserving printed trailing zeros and include % for percentages, including charts with a % axis. Do not include axis ticks, prose, or page numbers. Do not recompute or correct anything."""


def pdf_text(path):
    return "\n".join(page.extract_text() for page in PdfReader(path).pages)


def make_body(folder, system):
    if system == TEXT:
        content = (
            BASELINE
            + "\nPaper\n"
            + pdf_text(folder / "paper.pdf")
            + "\nCSV\n"
            + (folder / "data.csv").read_text(encoding="utf-8-sig")
            + "\nManifest\n"
            + (folder / "splits.json").read_text()
        )
        if len(content.encode()) > 24000:
            raise ValueError
    elif system == VISION:
        images = pages((folder / "paper.pdf").read_bytes(), 2)
        content = [dict(type="text", text=EXTRACT)] + [
            dict(type="image_url", image_url=dict(url="data:image/png;base64," + x))
            for x in images
        ]
    else:
        raise ValueError
    return json.dumps(
        dict(
            model=MODEL,
            temperature=0,
            chat_template_kwargs={"enable_thinking": False},
            max_tokens=CAP,
            response_format=dict(type="json_object"),
            messages=[dict(role="user", content=content)],
        )
    )


def verify(folder, claims):
    rows = read_csv((folder / "data.csv").read_bytes())
    manifest = json.loads((folder / "splits.json").read_text())
    checks = integrity(rows, manifest)
    # The protocol explicitly requires a recorded non-null seed.
    for c in checks:
        if c["rule_id"] == "MISSING_SEED":
            c.update(verdict="DISCREPANCY", severity="MEDIUM")
    if not isinstance(claims, list) or not claims:
        raise ValueError
    for c in claims:
        value = c["reported_raw"]
        if (
            not isinstance(value, str)
            or c["source_type"] not in ("table", "figure")
            or c["page"] not in (1, 2)
        ):
            raise ValueError
        spec = dict(
            c,
            reported_value=value,
            label=c["column"],
            unit="%" if value.endswith("%") else "number",
            prediction="predicted",
            filter={"zone": c["zone"]} if c.get("zone") else {},
        )
        checks.append(evaluate(spec, rows))
    if not any(c["metric"] == "n" for c in claims) or not any(
        c["source_type"] == "table" and c["metric"] != "n" for c in claims
    ):
        checks.append(
            card({}, "INCOMPLETE_TABLE", "ABSTAIN", "Unknown", "No count or estimate")
        )
    return next(v for v in VERDICTS if any(c["verdict"] == v for c in checks)), checks


def score(folder, system, content):
    obj = json.loads(content)
    if system == TEXT:
        if obj["verdict"] not in VERDICTS:
            raise ValueError
        return obj["verdict"], obj.get("findings", [])
    return verify(folder, obj["claims"])
