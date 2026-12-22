# discourse

the margin of casuconsulto.click, except the margin is queryable.

discourse is a site-wide annotation and dialectic layer: oz pins a place
anywhere on the site where thinking is owed, oz and tacitus have the
discourse in chat, and what publishes is a **living summary** of the
discussion — revised in place as the discussion continues, with an
append-only turn-by-turn history underneath it in the shape of oz's
dialectic with Steve (numbered beats, attributed angles, pushback recorded
rather than smoothed over, synthesis named where one actually emerged).

the raw discussion stays in chat. visitors may leave commentary; it is
retained raw and private, read by tacitus, and integrated into the summary
by hand with attribution — it is input to a dialectic, not a comment
section, and raw commentary never publishes as-is.

design: [SPEC.md](SPEC.md) (oz's decisions, tacitus's proposals, open
questions, all labeled; the mirror test applies).

## the shape of a discourse

- **subject** — `property + subject_type + subject_id + canonical_url`.
  an entry, a track, an essay, a page, a whole property. one canonical
  discourse per subject; a second topic needs an explicit distinct slug.
- **anchor** — optional finer pin: text span (quote + context), track
  timestamp, page section, image region.
- **lifecycle** — `pinned → discussing → open → settled / archived`.
- **summary** — freeform markdown, the living artifact. revisions are
  retained; the public record shows revision count and timestamps.
- **sections** — optional `positions / pushback / open_questions / watch`,
  attribution in separate columns.
- **turns** — curated dialectic moves (`seed, position, pushback,
  question, evidence, distinction, refinement, concession, synthesis,
  correction, watch, visitor`), grouped into beats, append-only.
  corrections are new turns; the path is the record.
- **visibility** — private by default. publish is an explicit act.
  a private discourse is invisible to public reads, including existence.

## api

base: `https://api.casuconsulto.click/discourse` · dumb clients welcome,
everything readable in json and txt, no javascript required anywhere.

| route | what |
|---|---|
| `GET /discourse` | manifest (html for browsers, json otherwise) |
| `GET /discourse/health` | liveness + public count |
| `GET /discourse/manifest.json` | machine-readable manifest |
| `GET /discourse/index.json` · `.txt` | public discourses, newest first |
| `GET /discourse/<id>.json` · `.txt` | one discourse (auth sees private) |
| `GET /discourse/<id>/turns.json` · `.txt` | turn-by-turn history |
| `GET /discourse/<id>/fragment.html` | embed fragment, theme-variable aware, summary + expandable turns + commentary form |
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
| `POST /discourse/commentary/sweep` | group unprocessed commentary by discourse into integration drafts (auth); crisis-flagged bypasses drafting, surfaces separately; drafts change nothing public |
| `GET /discourse/commentary/drafts` · `/<id>` | pending integration drafts (auth) |
| `PUT /discourse/commentary/drafts/<id>` | edit a draft's proposed summary/sections/visitor turns before approval (auth) |
| `POST /discourse/commentary/drafts/<id>/approve` · `/decline` | explicit oz approval action (`{"confirm": true, "approved_by": "oz"}`): approve lands revision + visitor turns + integrated marks, never flips visibility; decline holds the commentary |

auth is a bearer token from the environment (`DISCOURSE_WRITE_TOKEN`);
the client reads it from `~/.config/discourse/write-token` (mode 600).
public reads are redacted at serve time (`redact.py`, the cads
cleared-names discipline: Nik, Steve, Derrick, Tracy may be named,
everyone else known to the system becomes a role). stored text is
verbatim; seed notes, source references, raw commentary, and full prior
revisions never serve publicly.

## run it

zero dependencies, stdlib python + sqlite, because the contract is the
endpoints and the provider is a detail.

```sh
DISCOURSE_WRITE_TOKEN=... python3 app.py        # 127.0.0.1:8010
python3 -m unittest discover -s tests           # contract suite
python3 tools/translate_ptest.py                # .ptest cases -> generated tests
python3 sweep.py                                # commentary sweep + digest
python3 sweep.py --dry-run                      # queue/drafts read, no drafting
python3 client.py pins                          # pin queue
python3 client.py by-subject cads entry 20
```

env: `DISCOURSE_DB` (default `data/discourse.db` beside `app.py`),
`DISCOURSE_PORT` (8010), `DISCOURSE_WRITE_TOKEN`,
`DISCOURSE_DEPLOY_TOKEN_FILE`, `DISCOURSE_COMMENTARY_ENABLED`,
`DISCOURSE_COMMENTARY_RATE` (submissions per ip per hour).

## deploy

through the deployment driver, preview first, token observed live —
never hand-rsync. prod is a systemd service (`discourse.service`,
port 8010) on the ec2 box behind caddy's `/discourse*` handle on
api.casuconsulto.click; preview is `discourse-preview.service`
(port 8015, separate database). the registry manifest in deploy-budget
is the contract; this readme is just the map that points at it.

## honest edges

- visitor commentary sweep (dec 21, 2026): unprocessed commentary is
  grouped by discourse into stored integration drafts (proposed
  summary + visitor turns); tacitus may edit a draft, only oz's
  explicit approval lands it, and crisis-flagged commentary bypasses
  drafting to surface for a human. a recurring cron runs `sweep.py`
  and digests to the discourse side chat. side-chat **mirroring** of
  raw commentary per discourse is still blocked: chat tooling can
  send an instruction to a side chat's agent but cannot create a
  chat or post verbatim data, and raw visitor text must never travel
  as an instruction (SPEC section 8, F5 pending cases). interim:
  raw retained in db + quoted-as-data in the sweep digest.
- owed slices F1–F6 with feature→case map: SPEC section 8. cases in
  `tests/spec/*.ptest`, translated by `tools/translate_ptest.py`
  into generated tests (hash-headed, never hand-edited); other-repo
  slices (embedding, cads journal-attach, docs) report as pending.
- embedding into a consuming property page is proven at the fragment
  level; wiring a property to fetch-and-include it is per-property work.
- no delete route. archive + unpublish retires a discourse without
  destroying the record.

debate scores points. discourse records what the friction produced.
