#!/usr/bin/env python3
"""discourse api — living summaries of the discussion around a thing.

site-wide annotation/dialectic layer for casuconsulto.click (SPEC.md).
a discourse hangs off a subject on some property (property +
subject_type + subject_id), carries a living summary that revises in
place, an append-only turn-by-turn history in the Steve shape
(numbered beats, attributed angles), and optionally visitor
commentary that is retained raw and private until integrated by hand.
the raw discussion stays in chat; what publishes is the summary.

privacy: discourses are private by default. public reads serve only
visibility=public, redacted at serve time (redact.py), and a private
discourse is invisible to public reads including its existence (404).
seed notes, source references, raw visitor commentary, and full prior
revisions are never served publicly.

endpoints (BASE=/discourse):
  GET  /discourse                       manifest (html/json)
  GET  /discourse/health
  GET  /discourse/manifest.json
  GET  /discourse/index.json|.txt       public discourses, newest first
  GET  /discourse/<id>.json|.txt        one discourse (auth sees private)
  GET  /discourse/<id>/turns.json|.txt  turn history
  GET  /discourse/<id>/fragment.html    embed fragment, no js
  GET  /discourse/by-subject?property=&subject_type=&subject_id=
  GET  /discourse/property/<slug>.json|.txt
  GET  /discourse/pins                  pin queue (auth)
  GET  /discourse/commentary/queue      visitor commentary queue (auth)
  GET  /discourse/<id>/revisions.json   full revisions (auth)
  GET  /discourse/.deploy-token         driver deploy token, if present
  POST /discourse                       create / pin (auth)
  PUT  /discourse/<id>                  revise (auth)
  POST /discourse/<id>/turns            append turn (auth)
  POST /discourse/<id>/publish|unpublish (auth)
  POST /discourse/<id>/aliases          add subject alias (auth)
  POST /discourse/<id>/commentary       visitor submit (public, guarded)
  POST /discourse/commentary/<cid>/status  mark processed (auth)
  POST /discourse/commentary/sweep      group unprocessed commentary into
                                        integration drafts (auth); drafts
                                        change nothing public
  GET  /discourse/commentary/drafts     pending integration drafts (auth)
  GET|PUT /discourse/commentary/drafts/<id>  read / edit a draft (auth)
  POST /discourse/commentary/drafts/<id>/approve  explicit oz approval:
                                        {confirm:true, approved_by:"oz"}
  POST /discourse/commentary/drafts/<id>/decline  explicit decline;
                                        commentary held

env: DISCOURSE_DB, DISCOURSE_PORT (8010), DISCOURSE_WRITE_TOKEN,
DISCOURSE_DEPLOY_TOKEN_FILE, DISCOURSE_COMMENTARY_ENABLED (1),
DISCOURSE_COMMENTARY_RATE (submissions/ip/hour, 5).
stdlib only. the contract is the endpoints; the provider is a detail.
"""

import hashlib
import hmac
import html
import json
import os
import re
import secrets
import sqlite3
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

from redact import redact_obj

BASE = os.environ.get("DISCOURSE_BASE", "/discourse")
CENTRAL = ZoneInfo("America/Chicago")
VERSION = "1.1"

STATUSES = ("pinned", "discussing", "open", "settled", "archived")
TURN_KINDS = ("seed", "position", "pushback", "question", "evidence",
              "distinction", "refinement", "concession", "synthesis",
              "correction", "watch", "visitor")
SECTION_KEYS = ("positions", "pushback", "open_questions", "watch")
COMMENTARY_STATUSES = ("unprocessed", "integrated", "held", "declined")
MAX_COMMENTARY_CHARS = 4000
MAX_BODY_BYTES = 256 * 1024

# crisis-adjacent visitor commentary must surface promptly, not batch.
# this flag is a tripwire for a human, not a diagnosis.
_CRISIS = re.compile(
    r"\b(kill myself|end my life|suicid\w*|want to die|overdose|"
    r"hurt myself|self[- ]harm)\b", re.IGNORECASE)

SCHEMA = """
CREATE TABLE IF NOT EXISTS discourses (
    id TEXT PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    property TEXT NOT NULL,
    subject_type TEXT NOT NULL,
    subject_id TEXT NOT NULL,
    canonical_url TEXT,
    anchor_json TEXT,
    title TEXT,
    status TEXT NOT NULL DEFAULT 'pinned',
    visibility TEXT NOT NULL DEFAULT 'private',
    summary_md TEXT,
    sections_json TEXT,
    participants_json TEXT,
    seed_note TEXT,
    source_ref TEXT,
    commentary_enabled INTEGER NOT NULL DEFAULT 1,
    revision INTEGER NOT NULL DEFAULT 1,
    incorporated_turn_seq INTEGER,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS discourses_subject
    ON discourses(property, subject_type, subject_id);
CREATE INDEX IF NOT EXISTS discourses_status ON discourses(status);
CREATE TABLE IF NOT EXISTS revisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    discourse_id TEXT NOT NULL REFERENCES discourses(id),
    revision INTEGER NOT NULL,
    snapshot_json TEXT NOT NULL,
    incorporated_turn_seq INTEGER,
    created_at TEXT NOT NULL,
    UNIQUE(discourse_id, revision)
);
CREATE TABLE IF NOT EXISTS turns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    discourse_id TEXT NOT NULL REFERENCES discourses(id),
    seq INTEGER NOT NULL,
    at TEXT NOT NULL,
    speaker TEXT NOT NULL,
    kind TEXT NOT NULL,
    beat TEXT,
    text_md TEXT NOT NULL,
    responds_to INTEGER,
    created_at TEXT NOT NULL,
    UNIQUE(discourse_id, seq)
);
CREATE TABLE IF NOT EXISTS subject_aliases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    discourse_id TEXT NOT NULL REFERENCES discourses(id),
    property TEXT NOT NULL,
    subject_type TEXT NOT NULL,
    subject_id TEXT NOT NULL,
    canonical_url TEXT,
    created_at TEXT NOT NULL,
    UNIQUE(property, subject_type, subject_id)
);
CREATE TABLE IF NOT EXISTS visitor_commentary (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    discourse_id TEXT NOT NULL REFERENCES discourses(id),
    handle TEXT,
    contact TEXT,
    text TEXT NOT NULL,
    consent INTEGER NOT NULL,
    consent_text TEXT,
    status TEXT NOT NULL DEFAULT 'unprocessed',
    integrated_revision INTEGER,
    needs_attention INTEGER NOT NULL DEFAULT 0,
    ip_hash TEXT,
    created_at TEXT NOT NULL,
    processed_at TEXT
);
CREATE INDEX IF NOT EXISTS commentary_status
    ON visitor_commentary(status, created_at);
CREATE TABLE IF NOT EXISTS commentary_drafts (
    id TEXT PRIMARY KEY,
    discourse_id TEXT NOT NULL REFERENCES discourses(id),
    commentary_ids_json TEXT NOT NULL,
    base_revision INTEGER NOT NULL,
    proposed_summary_md TEXT,
    proposed_sections_json TEXT,
    proposed_turns_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    created_at TEXT NOT NULL,
    decided_at TEXT,
    decided_by TEXT,
    integrated_revision INTEGER
);
CREATE INDEX IF NOT EXISTS drafts_status
    ON commentary_drafts(status, created_at);
"""

CONSENT_TEXT = (
    "tacitus reads this. it may be integrated into the living summary "
    "with attribution. the raw text is retained privately (database + "
    "side chat) and is not published as-is.")


def now_iso():
    """Current time in oz's timezone, isoformat with offset."""
    return datetime.now(CENTRAL).isoformat()


def db_path():
    env = os.environ.get("DISCOURSE_DB")
    if env:
        return env
    return str(Path(__file__).resolve().parent / "data" / "discourse.db")


def connect(path=None):
    path = path or db_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.commit()
    return conn


def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return s[:80] or "discourse"


def _req_str(payload, key, max_len=500):
    v = payload.get(key)
    if not isinstance(v, str) or not v.strip():
        raise ValueError(f"{key} is required")
    if len(v) > max_len:
        raise ValueError(f"{key} too long (max {max_len})")
    return v.strip()


def _opt_str(payload, key, max_len=20000):
    v = payload.get(key)
    if v is None:
        return None
    if not isinstance(v, str):
        raise ValueError(f"{key} must be a string")
    if len(v) > max_len:
        raise ValueError(f"{key} too long (max {max_len})")
    return v


def _sections(payload):
    v = payload.get("sections")
    if v is None:
        return None
    if not isinstance(v, dict):
        raise ValueError("sections must be an object")
    out = {}
    for k, items in v.items():
        if k not in SECTION_KEYS:
            raise ValueError(f"unknown section {k!r}; allowed: {SECTION_KEYS}")
        if not isinstance(items, list) or not all(
                isinstance(i, str) for i in items):
            raise ValueError(f"sections.{k} must be a list of strings")
        out[k] = items
    return out


def _participants(payload):
    v = payload.get("participants")
    if v is None:
        return ["oz", "tacitus"]
    if not isinstance(v, list) or not all(isinstance(i, str) for i in v):
        raise ValueError("participants must be a list of strings")
    return v


def _anchor(payload):
    v = payload.get("anchor")
    if v is None:
        return None
    if not isinstance(v, dict):
        raise ValueError("anchor must be an object")
    kind = v.get("kind", "subject")
    if kind not in ("subject", "text-span", "track-timestamp",
                    "page-section", "image-region"):
        raise ValueError(f"unknown anchor kind {kind!r}")
    return v


def normalize_create(payload):
    """Validate a create/pin payload; raise ValueError with the reason."""
    if not isinstance(payload, dict) or not payload:
        raise ValueError("nothing to record: empty payload")
    subject = payload.get("subject") or {}
    if not isinstance(subject, dict):
        raise ValueError("subject must be an object")
    merged = dict(subject)
    for k in ("property", "subject_type", "subject_id", "canonical_url"):
        if k in payload:
            merged[k] = payload[k]
    status = payload.get("status", "pinned")
    if status not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}")
    visibility = payload.get("visibility", "private")
    if visibility != "private":
        raise ValueError("discourses are created private; publish is an "
                         "explicit act (POST /<id>/publish)")
    title = _opt_str(payload, "title", 300)
    return {
        "property": _req_str(merged, "property", 100),
        "subject_type": _req_str(merged, "subject_type", 100),
        "subject_id": str(_req_str(
            {**merged, "subject_id": str(merged.get("subject_id", ""))},
            "subject_id", 200)),
        "canonical_url": _opt_str(merged, "canonical_url", 1000),
        "anchor": _anchor(payload),
        "title": title,
        "slug": slugify(payload.get("slug") or title or
                        f"{merged.get('property')}-{merged.get('subject_id')}"),
        "status": status,
        "summary_md": _opt_str(payload, "summary_md"),
        "sections": _sections(payload),
        "participants": _participants(payload),
        "seed_note": _opt_str(payload, "seed_note", 4000),
        "source_ref": _opt_str(payload, "source_ref", 1000),
        "commentary_enabled": bool(payload.get("commentary_enabled", True)),
        "turns": payload.get("turns") or [],
    }


def normalize_turn(payload):
    if not isinstance(payload, dict):
        raise ValueError("turn must be an object")
    kind = payload.get("kind", "position")
    if kind not in TURN_KINDS:
        raise ValueError(f"kind must be one of {TURN_KINDS}")
    responds = payload.get("responds_to")
    if responds is not None and (isinstance(responds, bool)
                                 or not isinstance(responds, int)):
        raise ValueError("responds_to must be an integer turn seq")
    return {
        "speaker": _req_str(payload, "speaker", 100),
        "kind": kind,
        "beat": _opt_str(payload, "beat", 300),
        "text_md": _req_str(payload, "text_md", 20000),
        "responds_to": responds,
        "at": _opt_str(payload, "at", 64) or now_iso(),
    }


def row_to_discourse(row, conn, authed=False):
    """Public (or authenticated) shape of one discourse row."""
    out = {
        "id": row["id"],
        "slug": row["slug"],
        "subject": {
            "property": row["property"],
            "subject_type": row["subject_type"],
            "subject_id": row["subject_id"],
            "canonical_url": row["canonical_url"],
        },
        "anchor": json.loads(row["anchor_json"]) if row["anchor_json"] else None,
        "title": row["title"],
        "status": row["status"],
        "visibility": row["visibility"],
        "summary_md": row["summary_md"],
        "sections": (json.loads(row["sections_json"])
                     if row["sections_json"] else None),
        "participants": (json.loads(row["participants_json"])
                         if row["participants_json"] else []),
        "commentary_enabled": bool(row["commentary_enabled"]),
        "revision": row["revision"],
        "incorporated_turn_seq": row["incorporated_turn_seq"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "turns_url": f"{BASE}/{row['id']}/turns.json",
        "fragment_url": f"{BASE}/{row['id']}/fragment.html",
    }
    revs = conn.execute(
        "SELECT revision, incorporated_turn_seq, created_at FROM revisions"
        " WHERE discourse_id=? ORDER BY revision", (row["id"],)).fetchall()
    out["revisions"] = [dict(r) for r in revs]
    if authed:
        out["seed_note"] = row["seed_note"]
        out["source_ref"] = row["source_ref"]
        return out
    return redact_obj(out)


def turns_of(conn, discourse_id, authed=False):
    rows = conn.execute(
        "SELECT seq, at, speaker, kind, beat, text_md, responds_to"
        " FROM turns WHERE discourse_id=? ORDER BY seq",
        (discourse_id,)).fetchall()
    turns = [dict(r) for r in rows]
    return turns if authed else redact_obj(turns)


def snapshot(row):
    return {k: row[k] for k in row.keys()
            if k not in ("seed_note", "source_ref")}


def insert_revision(conn, row):
    conn.execute(
        "INSERT OR REPLACE INTO revisions"
        " (discourse_id, revision, snapshot_json, incorporated_turn_seq,"
        "  created_at) VALUES (?,?,?,?,?)",
        (row["id"], row["revision"], json.dumps(snapshot(row)),
         row["incorporated_turn_seq"], now_iso()))


def append_turn(conn, discourse_id, turn):
    if turn["responds_to"] is not None:
        hit = conn.execute(
            "SELECT 1 FROM turns WHERE discourse_id=? AND seq=?",
            (discourse_id, turn["responds_to"])).fetchone()
        if not hit:
            raise ValueError(
                f"responds_to {turn['responds_to']} is not a turn here")
    seq = conn.execute(
        "SELECT COALESCE(MAX(seq),0)+1 AS n FROM turns WHERE discourse_id=?",
        (discourse_id,)).fetchone()["n"]
    conn.execute(
        "INSERT INTO turns (discourse_id, seq, at, speaker, kind, beat,"
        " text_md, responds_to, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (discourse_id, seq, turn["at"], turn["speaker"], turn["kind"],
         turn["beat"], turn["text_md"], turn["responds_to"], now_iso()))
    return seq


def get_row(conn, discourse_id):
    return conn.execute("SELECT * FROM discourses WHERE id=?",
                        (discourse_id,)).fetchone()


def find_by_subject(conn, prop, stype, sid):
    rows = conn.execute(
        "SELECT * FROM discourses WHERE property=? AND subject_type=?"
        " AND subject_id=? ORDER BY created_at", (prop, stype, sid)).fetchall()
    if rows:
        return rows
    return conn.execute(
        "SELECT d.* FROM subject_aliases a JOIN discourses d"
        " ON d.id=a.discourse_id WHERE a.property=? AND a.subject_type=?"
        " AND a.subject_id=? ORDER BY d.created_at",
        (prop, stype, sid)).fetchall()


def discourse_txt(d, turns=None):
    lines = [f"discourse {d['id']} — {d.get('title') or d['slug']}",
             f"subject: {d['subject']['property']}/"
             f"{d['subject']['subject_type']}/{d['subject']['subject_id']}",
             f"status: {d['status']}  visibility: {d['visibility']}  "
             f"revision: {d['revision']}  updated: {d['updated_at']}", ""]
    if d.get("summary_md"):
        lines += [d["summary_md"], ""]
    for key in SECTION_KEYS:
        items = (d.get("sections") or {}).get(key)
        if items:
            lines.append(key.replace("_", " ") + ":")
            lines += [f"  - {i}" for i in items] + [""]
    if turns:
        lines.append("turn history:")
        beat = None
        for t in turns:
            if t.get("beat") and t["beat"] != beat:
                beat = t["beat"]
                lines.append(f"  [{beat}]")
            lines.append(f"  {t['seq']}. {t['speaker']} ({t['kind']}): "
                         f"{t['text_md']}")
    return "\n".join(lines).rstrip() + "\n"


def turns_txt(d, turns):
    return discourse_txt({**d, "summary_md": None, "sections": None}, turns)


def _md_html(text):
    """Minimal safe markdown: paragraphs, bold, italic. no raw html."""
    if not text:
        return ""
    paras = []
    for para in re.split(r"\n\s*\n", text.strip()):
        p = html.escape(para.strip()).replace("\n", "<br>")
        p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
        p = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", r"<em>\1</em>", p)
        paras.append(f"<p>{p}</p>")
    return "\n".join(paras)


def fragment_html(d, turns):
    """Embed fragment: theme-variable aware, no javascript required."""
    title = html.escape(d.get("title") or d["slug"])
    parts = [
        '<section class="discourse" style="color:var(--discourse-text,'
        'var(--text,inherit));background:var(--discourse-bg,'
        'var(--bg,transparent));border:1px solid var(--discourse-border,'
        'var(--border,currentColor));border-radius:8px;padding:1rem;'
        'max-width:100%;box-sizing:border-box">',
        f'<h3 style="margin:0 0 .5rem">discourse — {title}</h3>',
        f'<p style="opacity:.75;margin:0 0 .75rem"><small>{d["status"]} · '
        f'revision {d["revision"]} · updated {html.escape(d["updated_at"])}'
        f'</small></p>',
        _md_html(d.get("summary_md")),
    ]
    for key in SECTION_KEYS:
        items = (d.get("sections") or {}).get(key)
        if items:
            parts.append(f"<h4>{key.replace('_', ' ')}</h4><ul>")
            parts += [f"<li>{html.escape(i)}</li>" for i in items]
            parts.append("</ul>")
    if turns:
        parts.append("<details><summary>turn-by-turn history "
                     f"({len(turns)} turns)</summary>")
        beat = None
        for t in turns:
            if t.get("beat") and t["beat"] != beat:
                beat = t["beat"]
                parts.append(f"<h4>{html.escape(beat)}</h4>")
            parts.append(
                f"<p><strong>{t['seq']}. {html.escape(t['speaker'])}</strong> "
                f"<em>({html.escape(t['kind'])})</em></p>"
                + _md_html(t["text_md"]))
        parts.append("</details>")
    parts.append(
        f'<p><small><a href="{BASE}/{d["id"]}.json">json</a> · '
        f'<a href="{BASE}/{d["id"]}.txt">txt</a> · '
        f'<a href="{BASE}/{d["id"]}/turns.json">turns json</a> · '
        f'<a href="{BASE}/{d["id"]}/turns.txt">turns txt</a></small></p>')
    if d.get("commentary_enabled") and d["visibility"] == "public":
        parts.append(
            f'<form method="post" action="{BASE}/{d["id"]}/commentary">'
            f"<p><small>{html.escape(CONSENT_TEXT)}</small></p>"
            '<label>handle (optional) <input name="handle" maxlength="100">'
            '</label><br>'
            '<label>contact (optional) <input name="contact" maxlength="200">'
            '</label><br>'
            f'<textarea name="text" required maxlength="{MAX_COMMENTARY_CHARS}"'
            ' rows="4" style="width:100%;box-sizing:border-box"></textarea><br>'
            '<label><input type="checkbox" name="consent" value="true"'
            ' required> i understand</label> '
            '<input name="website" tabindex="-1" autocomplete="off"'
            ' style="display:none">'
            '<button type="submit">leave commentary</button></form>')
    parts.append("</section>")
    return "\n".join(parts)



# -- visitor commentary sweep drafts (SPEC section 8, F4) --------------
# a draft is a proposed integration, never a publication: sweep stores
# it, tacitus may edit it, and only an explicit oz approval action
# lands it as a revision + visitor turns. crisis-flagged
# (needs_attention) commentary bypasses drafting entirely and surfaces
# separately for a human.

DRAFT_STATUSES = ("draft", "approved", "declined")


def draft_to_dict(conn, row):
    ids = json.loads(row["commentary_ids_json"])
    commentary = []
    for cid in ids:
        c = conn.execute("SELECT * FROM visitor_commentary WHERE id=?",
                         (cid,)).fetchone()
        if c:
            commentary.append(dict(c))
    discourse = get_row(conn, row["discourse_id"])
    return {
        "id": row["id"],
        "discourse_id": row["discourse_id"],
        "discourse_title": discourse["title"] if discourse else None,
        "discourse_slug": discourse["slug"] if discourse else None,
        "commentary_ids": ids,
        "commentary": commentary,
        "base_revision": row["base_revision"],
        "proposed_summary_md": row["proposed_summary_md"],
        "proposed_sections": (json.loads(row["proposed_sections_json"])
                              if row["proposed_sections_json"] else None),
        "proposed_turns": json.loads(row["proposed_turns_json"]),
        "status": row["status"],
        "created_at": row["created_at"],
        "decided_at": row["decided_at"],
        "decided_by": row["decided_by"],
        "integrated_revision": row["integrated_revision"],
    }


def get_draft(conn, draft_id):
    return conn.execute("SELECT * FROM commentary_drafts WHERE id=?",
                        (draft_id,)).fetchone()


def sweep_commentary(conn, discourse_id=None, limit=100):
    """Group unprocessed commentary into per-discourse drafts.

    needs_attention rows are excluded from drafting and returned
    separately (crisis bypass). commentary already referenced by a
    pending draft is skipped, so re-sweeping is idempotent. nothing
    public changes here: summary, turns, visibility, and commentary
    status are untouched until an explicit approval.
    """
    rows = conn.execute(
        "SELECT * FROM visitor_commentary WHERE status='unprocessed'"
        " ORDER BY needs_attention DESC, created_at, id").fetchall()
    if discourse_id:
        rows = [r for r in rows if r["discourse_id"] == discourse_id]
    needs_attention = [dict(r) for r in rows if r["needs_attention"]]
    pending_ids = set()
    for d in conn.execute(
            "SELECT commentary_ids_json FROM commentary_drafts"
            " WHERE status='draft'").fetchall():
        pending_ids.update(json.loads(d["commentary_ids_json"]))
    ordinary = [r for r in rows if not r["needs_attention"]]
    skipped = [r for r in ordinary if r["id"] in pending_ids]
    fresh = [r for r in ordinary if r["id"] not in pending_ids][:limit]
    groups = {}
    for r in fresh:
        groups.setdefault(r["discourse_id"], []).append(r)
    drafts = []
    for did, items in groups.items():
        discourse = get_row(conn, did)
        if discourse is None:
            continue
        lines = []
        turns = []
        for c in items:
            speaker = c["handle"] or "a visitor"
            lines.append(f"- {speaker}: {c['text']}")
            turns.append({"speaker": speaker, "kind": "visitor",
                          "beat": "visitor commentary",
                          "text_md": c["text"], "responds_to": None})
        base = (discourse["summary_md"] or "").rstrip()
        proposed = (base + "\n\n" if base else "") + \
            "visitor commentary integrated:\n" + "\n".join(lines)
        draft_id = "drf_" + secrets.token_hex(6)
        conn.execute(
            "INSERT INTO commentary_drafts (id, discourse_id,"
            " commentary_ids_json, base_revision, proposed_summary_md,"
            " proposed_sections_json, proposed_turns_json, status,"
            " created_at) VALUES (?,?,?,?,?,?,?,'draft',?)",
            (draft_id, did, json.dumps([c["id"] for c in items]),
             discourse["revision"], proposed,
             discourse["sections_json"], json.dumps(turns), now_iso()))
        drafts.append(draft_to_dict(conn, get_draft(conn, draft_id)))
    conn.commit()
    return {
        "drafts": drafts,
        "needs_attention": needs_attention,
        "counts": {
            "unprocessed": len(rows),
            "drafted_commentary": sum(len(d["commentary_ids"])
                                      for d in drafts),
            "skipped_in_pending_draft": len(skipped),
            "needs_attention": len(needs_attention),
        },
        "confirmation": (
            f"sweep drafted {len(drafts)} integration draft(s); "
            "nothing published — oz approval required"
            + (f"; {len(needs_attention)} needs-attention item(s) "
               "surfaced for a human, not drafted"
               if needs_attention else "")),
    }


# in-memory visitor rate limit: {(ip_hash, discourse_id): [timestamps]}
_RATE = {}


def rate_ok(ip_hash, discourse_id):
    limit = int(os.environ.get("DISCOURSE_COMMENTARY_RATE", "5"))
    now = time.time()
    key = (ip_hash, discourse_id)
    hits = [t for t in _RATE.get(key, []) if now - t < 3600]
    if len(hits) >= limit:
        _RATE[key] = hits
        return False
    hits.append(now)
    _RATE[key] = hits
    return True


class Handler(BaseHTTPRequestHandler):
    server_version = "discourse-api/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        import sys
        sys.stderr.write("%s %s\n" % (self.command, self.path))

    # -- plumbing ------------------------------------------------------
    def _send(self, code, body, content_type, cache=False):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        if cache:
            self.send_header(
                "Cache-Control",
                "public, max-age=60, s-maxage=300, "
                "stale-while-revalidate=600")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _json(self, code, obj, cache=False):
        self._send(code, json.dumps(obj, ensure_ascii=False, indent=1),
                   "application/json; charset=utf-8", cache=cache)

    def _err(self, code, msg):
        self._json(code, {"error": msg, "manifest": f"{BASE}/manifest.json"})

    def _authed(self):
        """True/False, or None when writes are not configured."""
        token = os.environ.get("DISCOURSE_WRITE_TOKEN", "")
        if not token:
            return None
        auth = self.headers.get("Authorization", "")
        supplied = auth[7:] if auth.startswith("Bearer ") else ""
        return bool(supplied) and hmac.compare_digest(supplied, token)

    def _require_auth(self):
        authed = self._authed()
        if authed is None:
            self._err(503, "writes not configured")
            return False
        if not authed:
            self._err(401, "bearer token required")
            return False
        return True

    def _read_auth(self):
        """For reads: True if valid token, False if none, error if bad."""
        if not self.headers.get("Authorization"):
            return False
        if self._authed():
            return True
        self._err(401, "bearer token required")
        return None

    def _body(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length > MAX_BODY_BYTES:
            raise ValueError("body too large")
        raw = self.rfile.read(length) if length else b""
        ctype = self.headers.get("Content-Type", "")
        if "application/x-www-form-urlencoded" in ctype:
            form = parse_qs(raw.decode("utf-8", "replace"))
            return {k: v[0] for k, v in form.items()}
        return json.loads(raw or b"{}")

    def _visible_row(self, conn, discourse_id, authed):
        row = get_row(conn, discourse_id)
        if row is None:
            return None
        if not authed and row["visibility"] != "public":
            return None  # private: invisible, including existence
        return row

    def do_HEAD(self):
        path = urlparse(self.path).path.rstrip("/") or "/"
        code = 200 if path.startswith(BASE) else 404
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", "0")
        self.end_headers()

    # -- reads ---------------------------------------------------------
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        qs = parse_qs(parsed.query)
        authed = self._read_auth()
        if authed is None:
            return
        conn = connect()
        try:
            self._get(conn, path, qs, authed)
        finally:
            conn.close()

    def _manifest(self, conn, authed):
        if authed:
            counts = dict(conn.execute(
                "SELECT status, COUNT(*) c FROM discourses"
                " GROUP BY status").fetchall())
            total = sum(counts.values())
        else:
            total = conn.execute(
                "SELECT COUNT(*) c FROM discourses"
                " WHERE visibility='public'").fetchone()["c"]
            counts = {"public": total}
        return {
            "service": "discourse",
            "version": VERSION,
            "description": "living summaries of the discussion around a "
                           "thing, attachable to any property on "
                           "casuconsulto.click. raw discussion stays in "
                           "chat; what publishes is the summary.",
            "discourses": total,
            "counts": counts,
            "statuses": list(STATUSES),
            "turn_kinds": list(TURN_KINDS),
            "endpoints": {
                "index_json": f"{BASE}/index.json",
                "index_txt": f"{BASE}/index.txt",
                "by_subject": f"{BASE}/by-subject?property=&subject_type="
                              "&subject_id=",
                "property": f"{BASE}/property/<slug>.json",
                "one_json": f"{BASE}/<id>.json",
                "one_txt": f"{BASE}/<id>.txt",
                "turns_json": f"{BASE}/<id>/turns.json",
                "turns_txt": f"{BASE}/<id>/turns.txt",
                "fragment": f"{BASE}/<id>/fragment.html",
                "pins": f"{BASE}/pins (auth)",
                "commentary_queue": f"{BASE}/commentary/queue (auth)",
                "commentary_sweep": f"{BASE}/commentary/sweep (auth, POST)",
                "commentary_drafts": f"{BASE}/commentary/drafts (auth)",
                "health": f"{BASE}/health",
            },
        }

    def _get(self, conn, path, qs, authed):
        if path == f"{BASE}/.deploy-token":
            token_file = os.environ.get("DISCOURSE_DEPLOY_TOKEN_FILE") or str(
                Path(__file__).resolve().parent / ".deploy-token")
            p = Path(token_file)
            if p.is_file():
                return self._send(200, p.read_text().strip() + "\n",
                                  "text/plain; charset=utf-8")
            return self._err(404, "no deploy token")
        if path == f"{BASE}/health":
            n = conn.execute(
                "SELECT COUNT(*) c FROM discourses"
                " WHERE visibility='public'").fetchone()["c"]
            return self._json(200, {"ok": True, "service": "discourse",
                                    "public_discourses": n})
        if path in (BASE, f"{BASE}/manifest.json"):
            manifest = self._manifest(conn, authed)
            wants_html = ("text/html" in self.headers.get("Accept", "")
                          and path == BASE
                          and qs.get("format", [""])[0] != "json")
            if wants_html:
                links = "\n".join(
                    f'<li><a href="{html.escape(v.split(" ")[0])}">'
                    f"{html.escape(k)}</a></li>"
                    for k, v in manifest["endpoints"].items())
                page = (
                    "<!doctype html><html><head><meta charset=utf-8>"
                    "<title>discourse</title>"
                    f'<link rel="alternate" type="application/json" '
                    f'href="{BASE}/manifest.json">'
                    f'<link rel="alternate" type="text/plain" '
                    f'href="{BASE}/index.txt"></head><body>'
                    "<h1>discourse</h1>"
                    f"<p>{html.escape(manifest['description'])}</p>"
                    f"<p>{manifest['discourses']} discourses</p>"
                    f"<ul>{links}</ul></body></html>")
                return self._send(200, page,
                                  "text/html; charset=utf-8", cache=True)
            return self._json(200, manifest, cache=not authed)
        if path in (f"{BASE}/index.json", f"{BASE}/index.txt"):
            rows = conn.execute(
                "SELECT * FROM discourses WHERE visibility='public'"
                " ORDER BY updated_at DESC").fetchall()
            items = [row_to_discourse(r, conn) for r in rows]
            if path.endswith(".txt"):
                body = "\n".join(discourse_txt(d) for d in items) or \
                    "no public discourses yet.\n"
                return self._send(200, body, "text/plain; charset=utf-8",
                                  cache=True)
            return self._json(200, {"discourses": items}, cache=True)
        if path == f"{BASE}/pins":
            if not authed:
                return self._err(401, "bearer token required")
            rows = conn.execute(
                "SELECT * FROM discourses WHERE status='pinned'"
                " ORDER BY created_at").fetchall()
            return self._json(200, {"pins": [row_to_discourse(r, conn, True)
                                             for r in rows]})
        if path == f"{BASE}/commentary/queue":
            if not authed:
                return self._err(401, "bearer token required")
            status = qs.get("status", ["unprocessed"])[0]
            rows = conn.execute(
                "SELECT * FROM visitor_commentary WHERE status=?"
                " ORDER BY needs_attention DESC, created_at",
                (status,)).fetchall()
            return self._json(200, {"commentary": [dict(r) for r in rows]})
        if path == f"{BASE}/commentary/drafts":
            if not authed:
                return self._err(401, "bearer token required")
            status = qs.get("status", ["draft"])[0]
            if status not in DRAFT_STATUSES:
                return self._err(400, f"status must be one of {DRAFT_STATUSES}")
            rows = conn.execute(
                "SELECT * FROM commentary_drafts WHERE status=?"
                " ORDER BY created_at", (status,)).fetchall()
            return self._json(200, {"drafts": [draft_to_dict(conn, r)
                                               for r in rows]})
        m = re.fullmatch(rf"{BASE}/commentary/drafts/(drf_[a-z0-9]+)", path)
        if m:
            if not authed:
                return self._err(401, "bearer token required")
            row = get_draft(conn, m.group(1))
            if row is None:
                return self._err(404, "no such draft")
            return self._json(200, {"draft": draft_to_dict(conn, row)})
        if path == f"{BASE}/by-subject":
            try:
                prop = qs["property"][0]
                stype = qs["subject_type"][0]
                sid = qs["subject_id"][0]
            except (KeyError, IndexError):
                return self._err(
                    400, "property, subject_type, subject_id required")
            rows = [r for r in find_by_subject(conn, prop, stype, sid)
                    if authed or r["visibility"] == "public"]
            if not rows:
                return self._err(404, "no discourse for that subject")
            return self._json(
                200, {"discourses": [row_to_discourse(r, conn, authed)
                                     for r in rows]},
                cache=not authed)
        m = re.fullmatch(rf"{BASE}/property/([a-z0-9][a-z0-9_-]*)\.(json|txt)",
                         path)
        if m:
            slug, fmt = m.groups()
            rows = conn.execute(
                "SELECT * FROM discourses WHERE property=?"
                " AND visibility='public' ORDER BY updated_at DESC",
                (slug,)).fetchall()
            items = [row_to_discourse(r, conn) for r in rows]
            if fmt == "txt":
                body = "\n".join(discourse_txt(d) for d in items) or \
                    f"no public discourses for {slug} yet.\n"
                return self._send(200, body, "text/plain; charset=utf-8",
                                  cache=True)
            return self._json(200, {"property": slug, "discourses": items},
                              cache=True)
        m = re.fullmatch(rf"{BASE}/(dsc_[a-z0-9]+)(?:\.(json|txt))?", path)
        if m:
            row = self._visible_row(conn, m.group(1), authed)
            if row is None:
                return self._err(404, "no such discourse")
            d = row_to_discourse(row, conn, authed)
            if m.group(2) == "txt":
                return self._send(
                    200, discourse_txt(d, turns_of(conn, row["id"], authed)),
                    "text/plain; charset=utf-8", cache=not authed)
            return self._json(200, d, cache=not authed)
        m = re.fullmatch(rf"{BASE}/(dsc_[a-z0-9]+)/turns\.(json|txt)", path)
        if m:
            row = self._visible_row(conn, m.group(1), authed)
            if row is None:
                return self._err(404, "no such discourse")
            d = row_to_discourse(row, conn, authed)
            turns = turns_of(conn, row["id"], authed)
            if m.group(2) == "txt":
                return self._send(200, turns_txt(d, turns),
                                  "text/plain; charset=utf-8",
                                  cache=not authed)
            return self._json(200, {"discourse": row["id"], "turns": turns},
                              cache=not authed)
        m = re.fullmatch(rf"{BASE}/(dsc_[a-z0-9]+)/fragment\.html", path)
        if m:
            row = self._visible_row(conn, m.group(1), authed)
            if row is None:
                return self._err(404, "no such discourse")
            d = row_to_discourse(row, conn, authed)
            return self._send(
                200, fragment_html(d, turns_of(conn, row["id"], authed)),
                "text/html; charset=utf-8", cache=not authed)
        m = re.fullmatch(rf"{BASE}/(dsc_[a-z0-9]+)/revisions\.json", path)
        if m:
            if not authed:
                return self._err(401, "bearer token required")
            row = get_row(conn, m.group(1))
            if row is None:
                return self._err(404, "no such discourse")
            revs = conn.execute(
                "SELECT revision, snapshot_json, incorporated_turn_seq,"
                " created_at FROM revisions WHERE discourse_id=?"
                " ORDER BY revision", (row["id"],)).fetchall()
            return self._json(200, {"discourse": row["id"], "revisions": [
                {"revision": r["revision"],
                 "incorporated_turn_seq": r["incorporated_turn_seq"],
                 "created_at": r["created_at"],
                 "snapshot": json.loads(r["snapshot_json"])}
                for r in revs]})
        return self._err(404, "no such route")

    # -- writes --------------------------------------------------------
    def do_POST(self):
        self._write("POST")

    def do_PUT(self):
        self._write("PUT")

    def _write(self, method):
        path = urlparse(self.path).path.rstrip("/") or "/"
        m = re.fullmatch(rf"{BASE}/(dsc_[a-z0-9]+)/commentary", path)
        if method == "POST" and m:
            return self._commentary_submit(m.group(1))
        if not self._require_auth():
            return
        try:
            payload = self._body()
        except (ValueError, json.JSONDecodeError) as exc:
            return self._err(400, str(exc))
        conn = connect()
        try:
            self._write_inner(conn, method, path, payload)
        except ValueError as exc:
            conn.rollback()
            self._err(400, str(exc))
        finally:
            conn.close()

    def _write_inner(self, conn, method, path, payload):
        if method == "POST" and path == BASE:
            return self._create(conn, payload)
        m = re.fullmatch(rf"{BASE}/(dsc_[a-z0-9]+)", path)
        if method == "PUT" and m:
            return self._revise(conn, m.group(1), payload)
        m = re.fullmatch(rf"{BASE}/(dsc_[a-z0-9]+)/turns", path)
        if method == "POST" and m:
            row = get_row(conn, m.group(1))
            if row is None:
                return self._err(404, "no such discourse")
            seq = append_turn(conn, row["id"], normalize_turn(payload))
            conn.execute("UPDATE discourses SET updated_at=? WHERE id=?",
                         (now_iso(), row["id"]))
            conn.commit()
            return self._json(201, {
                "recorded": turns_of(conn, row["id"], True)[-1],
                "confirmation": f"turn {seq} recorded on {row['id']}"})
        m = re.fullmatch(rf"{BASE}/(dsc_[a-z0-9]+)/(publish|unpublish)", path)
        if method == "POST" and m:
            row = get_row(conn, m.group(1))
            if row is None:
                return self._err(404, "no such discourse")
            vis = "public" if m.group(2) == "publish" else "private"
            conn.execute(
                "UPDATE discourses SET visibility=?, updated_at=? WHERE id=?",
                (vis, now_iso(), row["id"]))
            conn.commit()
            d = row_to_discourse(get_row(conn, row["id"]), conn, True)
            return self._json(200, {"recorded": d,
                                    "confirmation": f"{row['id']} is {vis}"})
        m = re.fullmatch(rf"{BASE}/(dsc_[a-z0-9]+)/aliases", path)
        if method == "POST" and m:
            row = get_row(conn, m.group(1))
            if row is None:
                return self._err(404, "no such discourse")
            conn.execute(
                "INSERT OR REPLACE INTO subject_aliases (discourse_id,"
                " property, subject_type, subject_id, canonical_url,"
                " created_at) VALUES (?,?,?,?,?,?)",
                (row["id"], _req_str(payload, "property", 100),
                 _req_str(payload, "subject_type", 100),
                 str(payload.get("subject_id") or ""),
                 _opt_str(payload, "canonical_url", 1000), now_iso()))
            conn.commit()
            return self._json(201, {"confirmation": "alias recorded"})
        if method == "POST" and path == f"{BASE}/commentary/sweep":
            limit = payload.get("limit", 100)
            if isinstance(limit, bool) or not isinstance(limit, int) \
                    or not 1 <= limit <= 500:
                raise ValueError("limit must be an integer 1..500")
            return self._json(200, sweep_commentary(
                conn, payload.get("discourse_id"), limit))
        m = re.fullmatch(rf"{BASE}/commentary/drafts/(drf_[a-z0-9]+)", path)
        if method == "PUT" and m:
            return self._edit_draft(conn, m.group(1), payload)
        m = re.fullmatch(
            rf"{BASE}/commentary/drafts/(drf_[a-z0-9]+)/(approve|decline)",
            path)
        if method == "POST" and m:
            return self._decide_draft(conn, m.group(1), m.group(2), payload)
        m = re.fullmatch(rf"{BASE}/commentary/(\d+)/status", path)
        if method == "POST" and m:
            status = payload.get("status")
            if status not in COMMENTARY_STATUSES:
                raise ValueError(f"status must be one of {COMMENTARY_STATUSES}")
            cur = conn.execute(
                "UPDATE visitor_commentary SET status=?,"
                " integrated_revision=?, processed_at=? WHERE id=?",
                (status, payload.get("integrated_revision"), now_iso(),
                 int(m.group(1))))
            if cur.rowcount == 0:
                return self._err(404, "no such commentary")
            conn.commit()
            return self._json(200, {"confirmation":
                                    f"commentary {m.group(1)} {status}"})
        return self._err(404, "no such route")

    def _edit_draft(self, conn, draft_id, payload):
        row = get_draft(conn, draft_id)
        if row is None:
            return self._err(404, "no such draft")
        if row["status"] != "draft":
            return self._err(409, f"draft already {row['status']}")
        updates = {}
        if "proposed_summary_md" in payload:
            updates["proposed_summary_md"] = _opt_str(
                payload, "proposed_summary_md", 40000)
        if "proposed_sections" in payload:
            sections = _sections({"sections": payload["proposed_sections"]})
            updates["proposed_sections_json"] = \
                json.dumps(sections) if sections else None
        if "proposed_turns" in payload:
            raw = payload["proposed_turns"]
            if not isinstance(raw, list) or not raw:
                raise ValueError("proposed_turns must be a non-empty list")
            turns = []
            for item in raw:
                turn = normalize_turn(item)
                if turn["kind"] != "visitor":
                    raise ValueError("draft turns are visitor turns")
                turns.append({k: turn[k] for k in
                              ("speaker", "kind", "beat", "text_md",
                               "responds_to")})
            updates["proposed_turns_json"] = json.dumps(turns)
        if not updates:
            raise ValueError("nothing to edit")
        sets = ", ".join(f"{k}=?" for k in updates)
        conn.execute(f"UPDATE commentary_drafts SET {sets} WHERE id=?",
                     (*updates.values(), draft_id))
        conn.commit()
        return self._json(200, {
            "draft": draft_to_dict(conn, get_draft(conn, draft_id)),
            "confirmation": f"draft {draft_id} edited; still unpublished, "
                            "oz approval required"})

    def _decide_draft(self, conn, draft_id, action, payload):
        # explicit approval action: the bearer token alone is tacitus;
        # landing a draft requires a named confirmer (oz), recorded.
        confirmer = payload.get("approved_by") or payload.get("decided_by")
        if payload.get("confirm") is not True or not confirmer:
            return self._err(
                400, "explicit approval required: "
                     '{"confirm": true, "approved_by": "oz"}')
        row = get_draft(conn, draft_id)
        if row is None:
            return self._err(404, "no such draft")
        if row["status"] != "draft":
            return self._err(409, f"draft already {row['status']}")
        discourse = get_row(conn, row["discourse_id"])
        if discourse is None:
            return self._err(404, "no such discourse")
        ids = json.loads(row["commentary_ids_json"])
        ts = now_iso()
        if action == "decline":
            for cid in ids:
                conn.execute(
                    "UPDATE visitor_commentary SET status='held',"
                    " processed_at=? WHERE id=? AND status='unprocessed'",
                    (ts, cid))
            conn.execute(
                "UPDATE commentary_drafts SET status='declined',"
                " decided_at=?, decided_by=? WHERE id=?",
                (ts, confirmer, draft_id))
            conn.commit()
            return self._json(200, {
                "draft": draft_to_dict(conn, get_draft(conn, draft_id)),
                "confirmation": f"draft {draft_id} declined by "
                                f"{confirmer}; commentary held, "
                                "nothing published"})
        if discourse["revision"] != row["base_revision"] \
                and payload.get("force") is not True:
            return self._err(
                409, f"stale draft: base revision {row['base_revision']}, "
                     f"discourse now at {discourse['revision']}; "
                     "re-sweep, edit, or approve with force")
        last_seq = discourse["incorporated_turn_seq"]
        participants = json.loads(discourse["participants_json"] or "[]")
        for turn in json.loads(row["proposed_turns_json"]):
            last_seq = append_turn(conn, discourse["id"], {
                **turn, "at": ts})
            if turn["speaker"] not in participants:
                participants.append(turn["speaker"])
        new_revision = discourse["revision"] + 1
        conn.execute(
            "UPDATE discourses SET summary_md=?, sections_json=?,"
            " participants_json=?, revision=?, incorporated_turn_seq=?,"
            " updated_at=? WHERE id=?",
            (row["proposed_summary_md"], row["proposed_sections_json"],
             json.dumps(participants), new_revision, last_seq, ts,
             discourse["id"]))
        insert_revision(conn, get_row(conn, discourse["id"]))
        for cid in ids:
            conn.execute(
                "UPDATE visitor_commentary SET status='integrated',"
                " integrated_revision=?, processed_at=? WHERE id=?",
                (new_revision, ts, cid))
        conn.execute(
            "UPDATE commentary_drafts SET status='approved', decided_at=?,"
            " decided_by=?, integrated_revision=? WHERE id=?",
            (ts, confirmer, new_revision, draft_id))
        conn.commit()
        return self._json(200, {
            "draft": draft_to_dict(conn, get_draft(conn, draft_id)),
            "recorded": row_to_discourse(
                get_row(conn, discourse["id"]), conn, True),
            "confirmation": f"draft {draft_id} approved by {confirmer}; "
                            f"{discourse['id']} at revision {new_revision} "
                            "(visibility unchanged)"})

    def _create(self, conn, payload):
        data = normalize_create(payload)
        existing = find_by_subject(conn, data["property"],
                                   data["subject_type"], data["subject_id"])
        # one canonical discourse per subject: a second one is a distinct
        # topic and must say so with an explicit distinct slug.
        if existing and not payload.get("slug"):
            return self._json(409, {
                "error": "a discourse already exists for that subject; "
                         "revise it, or pass an explicit distinct slug "
                         "for a distinct topic",
                "existing_id": existing[0]["id"]})
        for row in existing:
            if row["slug"] == data["slug"]:
                return self._json(409, {
                    "error": "a discourse already exists for that subject "
                             "with that slug",
                    "existing_id": row["id"]})
        slug, n = data["slug"], 2
        while conn.execute("SELECT 1 FROM discourses WHERE slug=?",
                           (slug,)).fetchone():
            slug = f"{data['slug']}-{n}"
            n += 1
        did = "dsc_" + secrets.token_hex(6)
        ts = now_iso()
        conn.execute(
            "INSERT INTO discourses (id, slug, property, subject_type,"
            " subject_id, canonical_url, anchor_json, title, status,"
            " visibility, summary_md, sections_json, participants_json,"
            " seed_note, source_ref, commentary_enabled, revision,"
            " created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,'private',"
            "?,?,?,?,?,?,1,?,?)",
            (did, slug, data["property"], data["subject_type"],
             data["subject_id"], data["canonical_url"],
             json.dumps(data["anchor"]) if data["anchor"] else None,
             data["title"], data["status"], data["summary_md"],
             json.dumps(data["sections"]) if data["sections"] else None,
             json.dumps(data["participants"]), data["seed_note"],
             data["source_ref"], int(data["commentary_enabled"]), ts, ts))
        for raw_turn in data["turns"]:
            append_turn(conn, did, normalize_turn(raw_turn))
        row = get_row(conn, did)
        insert_revision(conn, row)
        conn.commit()
        return self._json(201, {
            "recorded": row_to_discourse(row, conn, True),
            "confirmation": f"discourse {did} recorded ({data['status']}, "
                            "private)"})

    def _revise(self, conn, discourse_id, payload):
        row = get_row(conn, discourse_id)
        if row is None:
            return self._err(404, "no such discourse")
        if "visibility" in payload and \
                payload["visibility"] != row["visibility"]:
            raise ValueError("visibility changes go through "
                             "publish/unpublish, not revise")
        updates = {}
        if "summary_md" in payload:
            updates["summary_md"] = _opt_str(payload, "summary_md")
        if "sections" in payload:
            s = _sections(payload)
            updates["sections_json"] = json.dumps(s) if s else None
        if "title" in payload:
            updates["title"] = _opt_str(payload, "title", 300)
        if "status" in payload:
            if payload["status"] not in STATUSES:
                raise ValueError(f"status must be one of {STATUSES}")
            updates["status"] = payload["status"]
        if "participants" in payload:
            updates["participants_json"] = json.dumps(
                _participants(payload))
        if "anchor" in payload:
            a = _anchor(payload)
            updates["anchor_json"] = json.dumps(a) if a else None
        if "canonical_url" in payload:
            updates["canonical_url"] = _opt_str(payload, "canonical_url", 1000)
        if "seed_note" in payload:
            updates["seed_note"] = _opt_str(payload, "seed_note", 4000)
        if "commentary_enabled" in payload:
            updates["commentary_enabled"] = int(
                bool(payload["commentary_enabled"]))
        if "incorporated_turn_seq" in payload:
            v = payload["incorporated_turn_seq"]
            if v is not None and (isinstance(v, bool)
                                  or not isinstance(v, int)):
                raise ValueError("incorporated_turn_seq must be an integer")
            updates["incorporated_turn_seq"] = v
        subject = payload.get("subject")
        if isinstance(subject, dict) and subject:
            # subject moved: old reference becomes an alias, discourse
            # identity survives the drift.
            conn.execute(
                "INSERT OR REPLACE INTO subject_aliases (discourse_id,"
                " property, subject_type, subject_id, canonical_url,"
                " created_at) VALUES (?,?,?,?,?,?)",
                (row["id"], row["property"], row["subject_type"],
                 row["subject_id"], row["canonical_url"], now_iso()))
            for k in ("property", "subject_type"):
                if k in subject:
                    updates[k] = _req_str(subject, k, 100)
            if "subject_id" in subject:
                updates["subject_id"] = str(subject["subject_id"])
            if "canonical_url" in subject:
                updates["canonical_url"] = _opt_str(
                    subject, "canonical_url", 1000)
        if not updates:
            raise ValueError("nothing to revise")
        updates["revision"] = row["revision"] + 1
        updates["updated_at"] = now_iso()
        sets = ", ".join(f"{k}=?" for k in updates)
        conn.execute(f"UPDATE discourses SET {sets} WHERE id=?",
                     (*updates.values(), discourse_id))
        new_row = get_row(conn, discourse_id)
        insert_revision(conn, new_row)
        conn.commit()
        return self._json(200, {
            "recorded": row_to_discourse(new_row, conn, True),
            "confirmation": f"{discourse_id} revised to "
                            f"{new_row['revision']}"})

    def _commentary_submit(self, discourse_id):
        if os.environ.get("DISCOURSE_COMMENTARY_ENABLED", "1") == "0":
            return self._err(503, "commentary is closed")
        try:
            payload = self._body()
        except (ValueError, json.JSONDecodeError) as exc:
            return self._err(400, str(exc))
        conn = connect()
        try:
            row = get_row(conn, discourse_id)
            if row is None or row["visibility"] != "public":
                return self._err(404, "no such discourse")
            if not row["commentary_enabled"]:
                return self._err(403, "commentary is closed on this "
                                      "discourse")
            if payload.get("website"):
                return self._err(400, "submission rejected")
            consent = payload.get("consent")
            if consent not in (True, "true", "on", "yes", 1):
                return self._err(400, "consent is required: " + CONSENT_TEXT)
            text = payload.get("text")
            if not isinstance(text, str) or not text.strip():
                return self._err(400, "text is required")
            if len(text) > MAX_COMMENTARY_CHARS:
                return self._err(
                    400, f"text too long (max {MAX_COMMENTARY_CHARS})")
            handle = payload.get("handle") or None
            contact = payload.get("contact") or None
            if handle and len(str(handle)) > 100:
                return self._err(400, "handle too long")
            if contact and len(str(contact)) > 200:
                return self._err(400, "contact too long")
            ip = self.headers.get("X-Forwarded-For",
                                  self.client_address[0]).split(",")[0]
            ip_hash = hashlib.sha256(ip.strip().encode()).hexdigest()
            if not rate_ok(ip_hash, discourse_id):
                return self._err(429, "too much commentary; try later")
            cur = conn.execute(
                "INSERT INTO visitor_commentary (discourse_id, handle,"
                " contact, text, consent, consent_text, needs_attention,"
                " ip_hash, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                (discourse_id, handle, contact, text.strip(), 1,
                 CONSENT_TEXT, int(bool(_CRISIS.search(text))), ip_hash,
                 now_iso()))
            conn.commit()
            return self._json(201, {
                "recorded": {"id": cur.lastrowid, "discourse": discourse_id,
                             "status": "unprocessed"},
                "confirmation": "commentary received; it will be read and "
                                "may be integrated into the summary"})
        finally:
            conn.close()


def main():
    port = int(os.environ.get("DISCOURSE_PORT", "8010"))
    connect().close()  # create schema before first request
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
