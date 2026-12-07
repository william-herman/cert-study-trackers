#!/usr/bin/env python3
"""Build every data/*.yaml into docs/<slug>/index.html and refresh docs/index.html.

Usage: python3 scripts/build.py      (needs PyYAML: pip install pyyaml)
"""
import datetime as dt
import html
import json
import urllib.parse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA, TEMPLATE, DOCS = ROOT / "data", ROOT / "template", ROOT / "docs"
LEDGER = DATA / "ledger"
REPO = "https://github.com/william-herman/cert-study-trackers"
SITE = "william-herman.github.io/cert-study-trackers"

REQUIRED = ["slug", "code", "name", "issuer", "category", "kind", "confidence", "blueprint", "last_checked", "summary", "sections", "sources"]
KINDS = {"exam", "path"}
# Index tabs, in display order (an "All" tab is always added first).
CATEGORIES = {"project-management": "Project management", "ai": "AI", "cybersecurity": "Cybersecurity and networking"}
TIERS = {"field-validated": "Field-validated", "source-traced": "Source-traced", "peer-reviewed": "Peer-reviewed"}
TIER_ICON = {
    "field-validated": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 3 5 6v6c0 4 3 7 7 9 4-2 7-5 7-9V6Z"/><path d="m9 12 2 2 4-4"/></svg>',
    "peer-reviewed": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="9" cy="8" r="3.5"/><path d="M3 20a6 6 0 0 1 12 0M16 4.5a3.5 3.5 0 0 1 0 7M18 14a5.5 5.5 0 0 1 3 6"/></svg>',
    "source-traced": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/></svg>',
}


def _poly(n, r=26, cx=32, cy=32, rot=-90):
    import math
    return " ".join(f"{cx + r * math.cos(math.radians(rot + i * 360 / n)):.1f},{cy + r * math.sin(math.radians(rot + i * 360 / n)):.1f}"
                    for i in range(n))


def _txt(t, fill, y=37):
    size = 18 if len(t) <= 3 else 15 if len(t) <= 4 else 12
    return f'<text x="32" y="{y}" text-anchor="middle" font-size="{size}" fill="{fill}">{html.escape(t)}</text>'


# Card themes. Each issuer's card borrows its colours and the general shape of its certification badges, redrawn as
# our own simple emblems. No issuer logos or badge artwork are used. Google asks others not to use its brand colours,
# so its theme stays neutral grey; Scrum Inc. publishes no colours, so it falls back to the site blue.
ISSUERS = {
    "AWS": ("#232F3E", "#ED7100", lambda t: f'<polygon points="{_poly(6, 28)}" fill="#232F3E" stroke="#4a5a70" stroke-width="2"/>{_txt(t, "#fff", 33)}<rect x="13" y="40" width="38" height="6" fill="#ED7100"/>'),
    "Anthropic": ("#F0EEE6", "#D97757", lambda t: f'<polygon points="{_poly(9, 29)}" fill="#D97757"/>{_txt(t, "#fff")}'),
    "Google Cloud": ("#F1F3F4", "#9AA0A6", lambda t: f'<circle cx="32" cy="32" r="29" fill="#fff" stroke="#DADCE0" stroke-width="2"/><circle cx="32" cy="32" r="22" fill="none" stroke="#E8EAED" stroke-width="2"/>{_txt(t, "#3C4043", 36)}'),
    "CompTIA": ("#F5F5F5", "#EE3224", lambda t: f'<circle cx="32" cy="32" r="28" fill="#fff" stroke="#B5B5B5" stroke-width="2"/><rect x="6" y="24" width="52" height="16" rx="2" fill="#EE3224"/>{_txt(t, "#fff", 37)}'),
    "ISC2": ("#EEF5E6", "#9AC23C", lambda t: f'<path d="M44 6H18a12 12 0 0 0-12 12v28a12 12 0 0 0 12 12h28a12 12 0 0 0 12-12V30" fill="#fff" stroke="#7FB7B5" stroke-width="5" stroke-linecap="round"/><path d="M58 40v6a12 12 0 0 1-12 12H32" fill="none" stroke="#9AC23C" stroke-width="5" stroke-linecap="round"/>{_txt(t, "#1a1a1a", 38)}'),
    "Cisco": ("#EAF6FB", "#049FD9", lambda t: f'<circle cx="32" cy="32" r="29" fill="#fff"/><path d="M11 21a24 24 0 0 0 0 22M53 21a24 24 0 0 1 0 22" fill="none" stroke="#049FD9" stroke-width="4" stroke-linecap="round"/>{_txt(t, "#0b3d5c", 37)}'),
    "PMI": ("#EFE9F8", "#4F17A8", lambda t: f'<circle cx="32" cy="32" r="28" fill="#4F17A8"/><circle cx="32" cy="32" r="22" fill="none" stroke="#5fb3cc" stroke-width="2"/>{_txt(t, "#fff")}'),
    "Scrum.org": ("#E8F4EE", "#1F7A4D", lambda t: f'<circle cx="32" cy="32" r="28" fill="#fff" stroke="#1F7A4D" stroke-width="6"/><circle cx="32" cy="32" r="21" fill="none" stroke="#CFE6D9" stroke-width="1.5"/>{_txt(t, "#1F7A4D", 37)}'),
    "Scrum Alliance": ("#E9EBF1", "#182340", lambda t: f'<circle cx="32" cy="32" r="28" fill="#182340"/>{_txt(t, "#fff")}'),
}
DEFAULT_ISSUER = ("#EEF1FD", "#3654D6", lambda t: f'<rect x="6" y="6" width="52" height="52" rx="14" fill="#3654D6"/>{_txt(t, "#fff")}')


def theme(cert):
    cover, ink, emblem = ISSUERS.get(cert["issuer"], DEFAULT_ISSUER)
    art = emblem(str(cert.get("badge") or cert["code"].split("-")[0]))
    return cover, ink, f'<svg class="emblem" viewBox="0 0 64 64" width="64" height="64" aria-hidden="true">{art}</svg>'


def validate(cert, path):
    errs = [f"missing field '{k}'" for k in REQUIRED if k not in cert]
    if errs:
        return errs
    if cert["slug"] != path.stem:
        errs.append(f"slug '{cert['slug']}' doesn't match file name '{path.stem}'")
    if cert["category"] not in CATEGORIES:
        errs.append(f"category must be one of {sorted(CATEGORIES)}")
    if cert["kind"] not in KINDS:
        errs.append(f"kind must be one of {sorted(KINDS)}")
    if cert["confidence"] not in TIERS:
        errs.append(f"confidence must be one of {sorted(TIERS)}")
    for k in ("title", "version"):
        if k not in cert["blueprint"]:
            errs.append(f"blueprint.{k} missing")
    try:
        dt.date.fromisoformat(str(cert["last_checked"]))
    except ValueError:
        errs.append("last_checked must be YYYY-MM-DD")
    if not cert["sources"]:
        errs.append("at least one source is required")
    seen, sec_ids = set(), set()
    domain_ids = {d["id"] for d in cert.get("domains", [])}
    for sec in cert["sections"]:
        if sec["id"] in sec_ids:
            errs.append(f"duplicate section id '{sec['id']}'")
        sec_ids.add(sec["id"])
        if "domain" in sec and sec["domain"] not in domain_ids:
            errs.append(f"section '{sec['id']}' points to unknown domain {sec['domain']}")
        for g in sec["groups"]:
            for it in g["items"]:
                if it["id"] in seen:
                    errs.append(f"duplicate item id '{it['id']}'")
                seen.add(it["id"])
    for o in (cert.get("objectives") or {}).get("items", []):
        oid = "ts-" + str(o["id"])
        if oid in seen:
            errs.append(f"duplicate objective id '{o['id']}'")
        seen.add(oid)
    weights = [d.get("weight") for d in cert.get("domains", [])]
    if any(w is not None for w in weights):
        if any(w is None for w in weights):
            errs.append("either every domain has a weight or none do")
        # Issuers sometimes publish rounded weights (ISC2 CC sums to 99.9), so allow a small tolerance.
        elif abs(sum(weights) - 100) > 0.2:
            total = round(sum(weights), 1)
            errs.append(f"domain weights add to {total}, not 100")
    return errs


def checkable(cert):
    """Every id a visitor can tick, mapped to its text (items plus coverage objectives)."""
    out = {}
    for sec in cert["sections"]:
        for g in sec["groups"]:
            for it in g["items"]:
                out[it["id"]] = it["text"] if isinstance(it["text"], str) else str(it["text"])
    for o in (cert.get("objectives") or {}).get("items", []):
        out["ts-" + str(o["id"])] = o["name"]
    return out


def reconcile(cert):
    """Keep ticks safe across updates.

    data/ledger/<slug>.json remembers every id ever published, with its text. An id that disappears from the
    YAML must either be named in a new item's `replaces:` (the tick carries over) or listed under top-level
    `archived:` (the tick is shown in the tracker's Archived section). Otherwise the build fails, so nobody's
    progress is dropped by accident. Returns (errors, archive list, replaces map, new ledger)."""
    path = LEDGER / f"{cert['slug']}.json"
    current = checkable(cert)
    ledger = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    repl = {}
    for sec in cert["sections"]:
        for g in sec["groups"]:
            for it in g["items"]:
                if it.get("replaces"):
                    repl[it["id"]] = [str(x) for x in it["replaces"]]
    for o in (cert.get("objectives") or {}).get("items", []):
        if o.get("replaces"):
            repl["ts-" + str(o["id"])] = [str(x) for x in o["replaces"]]
    archived = {str(a["id"]): a for a in cert.get("archived", []) or []}
    replaced_by = {old: new for new, olds in repl.items() for old in olds}
    errs, arch = [], []
    for old in replaced_by:
        if old in current:
            errs.append(f"'{replaced_by[old]}' replaces '{old}', but '{old}' is still in the tracker")
        elif old not in ledger and old not in archived:
            errs.append(f"'{replaced_by[old]}' replaces unknown id '{old}'")
    for aid, a in archived.items():
        if aid in current:
            errs.append(f"archived id '{aid}' is still in the tracker")
        elif aid not in ledger and "text" not in a:
            errs.append(f"archived id '{aid}' was never published; give it a text or remove it")
    for old, text in ledger.items():
        if old in current:
            continue
        if old in replaced_by:
            arch.append({"id": old, "text": text, "into": replaced_by[old]})
        elif old in archived:
            a = archived[old]
            arch.append({"id": old, "text": a.get("text", text), "reason": a.get("reason", ""), "removed": str(a.get("removed", ""))})
        else:
            errs.append(f"item '{old}' was published before but is gone. Add it to a new item's `replaces:` "
                        f"or to top-level `archived:` so visitors' ticks are kept")
    new_ledger = dict(ledger)
    new_ledger.update(current)
    return errs, arch, repl, new_ledger


def write_review_form(certs):
    """Regenerate the peer-review issue form so its tracker list always matches data/."""
    options = [f'{c["code"]}: {c["name"]}' for c in sorted(certs, key=lambda c: c["code"])]
    form = {
        "name": "Peer review a tracker",
        "description": "Hold one of these certifications? Check its tracker against your experience.",
        "title": "[CODE] Peer review",
        "labels": ["peer-review"],
        "body": [
            {"type": "markdown", "attributes": {"value": (
                "Thanks for reviewing! Trackers are built from each certifying body's official sources. "
                "Your review helps confirm they match what the exam actually tests.\n\n"
                "**Please don't share actual exam questions or answers.** Certification exams are under NDA; "
                "describe topics and patterns instead. Reviews that include exam content will be deleted.")}},
            {"type": "dropdown", "id": "tracker", "attributes": {"label": "Which tracker are you reviewing?", "options": options},
             "validations": {"required": True}},
            {"type": "dropdown", "id": "holds", "attributes": {"label": "Do you hold this certification?",
             "options": ["Yes, it's current", "Yes, but it has lapsed", "No, but I've taken the exam", "No"]},
             "validations": {"required": True}},
            {"type": "input", "id": "passed", "attributes": {"label": "When did you pass it?",
             "description": "Month and year is enough. It tells us which exam version you're comparing against.",
             "placeholder": "e.g. March 2026"}},
            {"type": "dropdown", "id": "accuracy", "attributes": {"label": "Overall, how well does the tracker match the exam?",
             "options": ["Matches well", "Mostly matches, with a few gaps", "Significant gaps or errors"]},
             "validations": {"required": True}},
            {"type": "textarea", "id": "issues", "attributes": {"label": "What's wrong, outdated or missing?",
             "description": "Point to the section or item where you can. Link an official source if something changed."},
             "validations": {"required": True}},
            {"type": "textarea", "id": "insights", "attributes": {"label": "What did the exam emphasize? (optional)",
             "description": "Patterns and topics only, e.g. which areas felt heavier than the guide suggests. These can go in the tracker's lens box."}},
            {"type": "dropdown", "id": "credit", "attributes": {"label": "May we credit you on the tracker?",
             "options": ["Yes, by name", "Yes, by name with my LinkedIn", "No, keep me anonymous"]},
             "validations": {"required": True}},
            {"type": "input", "id": "name", "attributes": {"label": "Name and LinkedIn (if you'd like credit)"}},
            {"type": "checkboxes", "id": "terms", "attributes": {"label": "Confirm", "options": [
                {"label": "My review contains no actual exam questions or answers.", "required": True},
                {"label": "My suggestions may be published in the trackers under CC BY 4.0.", "required": True}]}},
        ],
    }
    dest = ROOT / ".github" / "ISSUE_TEMPLATE" / "peer-review.yml"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("# Generated by scripts/build.py from data/. Edit the build script, not this file.\n"
                    + yaml.safe_dump(form, sort_keys=False, allow_unicode=True, width=1000), encoding="utf-8")


def share_data(certs):
    """Compact per-tracker id lists for the share image: required items, grouped by section."""
    out = []
    for c in certs:
        secs = [{"title": s.get("short") or s["title"],
                 "ids": [i["id"] for g in s["groups"] for i in g["items"] if i.get("tag") != "optional"]} for s in c["sections"]]
        obj = c.get("objectives") or {}
        if obj.get("items"):
            secs.append({"title": obj.get("title", "Coverage"), "ids": ["ts-" + str(o["id"]) for o in obj["items"]]})
        text = {k: plain(v) for k, v in checkable(c).items()}
        ids = [i for s in secs for i in s["ids"]]
        out.append({"slug": c["slug"], "code": c["code"], "name": c["name"], "category": c["category"],
                    "ids": ids, "sections": secs, "repl": c.get("_replaces", {}), "itemText": {i: text[i] for i in ids}})
    return json.dumps(out, ensure_ascii=False).replace("</", "<\\/")


def plain(md, limit=90):
    """Markdown item text to a short plain-text label (for the home page's "Up next")."""
    import re
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", str(md))
    t = re.sub(r"[*`]", "", t).strip()
    return t if len(t) <= limit else t[:limit - 1].rsplit(" ", 1)[0] + "…"


def fmt_date(ymd):
    d = dt.date.fromisoformat(ymd)
    return f"{d:%b} {d.day}, {d.year}"


def count(cert):
    n = sum(1 for s in cert["sections"] for g in s["groups"] for i in g["items"] if i.get("tag") != "optional")
    return n + len((cert.get("objectives") or {}).get("items", []))


def main():
    css = (TEMPLATE / "tracker.css").read_text(encoding="utf-8")
    icon = "data:image/svg+xml," + urllib.parse.quote((TEMPLATE / "icon.svg").read_text(encoding="utf-8").strip(), safe=" /:=',")
    head = (TEMPLATE / "head.html").read_text(encoding="utf-8").replace("{{ICON}}", icon)
    share = (TEMPLATE / "share.html").read_text(encoding="utf-8")
    toggle = (TEMPLATE / "toggle.html").read_text(encoding="utf-8")
    page = (TEMPLATE / "tracker.html").read_text(encoding="utf-8")
    index_tpl = (TEMPLATE / "index.html").read_text(encoding="utf-8")
    certs, failed, ledgers = [], False, {}

    for path in sorted(DATA.glob("*.yaml")):
        cert = yaml.safe_load(path.read_text(encoding="utf-8"))
        cert["last_checked"] = str(cert.get("last_checked", ""))
        errs = validate(cert, path)
        if errs:
            failed = True
            print(f"ERROR {path.name}:\n  - " + "\n  - ".join(errs), file=sys.stderr)
            continue
        rerrs, arch, repl, new_ledger = reconcile(cert)
        if rerrs:
            failed = True
            print(f"ERROR {path.name}:\n  - " + "\n  - ".join(rerrs), file=sys.stderr)
            continue
        cert["_archive"], cert["_replaces"] = arch, repl
        cert["_theme"] = dict(zip(("cover", "ink"), theme(cert)[:2]))
        cert["_category_label"] = CATEGORIES[cert["category"]]
        ledgers[cert["slug"]] = new_ledger
        title = f"{cert['code']} Study Tracker"
        data = json.dumps(cert, ensure_ascii=False).replace("</", "<\\/")
        out = (page.replace("{{HEAD}}", head).replace("{{TOGGLE}}", toggle).replace("{{CSS}}", css)
                   .replace("{{ICON}}", icon).replace("{{TITLE}}", html.escape(title))
                   .replace("{{DESCRIPTION}}", html.escape(cert["summary"]))
                   .replace("{{REPO}}", REPO)
                   .replace("{{DATA}}", data))
        dest = DOCS / cert["slug"] / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(out, encoding="utf-8")
        certs.append(cert)
        print(f"OK {path.name} -> docs/{cert['slug']}/  ({count(cert)} checkable items)")

    def card(c):
        cover, ink, emblem = theme(c)
        e = html.escape
        search = " ".join([c["code"], c["name"], c["issuer"], c.get("level", ""), CATEGORIES[c["category"]]]).lower()
        return (f'<a class="card" data-cat="{c["category"]}" data-slug="{e(c["slug"])}" data-search="{e(search)}" href="{e(c["slug"])}/" '
                f'style="--cover:{cover};--ink:{ink}"><span class="cover"></span>{emblem}<span class="card-body">'
                f'<span class="iss">{e(c["issuer"])}</span><span class="nm">{e(c["name"])}</span>'
                f'<span class="meta"><span>{e(c.get("level", ""))}</span><span class="tier {c["confidence"]}">{TIER_ICON[c["confidence"]]}{TIERS[c["confidence"]]}</span>'
                f'<span>{count(c)} items</span></span>'
                f'<span class="prog"><span class="track" role="progressbar" aria-label="Your progress in {e(c["code"])}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i></i></span>'
                f'<span class="ptxt">Not started</span></span></span></a>')
    cards = "".join(
        f'<section class="field-group" data-cat="{k}" aria-labelledby="f-{k}"><h2 class="field-h" id="f-{k}"><span class="dot {k}"></span>{html.escape(v)}</h2>'
        f'<div class="cards">' + "".join(card(c) for c in sorted((c for c in certs if c["category"] == k), key=lambda c: (c["issuer"], c["code"]))) + '</div></section>'
        for k, v in CATEGORIES.items() if any(c["category"] == k for c in certs))
    review_opts = "".join(f'<option value="{html.escape(c["code"])}">{html.escape(c["code"])}: {html.escape(c["name"])}</option>'
                          for c in sorted(certs, key=lambda c: c["code"]))
    tabs = f'<button type="button" class="tab" data-cat="all" aria-pressed="true">All <span class="k">{len(certs)}</span></button>' + "".join(
        f'<button type="button" class="tab" data-cat="{k}" aria-pressed="false"><span class="dot {k}"></span>{v} <span class="k">{sum(c["category"] == k for c in certs)}</span></button>'
        for k, v in CATEGORIES.items())
    (DOCS / "index.html").write_text(index_tpl.replace("{{HEAD}}", head).replace("{{TOGGLE}}", toggle).replace("{{CSS}}", css)
                                     .replace("{{SHARE}}", share.replace("{{SHARE_DATA}}", share_data(certs)).replace("{{SITE}}", SITE))
                                     .replace("{{ICON}}", icon).replace("{{SHARE_DATA}}", share_data(certs)).replace("{{TABS}}", tabs).replace("{{CARDS}}", cards).replace("{{REVIEW_OPTIONS}}", review_opts)
                                     .replace("{{REPO}}", REPO)
                                     .replace("{{ICON_FV}}", TIER_ICON["field-validated"]).replace("{{ICON_ST}}", TIER_ICON["source-traced"])
                                     .replace("{{ICON_PR}}", TIER_ICON["peer-reviewed"]), encoding="utf-8")
    if not failed:
        # Only record the new ids once everything built cleanly.
        LEDGER.mkdir(parents=True, exist_ok=True)
        for slug, led in ledgers.items():
            (LEDGER / f"{slug}.json").write_text(json.dumps(led, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"OK data/ledger/ ({len(ledgers)} trackers)")
    write_review_form(certs)
    print("OK .github/ISSUE_TEMPLATE/peer-review.yml")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    print(f"OK docs/index.html ({len(certs)} trackers)")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
