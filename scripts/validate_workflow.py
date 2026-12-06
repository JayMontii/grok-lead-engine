#!/usr/bin/env python3
"""Parse the n8n workflow and fail if it contains secrets or lost its shape."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = ROOT / "workflows" / "lead-generation-engine.json"

NODE_ORDER = [
    "Start Lead Engine",
    "Grok Discover Businesses",
    "Validate, Classify and Price",
    "Remove Duplicate Businesses",
    "Save Leads to Google Sheets",
]

DISTRICTS = (
    "Belize",
    "Cayo",
    "Orange Walk",
    "Corozal",
    "Stann Creek",
    "Toledo",
)

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("xai_api_key", re.compile(r"xai-[A-Za-z0-9]{20,}")),
    ("openai_style_key", re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("google_api_key", re.compile(r"AIza[0-9A-Za-z\-_]{20,}")),
    ("bearer_token", re.compile(r"Bearer\s+[A-Za-z0-9._\-]{20,}")),
    ("aws_access_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("github_token", re.compile(r"ghp_[A-Za-z0-9]{20,}")),
    ("github_pat", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
    ("slack_token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("email", re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")),
    (
        "jwt",
        re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    ),
]

SHEET_ID_PATTERN = re.compile(r"spreadsheets/d/([^/\"'\s]+)")


def retired_terms() -> tuple[str, ...]:
    """Old product words. Built at runtime so this file does not contain them."""
    return ("tap" + "lab", "tap" + " lab", "nf" + "c")


def brand_hits(text: str) -> list[str]:
    lowered = text.lower()
    return [term for term in retired_terms() if term in lowered]


def scan_repo_brand() -> list[str]:
    errors: list[str] = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        hits = brand_hits(text)
        if hits:
            errors.append(f"{path.relative_to(ROOT)} contains retired wording")
    return errors


def find_issues(text: str) -> list[str]:
    issues: list[str] = []
    for name, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            issues.append(name)
    for sheet_id in SHEET_ID_PATTERN.findall(text):
        if sheet_id != "YOUR_SHEET_ID":
            issues.append("unexpected_sheet_id")
    return issues


def self_test() -> None:
    """Confirm the scanner flags constructed samples and ignores placeholders."""
    clean = (
        "id REPLACE_ME url https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID/edit"
    )
    clean_issues = find_issues(clean)
    if clean_issues:
        raise SystemExit(f"self-test: placeholder sample was flagged: {clean_issues}")

    samples = {
        "xai_api_key": "xai-" + ("A" * 24),
        "openai_style_key": "sk-" + ("b" * 24),
        "google_api_key": "AIza" + ("C" * 30),
        "bearer_token": "Bearer " + ("d" * 24),
        "aws_access_key": "AKIA" + ("E" * 16),
        "github_token": "ghp_" + ("f" * 24),
        "github_pat": "github_pat_" + ("g" * 22),
        "slack_token": "xoxb-" + ("h" * 12),
        "private_key": "-----BEGIN " + "PRIVATE KEY-----",
        "email": "person" + "@" + "example.com",
        "jwt": "eyJ" + ("a" * 12) + "." + ("b" * 12) + "." + ("c" * 12),
        "unexpected_sheet_id": (
            "https://docs.google.com/spreadsheets/d/" + ("Ab" * 22) + "/edit"
        ),
    }
    for name, sample in samples.items():
        found = find_issues(sample)
        if name not in found and not (
            name == "unexpected_sheet_id" and "unexpected_sheet_id" in found
        ):
            raise SystemExit(f"self-test: {name} was not flagged (got {found})")

    joined_term, spaced_term, short_term = retired_terms()
    spaced = "Tap" + " Lab"
    joined = "TAP" + "LAB"
    short = "NF" + "C"
    if spaced_term not in brand_hits(spaced):
        raise SystemExit("self-test: spaced brand sample was not flagged")
    if joined_term not in brand_hits(joined):
        raise SystemExit("self-test: joined brand sample was not flagged")
    if short_term not in brand_hits(short):
        raise SystemExit("self-test: short brand sample was not flagged")
    if brand_hits("Orange Walk and Corozal"):
        raise SystemExit("self-test: district names were flagged")


def next_node(connections: dict, source: str) -> str | None:
    try:
        link = connections[source]["main"][0][0]
    except (KeyError, IndexError, TypeError):
        return None
    if not isinstance(link, dict):
        return None
    node = link.get("node")
    return node if isinstance(node, str) else None


def check_workflow(data: dict, text: str) -> list[str]:
    errors: list[str] = []
    if data.get("name") != "Lead Generation Engine":
        errors.append("workflow name changed")

    nodes = data.get("nodes")
    if not isinstance(nodes, list):
        return errors + ["nodes array missing"]

    by_name = {}
    for node in nodes:
        if isinstance(node, dict) and isinstance(node.get("name"), str):
            by_name[node["name"]] = node

    if [node.get("name") for node in nodes] != NODE_ORDER:
        errors.append(f"node order is {[node.get('name') for node in nodes]}")

    connections = data.get("connections")
    if not isinstance(connections, dict):
        errors.append("connections missing")
        connections = {}

    for source, target in zip(NODE_ORDER, NODE_ORDER[1:]):
        if next_node(connections, source) != target:
            errors.append(f"{source} does not connect to {target}")

    grok = by_name.get("Grok Discover Businesses", {})
    params = grok.get("parameters", {})
    if params.get("url") != "https://api.x.ai/v1/responses":
        errors.append("Grok node URL is not the xAI responses endpoint")
    if params.get("method") != "POST":
        errors.append("Grok node method is not POST")
    body = params.get("jsonBody")
    if not isinstance(body, dict):
        errors.append("jsonBody is missing")
    else:
        if body.get("model") != "grok-4":
            errors.append("model is not grok-4")
        tools = body.get("tools")
        if tools != [{"type": "web_search"}]:
            errors.append("web_search tool missing")
        text_format = body.get("text", {}).get("format", {})
        if text_format.get("type") != "json_schema" or text_format.get("strict") is not True:
            errors.append("strict JSON schema missing")
        system = ""
        user = ""
        messages = body.get("input")
        if isinstance(messages, list) and len(messages) >= 2:
            system = str(messages[0].get("content", ""))
            user = str(messages[1].get("content", ""))
        if "NEVER invent" not in system:
            errors.append("system prompt lost the do-not-invent instruction")
        if "Find 20" not in user:
            errors.append("user prompt lost the default count")
        if 'Local business offer' not in user:
            errors.append("user prompt lost the default offer name")
        missing = [name for name in DISTRICTS if name not in user]
        if missing:
            errors.append("user prompt lost districts: " + ", ".join(missing))

    credential = grok.get("credentials", {}).get("xAiApi", {})
    if credential.get("id") != "REPLACE_ME":
        errors.append("xAI credential id is not REPLACE_ME")

    code = by_name.get("Validate, Classify and Price", {}).get("parameters", {})
    js_code = code.get("jsCode", "")
    if not isinstance(js_code, str):
        errors.append("code node has no jsCode")
        js_code = ""
    for snippet in (
        "PRODUCT_NAME",
        "PRICE_LOW",
        "PRICE_HIGH",
        "UNIT_COST",
        "ORDER_QTY",
        "REQUESTED_COUNT = 20",
        "Pending human approval",
        "dedupe_key",
        "google_profile_status",
        "est_units",
        "est_order_cost_bzd",
        "product_name",
    ):
        if snippet not in js_code:
            errors.append(f"code node missing {snippet}")
    if brand_hits(js_code) or brand_hits(text):
        errors.append("workflow contains retired product wording")

    dedupe = by_name.get("Remove Duplicate Businesses", {}).get("parameters", {})
    if dedupe.get("fieldsToCompare") != "dedupe_key":
        errors.append("duplicate node does not compare dedupe_key")

    sheets = by_name.get("Save Leads to Google Sheets", {}).get("parameters", {})
    document = sheets.get("documentId", {})
    document_value = document.get("value") if isinstance(document, dict) else ""
    if document_value != "https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID/edit":
        errors.append("sheet document URL lost the YOUR_SHEET_ID placeholder")
    sheet_name = sheets.get("sheetName", {})
    if not isinstance(sheet_name, dict) or sheet_name.get("value") != "Leads":
        errors.append("sheet name is not Leads")
    if sheets.get("operation") != "appendOrUpdate":
        errors.append("sheet operation is not appendOrUpdate")
    columns = sheets.get("columns", {})
    if columns.get("mappingMode") != "autoMapInputData":
        errors.append("sheet mapping mode is not autoMapInputData")
    if columns.get("matchingColumns") != ["dedupe_key"]:
        errors.append("sheet match column is not dedupe_key")
    sheet_credential = (
        by_name.get("Save Leads to Google Sheets", {})
        .get("credentials", {})
        .get("googleSheetsOAuth2Api", {})
    )
    if sheet_credential.get("id") != "REPLACE_ME":
        errors.append("Google Sheets credential id is not REPLACE_ME")

    if text.count("REPLACE_ME") != 2 or text.count("YOUR_SHEET_ID") != 1:
        errors.append("expected two REPLACE_ME ids and one YOUR_SHEET_ID")

    secret_issues = find_issues(text)
    if secret_issues:
        errors.append("secret scan flagged: " + ", ".join(secret_issues))

    errors.extend(scan_repo_brand())
    return errors


def main() -> int:
    self_test()
    if not WORKFLOW_PATH.is_file():
        print(f"FAIL: missing {WORKFLOW_PATH}", file=sys.stderr)
        return 1
    text = WORKFLOW_PATH.read_text(encoding="utf-8")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        print(f"FAIL: workflow JSON did not parse: {exc}", file=sys.stderr)
        return 1
    if not isinstance(data, dict):
        print("FAIL: workflow JSON must be an object", file=sys.stderr)
        return 1
    errors = check_workflow(data, text)
    if errors:
        print("FAIL: workflow validation failed", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("OK: workflow JSON parses, the node chain matches, and no secrets were found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
