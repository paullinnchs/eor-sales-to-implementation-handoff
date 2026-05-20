import argparse
import json
import os
import re
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
INTAKE_PATH = ROOT / "templates" / "handoff-intake-template.json"
TEMPLATE_PATH = ROOT / "slack" / "handoff-summary-template.md"
PROMPT_PATH = ROOT / "prompts" / "generate-handoff-brief.md"

CURRENCY_FIELDS = {"estimated_annual_spend_usd"}
PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"


def format_value(key, value, inline):
    if isinstance(value, list):
        if not value:
            return "_(none)_"
        if inline:
            return ", ".join(str(v) for v in value)
        return "\n".join(f"- {v}" for v in value)
    if key in CURRENCY_FIELDS and isinstance(value, (int, float)):
        return f"${value:,.0f}"
    return str(value)


def strip_code_fences(text):
    text = text.strip()
    if not text.startswith("```"):
        return text
    lines = text.split("\n")
    lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def render(template, data):
    def replace(match):
        key = match.group(1)
        if key not in data:
            return match.group(0)
        line_start = template.rfind("\n", 0, match.start()) + 1
        line_end = template.find("\n", match.end())
        if line_end == -1:
            line_end = len(template)
        line = template[line_start:line_end].strip()
        inline = line != match.group(0)
        return format_value(key, data[key], inline)

    return PLACEHOLDER.sub(replace, template)


def fallback_brief(intake):
    customer = intake.get("customer_name", "Customer")
    countries = intake.get("countries", []) or []
    workers = intake.get("worker_count", "unknown")
    spend = intake.get("estimated_annual_spend_usd")
    spend_str = f"${spend:,.0f}" if isinstance(spend, (int, float)) else "unknown"
    go_live = intake.get("target_go_live_date", "TBD")
    specials = intake.get("special_requirements", []) or []
    risks = intake.get("known_risks", []) or []
    opens = intake.get("open_items", []) or []

    lines = []
    lines.append("*Executive summary*")
    lines.append(
        f"{customer} EOR engagement: {workers} workers across "
        f"{len(countries)} countries ({', '.join(countries) or 'TBD'}), "
        f"est. annual spend {spend_str}, target go-live {go_live}."
    )
    lines.append("")

    lines.append("*Key implementation risks*")
    if risks or specials:
        for r in risks:
            lines.append(f"- {r}")
        for s in specials:
            lines.append(f"- Scope risk: {s}")
    else:
        lines.append("- No risks captured in intake.")
    lines.append("")

    lines.append("*Missing information / open items*")
    if opens:
        for o in opens:
            lines.append(f"- {o}")
    else:
        lines.append("- None recorded.")
    lines.append("")

    lines.append("*Recommended next actions*")
    lines.append("- Schedule kickoff with PM, Compliance, Payroll, Finance.")
    lines.append("- Close open items before go-live and confirm country payroll calendars.")
    lines.append("- Confirm legal/compliance sign-off on all in-scope countries.")
    return "\n".join(lines)


def generate_ai_brief(intake, api_key, model):
    try:
        from openai import OpenAI
    except ImportError as e:
        raise RuntimeError(
            "openai package not installed. Run: pip install -r requirements.txt"
        ) from e

    prompt_template = PROMPT_PATH.read_text(encoding="utf-8")
    user_prompt = (
        f"{prompt_template}\n\n"
        "Format the response as Slack-friendly markdown using *bold section headers* "
        "and bullet lists (use - for bullets). Cover at minimum: Executive summary, "
        "Key implementation risks, Missing information / open items, Recommended next actions.\n\n"
        f"Intake JSON:\n```json\n{json.dumps(intake, indent=2)}\n```"
    )

    client = OpenAI(api_key=api_key)
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are an EOR implementation analyst writing concise handoff briefs."},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
    )
    return strip_code_fences(resp.choices[0].message.content)


def build_brief(intake):
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL)

    if not api_key:
        print("[brief] OPENAI_API_KEY not set — using local fallback brief.", file=sys.stderr)
        return fallback_brief(intake), "fallback"

    print(f"[brief] Generating brief with OpenAI (model={model})...", file=sys.stderr)
    try:
        return generate_ai_brief(intake, api_key, model), "ai"
    except Exception as e:
        print(f"[brief] OpenAI call failed ({e}) — using local fallback brief.", file=sys.stderr)
        return fallback_brief(intake), "fallback"


def main():
    parser = argparse.ArgumentParser(description="Post EOR sales-to-implementation handoff to Slack.")
    parser.add_argument("--dry-run", action="store_true", help="Print the rendered message instead of posting.")
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")

    intake = json.loads(INTAKE_PATH.read_text(encoding="utf-8"))
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    summary = render(template, intake)
    brief, mode = build_brief(intake)

    message = f"{summary.rstrip()}\n\n---\n\n*Implementation Brief* _(source: {mode})_\n\n{brief}"

    if args.dry_run:
        print(message)
        return

    webhook = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook:
        sys.exit("SLACK_WEBHOOK_URL not set")

    resp = requests.post(webhook, json={"text": message}, timeout=30)
    resp.raise_for_status()
    print(f"Posted to Slack ({resp.status_code}, brief source: {mode})")


if __name__ == "__main__":
    main()
