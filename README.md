# discourse

an annotation layer for oz's websites (casuconsulto.click and its
subdomains, called "properties" here): any page, track, essay, or
entry can carry a **discourse** — a living summary of the discussion
around that thing, revised in place as the discussion continues,
with an append-only turn-by-turn history underneath it.

the raw discussion happens elsewhere (chat); what publishes is the
summary. visitors may leave commentary on a discourse; it is retained
raw and private, read by the site owner, and folded into the summary
by hand with attribution. it is input to a discussion, not a comment
section — raw commentary never publishes as-is.

design record: [SPEC.md](SPEC.md). history and open edges:
[docs/history.md](docs/history.md).

## the shape of a discourse

- **subject** — `property + subject_type + subject_id + canonical_url`:
  what the discourse is about. one canonical discourse per subject; a
  second topic on the same subject needs an explicit distinct slug.
- **anchor** — optional finer pin inside the subject: a text span
  (quote + context), a track timestamp, a page section, an image
  region.
- **lifecycle** — `pinned → discussing → open → settled / archived`.
- **summary** — freeform markdown, the living artifact. revisions are
  retained; the public record shows revision count and timestamps.
- **sections** — optional `positions / pushback / open_questions /
  watch`, with attribution kept in separate fields from the claims.
- **turns** — curated discussion moves (`seed, position, pushback,
  question, evidence, distinction, refinement, concession, synthesis,
  correction, watch, visitor`), grouped into numbered beats,
  append-only. corrections are new turns; the path is the record.
- **visibility** — private by default; publishing is an explicit act.
  a private discourse is invisible to public reads, including its
  existence.

## api

base: `https://api.casuconsulto.click/discourse`. everything is
readable as json and as plain text; no javascript is required
anywhere, including the embed fragment.

| route | what |
|---|---|
| `GET /discourse` | manifest (html for browsers, json otherwise) |
| `GET /discourse/health` | liveness + public count |
| `GET /discourse/manifest.json` | machine-readable manifest |
| `GET /discourse/index.json` · `.txt` | public discourses, newest first |
| `GET /discourse/<id>.json` · `.txt` | one discourse (auth sees private) |
| `GET /discourse/<id>/turns.json` · `.txt` | turn-by-turn history |
| `GET /discourse/<id>/fragment.html` | embed fragment: summary + expandable turns + commentary form |
| `GET /discourse/by-subject?property=&subject_type=&subject_id=` | embedding lookup; aliases resolve |
| `GET /discourse/property/<slug>.json` · `.txt` | a property's public discourses |
| `GET /discourse/pins` | pin queue, oldest first (auth) |
| `GET /discourse/commentary/queue` | visitor commentary queue (auth) |
| `GET /discourse/<id>/revisions.json` | full revision snapshots (auth) |
| `POST /discourse` | create / pin, private by default (auth) |
| `PUT /discourse/<id>` | revise summary/sections/status/subject; bumps revision, retains prior (auth) |
| `POST /discourse/<id>/turns` | append a turn (auth) |
| `POST /discourse/<id>/publish` · `/unpublish` | visibility flips (auth) |
| `POST /discourse/<id>/aliases` | add a subject alias (auth) |
| `POST /discourse/<id>/commentary` | visitor submit: consent required, length-capped, rate-limited, honeypotted; raw text never served publicly |
| `POST /discourse/commentary/<cid>/status` | mark integrated / held / declined (auth) |
| `POST /discourse/commentary/sweep` | group unprocessed commentary into integration drafts (auth); drafts change nothing public |
| `GET /discourse/commentary/drafts` · `/<id>` | pending integration drafts (auth) |
| `PUT /discourse/commentary/drafts/<id>` | edit a draft before approval (auth) |
| `POST /discourse/commentary/drafts/<id>/approve` · `/decline` | explicit owner approval (`{"confirm": true, "approved_by": "oz"}`); approve lands the revision + visitor turns, never flips visibility |

writes require a bearer token (`DISCOURSE_WRITE_TOKEN` in the server
environment; `client.py` reads it from
`~/.config/discourse/write-token`, mode 600). public reads are
redacted at serve time (`redact.py`): other people's names become
roles unless cleared for naming. stored text is verbatim; seed
notes, source references, raw commentary, and full prior revisions
never serve publicly. there is no delete route — archive +
unpublish retires a discourse without destroying the record.

## structure

- `app.py` — the whole service: routing, storage (sqlite), rendering
- `redact.py` — public-output redaction, applied on the way out
- `client.py` — small command-line client for the authenticated api
- `sweep.py` — commentary sweep: groups unprocessed visitor commentary
  into integration drafts and prints a digest
- `SPEC.md` — design decisions, proposals, and open questions, labeled
- `tests/` — contract suite, including spec cases in `tests/spec/`
  translated by `tools/translate_ptest.py`
- `discourse.service`, `discourse-preview.service` — systemd units for
  production and preview instances

## run it

zero dependencies: stdlib Python 3 + sqlite.

```sh
DISCOURSE_WRITE_TOKEN=<choose-a-token> python3 app.py
# serves on port 8010; try http://127.0.0.1:8010/discourse/health

python3 -m unittest discover -s tests   # contract suite
python3 tools/translate_ptest.py        # .ptest cases -> generated tests
python3 sweep.py --dry-run              # commentary queue/drafts, no drafting
python3 client.py pins                  # pin queue (needs the token file)
python3 client.py by-subject <property> <subject_type> <subject_id>
```

environment: `DISCOURSE_DB` (default `data/discourse.db` beside
`app.py`), `DISCOURSE_PORT` (8010), `DISCOURSE_WRITE_TOKEN`,
`DISCOURSE_BASE` (route prefix, default `/discourse`),
`DISCOURSE_DEPLOY_TOKEN_FILE`, `DISCOURSE_COMMENTARY_ENABLED`,
`DISCOURSE_COMMENTARY_RATE` (submissions per ip per hour, default 5).

## deploying

in oz's setup this runs as a systemd service behind a Caddy reverse
proxy on api.casuconsulto.click, with a separate preview instance
(own port, own database). deploys go through oz's internal deployment
driver, preview first, and count as successful only when the
driver's token is observed live — never by hand-rsyncing files.

## glossary

| term | meaning |
|---|---|
| casuconsulto | the org that owns these projects (and its domain) |
| canonical | the public production hostname/address |
| preview | the pre-production deployment used to check changes |
| oz | the maintainer |
