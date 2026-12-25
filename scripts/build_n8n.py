"""Builds n8n/connected: one workflow per agent. Each shows a form, calls the agents service and shows the report.

    python scripts/build_n8n.py
"""
import json
import sys
import types
import typing
import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from microagents.core.contract import FileInput  # noqa: E402
from microagents.registry import AGENTS  # noqa: E402

NS = uuid.UUID("7c1f0a52-3d0e-4c55-9d5e-1a2b3c4d5e6f")
SKIP = {"weights", "conversation", "known_signal_ids", "previous_requests", "max_emails", "min_seconds", "max_seconds"}
SPECIAL = {  # lists of small records, written one per line
    "glossary": ("Glossary (one per line: term = translation)", "=", ["source", "target"]),
    "limits": ("Limits (one per line: category: amount)", ":", ["category", "per_expense"]),
    "sales_history": ("Past cases (one per line: objection | answer | won, progressed, lost or unknown)", "|", ["objection", "response", "outcome"]),
}
WORDS = {"has": "Checked and present on the profile", "missing": "Checked and missing on the profile", "cvs": "CVs (PDF)", "invoices": "Invoices (CSV)", "expenses": "Expenses (CSV)", "receipts": "Receipts (photos)", "main_cta": "Main call to action", "documents": "Your information (manual, FAQ or policy)", "files": "Or PDF files"}


def label(k):
    return WORDS.get(k) or k.replace("_", " ").capitalize()


def field(k, info):
    """Return the form field and how to turn its value into JSON."""
    t, need, args = info.annotation, info.is_required(), typing.get_args(info.annotation)
    if typing.get_origin(t) in (typing.Union, types.UnionType) and type(None) in args:
        t = next(a for a in args if a is not type(None))
        args = typing.get_args(t)
    if typing.get_origin(t) in (typing.Union, types.UnionType):  # Literal | Literal
        opts = [o for a in args for o in typing.get_args(a)]
        t, args = typing.Literal[tuple(opts)], tuple(opts)
    f, how = {"fieldLabel": label(k)}, "text"
    origin = typing.get_origin(t)
    if need:
        f["requiredField"] = True
    drop = lambda o: {"fieldType": "dropdown", "fieldOptions": {"values": [{"option": str(x)} for x in o]}}
    if k in SPECIAL:
        f.update(fieldLabel=SPECIAL[k][0], fieldType="textarea")
        how = "records"
    elif k == "documents":
        f["fieldType"], how = "textarea", "document"
    elif origin is typing.Literal:
        f.update(drop(args))
        how = "number" if isinstance(args[0], int) else "text"
    elif t is FileInput or args[:1] == (FileInput,):
        f.update(fieldType="file", multipleFiles=t is not FileInput)
        how = "file" if t is FileInput else "files"
    elif origin is list and typing.get_origin(args[0]) is typing.Literal:
        f.update(fieldType="checkbox", fieldOptions={"values": [{"option": o} for o in typing.get_args(args[0])]})
        how = "list"
    elif origin is list:
        f.update(fieldLabel=label(k) + " (one per line)", fieldType="textarea")
        how = "lines"
    elif t is bool:
        f.update(drop(["Yes", "No"]))
        how = "bool"
    elif t is date:
        f["fieldType"], how = "date", "date"
    elif t in (int, Decimal, float):
        how = "number"
        if need:  # n8n turns an empty number into 0, so optional numbers are text fields
            f["fieldType"] = "number"
    elif any(getattr(m, "max_length", 0) and m.max_length > 500 for m in info.metadata):
        f["fieldType"] = "textarea"
    return f, how


BUILD = r"""// Turns the form into the JSON that the agents service expects.
const map = __MAP__;
const item = $input.first(), form = item.json, body = {};
const clean = v => String(v ?? '').trim();
const files = async names => Promise.all(names.map(async n => ({
  filename: item.binary[n].fileName || n,
  content_base64: (await this.helpers.getBinaryDataBuffer(0, n)).toString('base64') })));
for (const m of map) {
  const raw = form[m.label];
  if (m.how === 'file' || m.how === 'files') {
    const base = m.label.replace(/\W/g, '_');
    const names = Object.keys(item.binary || {}).filter(n => n === base || (n.startsWith(base + '_') && /^\d+$/.test(n.slice(base.length + 1))));
    if (names.length) { const f = await files(names); body[m.key] = m.how === 'file' ? f[0] : f; }
    continue;
  }
  if (Array.isArray(raw)) { if (raw.length) body[m.key] = raw; continue; }
  const v = clean(raw);
  if (!v) continue;
  if (m.how === 'number') body[m.key] = Number.isNaN(Number(v.replace(',', '.'))) ? v : Number(v.replace(',', '.'));
  else if (m.how === 'bool') body[m.key] = v === 'Yes';
  else if (m.how === 'date') body[m.key] = v.slice(0, 10);
  else if (m.how === 'lines') body[m.key] = v.split('\n').map(clean).filter(Boolean);
  else if (m.how === 'document') body[m.key] = [{ title: 'Your information', text: v }];
  else if (m.how === 'records') body[m.key] = v.split('\n').map(clean).filter(Boolean).map(l => {
    const parts = l.split(m.sep), out = {};
    m.names.forEach((n, i) => { out[n] = clean(i === m.names.length - 1 ? parts.slice(i).join(m.sep) : parts[i]); });
    return out; });
  else body[m.key] = v;
}
return [{ json: { body } }];"""

PAGE = r"""// Prepares a safe page. Text written by customers can never become code in the browser.
const res = $input.first().json, r = res.body || {};
const safe = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/\]\(\s*(?!https?:)/gi, '] (');
let md;
if (r.report_markdown) {
  const notes = [...(r.human_review?.reasons || []).map(x => `**Check:** ${x}`), ...(r.warnings || [])];
  const cost = r.usage?.estimated_cost_usd == null ? 'unknown' : `${r.usage.estimated_cost_usd} USD`;
  md = (notes.length ? '## Before you use this\n\n' + notes.map(n => `- ${n}`).join('\n') + '\n\n---\n\n' : '') + r.report_markdown + `\n\n---\n\nDraft for a person to review. Estimated cost: ${cost}. Run ${r.run_id}.`;
} else {
  const why = r.error?.message || r.detail || 'The agents service did not answer. Check that it is running and that the address and the key are right.';
  md = '# This did not work\n\n' + (typeof why === 'string' ? why : JSON.stringify(why)) + (r.error?.retryable ? '\n\nYou can try again in a few minutes.' : '');
}
return [{ json: { md: safe(md) } }];"""

CSS = "body{font:16px/1.6 system-ui,sans-serif;max-width:860px;margin:40px auto;padding:0 20px;color:#1c2024}table{border-collapse:collapse;width:100%;display:block;overflow-x:auto}td,th{border:1px solid #d5d9df;padding:8px 10px;text-align:left;vertical-align:top}blockquote{border-left:4px solid #8a94a6;margin:0;padding-left:14px}h1,h2,h3{line-height:1.25;margin:28px 0 10px!important}p,ul,table,blockquote{margin:0 0 14px!important}ul{padding-left:22px!important}hr{margin:22px 0!important}"


def build(a):
    uid = lambda s: str(uuid.uuid5(NS, f"{a.id}-{s}"))
    fields, mapping = [], []
    order = sorted(a.Input.model_fields.items(), key=lambda kv: kv[0] == "language")
    for k, info in order:
        if k in SKIP:
            continue
        f, how = field(k, info)
        fields.append(f)
        m = {"key": k, "label": f["fieldLabel"], "how": how}
        if how == "records":
            m.update(sep=SPECIAL[k][1], names=SPECIAL[k][2])
        mapping.append(m)
    nodes = []

    def add(name, kind, version, params, **extra):
        nodes.append({"parameters": params, "type": f"n8n-nodes-base.{kind}", "typeVersion": version, "position": [len(nodes) * 220, 0], "id": uid(name), "name": name, **extra})

    add("Form", "formTrigger", 2.3, {"formTitle": a.name, "formDescription": a.tagline + ".", "formFields": {"values": fields}, "options": {}}, webhookId=uid("hook"))
    add("Build Request", "code", 2, {"jsCode": BUILD.replace("__MAP__", json.dumps(mapping, ensure_ascii=False))})
    add("Agents Service", "httpRequest", 4.2, {"method": "POST", "url": f"http://agents:8020/v1/agents/{a.id}/run", "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth", "sendHeaders": True,
        "headerParameters": {"parameters": [{"name": "Idempotency-Key", "value": "={{ $workflow.id }}-{{ $execution.id }}"}]}, "sendBody": True, "specifyBody": "json", "jsonBody": "={{ JSON.stringify($json.body) }}",
        "options": {"timeout": 900000, "response": {"response": {"fullResponse": True, "neverError": True, "responseFormat": "json"}}}}, onError="continueRegularOutput")
    add("Prepare Page", "code", 2, {"jsCode": PAGE})
    add("To HTML", "markdown", 1, {"mode": "markdownToHtml", "markdown": "={{ $json.md }}", "destinationKey": "html", "options": {"tables": True, "simpleLineBreaks": False}})
    add("Show Result", "form", 1, {"operation": "completion", "respondWith": "showText", "responseText": f"=<!doctype html><meta charset=\"utf-8\"><title>{a.name}</title><style>{CSS}</style>{{{{ $json.html }}}}"}, webhookId=uid("end"))
    names = [n["name"] for n in nodes]
    return {"name": f"Agent {a.id} - {a.name} (connected)", "nodes": nodes, "pinData": {}, "connections": {x: {"main": [[{"node": y, "type": "main", "index": 0}]]} for x, y in zip(names, names[1:])},
            "active": False, "settings": {"executionOrder": "v1"}, "meta": {"templateCredsSetupCompleted": False}, "tags": []}


if __name__ == "__main__":
    out = ROOT / "n8n" / "connected"
    out.mkdir(parents=True, exist_ok=True)
    for a in AGENTS.values():
        (out / f"Agent {a.id} - {a.name}.json").write_text(json.dumps(build(a), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(AGENTS)} workflows written to {out}")
