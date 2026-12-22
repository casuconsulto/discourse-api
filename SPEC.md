# discourse api — design formalization v0

a site-wide discourse layer for casuconsulto.click: a living summary of the
discussion around a thing, attachable to any property on the site, served as
its own api. the raw discussion stays in chat. what publishes is the summary,
and the summary can be revised as the discussion continues.

status: owed slices F1–F6 integration pass landed dec 21, 2026
(oz "go"), truth-synced same day. F1 tdd intake + translator
(discourse-api 8c94f7d, 84fa19b; suite 52 ran, 15 skipped/pending
at that point), F4 visitor sweep + drafts + explicit oz approval +
cron `discourse-commentary-sweep` daily ~13:52 america/chicago
digesting to side chat f0b8d292 (discourse-api 637c744..2cc755e;
driver token verified preview + prod), F3 cads journal-attach +
merge migration (cads-api 14eb17c, 446ad6c, d0cfdef, suite 27/27;
deploy-budget c83ea7d; driver token verified; live check: cads
entries count 42, entry 20 carries the process/journal payload,
entry 21 is a `merged_into=20` tombstone), F2 daily embedding
(taskitus 9e065b8f, 5f2405b5, d45bd320, b603f297, tests 24/24;
driver token verified prod; live check: daily /cad-pems contains
exactly 1 discourse fragment), and F6 docs entry (docs-site
4143e1d, d81efd2; live canonical + preview, /projects/discourse/
200) are landed. live api check dec 21: health public=1,
manifest v1.1. F5 side-chat mirroring is BLOCKED precisely (no
data-shaped chat create/post mechanism; sweep digest is the
interim, section 8). owed remainder: F5 mirroring mechanism,
hub cad-pems copy drift/mirror, oz phone 390px check of the daily
embed, and oz ruling on crisis-commentary cadence/surfacing
(needs_attention bypasses drafting, but how promptly it reaches a
human beyond the daily sweep digest is his call). slice 1 built
and live dec 13, 2026 (oz "build the thing" ~05:18 cst).
service at api.casuconsulto.click/discourse (ec2 :8010, systemd
discourse.service, driver-deployed, token verified live), preview
instance at api.casuconsulto.click/discourse-preview (ec2 :8015,
separate db). founding instance cads/entry/20 is public/open
revision 1. underspecified calls made during the build, recorded
here: preview mounts at /discourse-preview via DISCOURSE_BASE as
its own driver service entry; a second discourse on one subject
requires an explicit distinct slug, else 409; public revision
history is count + timestamps + incorporated turn seq, full
snapshots authenticated-only; visitor commentary requires a
public discourse, consent, 4000-char cap, 5/ip/hour rate limit,
honeypot, and a crisis-keyword needs-attention flag.

provenance: side chat "managing drug use cravings and fear", dec 13, 2026,
~04:52–05:04 cst. the notion arrived attached to a cads freeform check-in
(entry 20, anxiety 2, with its journal payload entered as linked entry 21),
and oz generalized it in two steps within minutes: first discourse around an
entry, then discourse as a generalized notion for any property, served as its
own api. oz's decisions, tacitus's proposals, and open questions are labeled
as such throughout. the mirror test applies: nobody later mistakes a tacitus
suggestion for an oz ruling.

---

## 1. the itch (oz)

oz, dec 13, 2026 ~05:02 cst, in substance:

> i want to formalize the notion of a discourse around entries like this,
> where after it's put up we can discuss it, then attach a discourse payload
> that is basically a summary of the discussion we ended up having. i can
> have the raw discussion here, but i would rather publish a living summary
> of it that can be updated over time as the discussion continues.

then, ~05:04 cst, the generalization:

> in fact i want the discourse idea to be a generalized notion that can be
> attached to any property in the site and be something served as it's own
> api.

then the sequencing ruling, same minute: formalize the design first.

then, ~05:06 cst, the annotation amendment (oz, in substance):

> i imagine it like an annotation service in the site where i can leave
> places i want a discourse, and then i can ping you about it and we can
> have it, then you can update the api. it would be even cooler if at some
> point visitors could leave their own commentary and it could get
> processed by you on a schedule and integrated into the summary, with
> their raw commentary retained in the database and in a side chat.
> sort of formalizing the dialectic process i did with Steve.

then, ~05:09 cst, the turn-history amendment (oz, in substance): mimic the
shape of the Steve dialectic, and provide turn-by-turn history too. with
that, oz judged, the shape is mostly there.

the immediate context matters for the design. the founding instance is not a
blog comment thread. it is a recovery check-in: oz reported clear ritual
memory and curiosity about shooting up, fear and rationality arriving first,
no craving and no intent, anxiety scored 2. the discussion around it —
delayed tail of a boundary-held visit, missing altered states, psychonaut
first / addict second, tacitus pushing back on that framing — is exactly the
kind of thinking that should not vanish into chat history, and also exactly
the kind of raw transcript that should not publish as-is. the living summary
is the middle artifact: considered, attributed, revisable.

## 2. oz's decisions

### 2.1 discourse is a payload attached to a thing

a discourse hangs off something that already exists: an entry, a track, an
essay, a project, a page, a property. it is not a standalone post and it is
not a comment thread bolted underneath. the subject is primary; the discourse
is the record of thinking around the subject.

### 2.2 the published artifact is a living summary

what publishes is a summary of the discussion, not the discussion. the summary
is living: it can be updated over time as the discussion continues, in place,
rather than spawning a new summary per conversation. a reader who arrives
late reads the current state of the thinking, not an archaeology of drafts.

### 2.3 the raw discussion stays in chat

the conversation itself — with its false starts, typos, 5am honesty, and
things said to tacitus rather than to the world — is not the published
artifact and does not become one by being summarized. summarization is an
editorial act with a human (and a glitch) accountable for it.

### 2.4 generalized: any property, its own api

discourse is not a cads feature. it is a site-wide notion attachable to any
property on casuconsulto.click, served as its own api. this is the same move
as the dec 11 site-wide registry ruling: shared infrastructure lives in a
shared service, properties are consumers, and embedding is a backend
structuring choice rather than a new integration layer per property.

### 2.5 design first

the design gets formalized before anything is built. this document is that
formalization. implementation waits for oz's go.

### 2.6 annotation service: oz leaves places he wants a discourse

discourse begins as annotation. oz can mark a place anywhere on the site —
this entry, this track, this passage, this page — as a place he wants a
discourse, before any discussion has happened. the pin is the request. then
oz pings tacitus about it, they have the discourse in chat, and tacitus
updates the api with the resulting living summary. the site accumulates
marked places where thinking is owed, the way a margin accumulates pencil
marks, except the margin is queryable.

### 2.7 visitors can leave commentary, processed into the summary

at some point — oz's framing is "even cooler if," a direction rather than a
v1 requirement — visitors can leave their own commentary on a discourse or
subject. tacitus processes that commentary on a schedule and integrates it
into the living summary. the visitor's raw commentary is retained in the
database and in a side chat, so integration is auditable and the raw voice
is never lost; what publishes is still the summary, now including what
visitors brought to the dialectic.

### 2.8 this formalizes the dialectic process oz did with Steve

the model is oz's dialectic with Steve (fellow Recovery Unplugged alum;
the nov 25, 2026 pre-meeting conversation oz wrote up as "conversation with
Steve" in his journal): two positions worked through from first principles,
pushback recorded rather than smoothed over, distinctions sharpened
(self-interest vs selfishness, envy vs jealousy, debate vs dialectic),
and the writeup shared back with the other participant for correction and
refinement. discourse-the-service is that practice given infrastructure:
positions, antitheses, sublations, and a summary the participants can
correct.

### 2.9 turn-by-turn history, in the Steve shape

a discourse provides its turn-by-turn history, not only its current summary.
the shape mimics oz's nov 25 writeup of the Steve conversation: numbered
beats in the order the thinking moved, each beat carrying the participants'
angles attributed by name ("Steve's angle", "my angle"), distinctions
sharpened inside the beat, synthesis where one emerged, and an explicit
invitation to the other participant to correct or refine their side. the
summary says where the dialectic currently stands; the turn history shows
how it got there, including the positions that lost, bent, or were refined
along the way. a synthesis with no visible path is just an assertion with
good posture.

## 3. tacitus proposals (not oz decisions)

everything in this section is tacitus proposing. oz has ruled on the notion
and its scope; he has not ruled on any mechanism below.

### 3.1 attachment identity: property + subject

a discourse attaches to a subject reference:

```json
{
  "property": "cads",
  "subject_type": "entry",
  "subject_id": "20",
  "canonical_url": "https://daily.casuconsulto.click/..."
}
```

- `property` is the registry slug of the consuming property, so discourse
  speaks the same names the site-wide registry speaks.
- `subject_type` is a small governed vocabulary per property (`entry`,
  `track`, `essay`, `project`, `page`, `property`, …). a property declares
  its subject types in the registry; discourse does not invent them.
- `subject_id` is the property's own identifier for the thing, as a string.
  discourse never renumbers another property's subjects.
- `canonical_url` is where a human goes to see the subject itself.

the discourse record gets its own stable id, independent of the subject
reference. if a subject moves, is renumbered, or changes canonical url, the
discourse survives and the subject reference gains an alias. old references
keep resolving. identity trap named plainly: subject ids are only as stable
as the property that mints them, so the discourse layer must tolerate drift
without orphaning summaries.

### 3.2 one canonical discourse per subject, by default

the default is one living summary per subject — one thread of record. a
second discourse on the same subject is allowed only for a genuinely distinct
topic, distinguished by its own slug, because the failure mode of the
alternative is summary confetti: five partial summaries, none of them the
current state of the thinking.

### 3.3 payload shape

```json
{
  "id": "dsc_...",
  "slug": "ritual-memory-no-craving",
  "subject": { "property": "cads", "subject_type": "entry",
               "subject_id": "20", "canonical_url": "..." },
  "title": "ritual memory, no craving",
  "status": "open",
  "visibility": "private",
  "summary_md": "the living summary, freeform markdown",
  "sections": {
    "positions": ["what oz holds"],
    "pushback": ["what tacitus challenged"],
    "open_questions": ["what is unresolved"],
    "watch": ["tripwires, next checks, things to monitor"]
  },
  "participants": ["oz", "tacitus"],
  "created_at": "...",
  "updated_at": "...",
  "revision": 1
}
```

- `summary_md` is the payload. freeform markdown, lowercase typography,
  written to be read by a stranger who was not in the chat.
- `sections` are optional structure around the summary, there to keep
  attribution in separate columns — oz's claims, tacitus's pushback, open
  questions, and watch items never blur into one voice. a discourse with
  only a summary is valid; a discourse that needs the columns can have them.
- `status` is `open` (discussion live), `settled` (thinking converged;
  summary is the record), or `archived` (subject gone or discourse retired;
  summary kept, no longer embedded by default).
- `visibility` defaults to `private`. publishing is an explicit act (see
  3.6). some discourses will be recovery-adjacent and some will be about a
  synth preset; the default must be safe for the former.

### 3.4 revisions: living, but not amnesiac

updating the summary creates a revision. the api serves the current revision
by default, with `updated_at` and a revision count on the record. prior
revisions are retained server-side.

whether revision history is public is an open question (section 4). tacitus
proposes: public record shows that it was revised and when; full prior texts
stay private unless oz rules otherwise. a living summary that silently
rewrites history is a memory hole with good typography. a living summary
that can never change is a press release. revisions with a visible count
and timestamps are the honest middle.

### 3.5 api surface

home: `api.casuconsulto.click/discourse`, alongside cads, tasks, and the
other shared services. dumb clients welcome, per standing practice:
everything readable in more than one format, endpoints linked from the pages
that consume them.

reads (public ones serve only `visibility: public`, redacted at serve time):

- `GET /discourse` — service manifest: what this is, endpoint list, counts.
- `GET /discourse/index.json` / `.txt` — public discourses, newest update
  first.
- `GET /discourse/<id>.json` / `.txt` — one discourse, current revision.
- `GET /discourse/by-subject?property=cads&subject_type=entry&subject_id=20`
  — resolve a subject to its discourse(s). this is the embedding lookup.
- `GET /discourse/property/<slug>.json` — all public discourses attached to
  one property, for property-level indexes and the hub.
- `GET /discourse/<id>/fragment.html` — server-rendered embed fragment,
  theme-aware via the shared theme variables, no javascript required. a
  property includes the fragment server-side; the fragment links back to
  the json/txt twins.

writes (bearer token, never in repo or chat):

- `POST /discourse` — create a discourse (private by default).
- `PUT /discourse/<id>` — revise summary/sections/status; bumps revision,
  stamps `updated_at`, retains the prior revision.
- `POST /discourse/<id>/publish` — flip visibility to public, explicit.
- `POST /discourse/<id>/unpublish` — flip back. unpublishing is always
  allowed and never requires justification.

no delete route in v1. archiving plus unpublishing covers retirement without
destroying the record. if oz wants true deletion, that is a ruling, not a
default.

### 3.6 write and publish model

- tacitus drafts and writes discourse summaries. oz approves first publish.
  revisions after that are confirmed in chat before they land — the summary
  is a published artifact with oz's name near it, so silent edits are out.
- one central write token to start, held the same way the cads token is
  held. scoped per-property tokens only if a property ever writes its own
  discourses programmatically; v1 writers are oz and tacitus.
- the private source reference (which chat, which messages) is stored
  server-side and never served publicly. it exists so a summary can be
  audited against its discussion, not so readers can find the discussion.

### 3.7 redaction and privacy

- serve-time redaction, same discipline as cads: oz's own material is his
  to publish, other people's names and business are role-only unless
  explicitly cleared. redaction happens at serve time so the stored summary
  stays verbatim and the rule can change without rewriting history.
- visibility is per-discourse, default private. a public property embedding
  a private discourse renders nothing — not a placeholder, not a count,
  nothing that leaks existence.
- the founding instance is the stress test: if the design is safe for a
  recovery check-in discourse, it is safe for a tracklist discourse.

### 3.8 embedding and failure behavior

- properties embed via ssr: fetch by-subject at render time, include the
  fragment, link the twins. no client-side javascript requirement; js may
  enhance, never gate.
- fail-open: if the discourse api is down or slow, the property renders
  without the discourse. a summary layer must never take a property down
  with it. per-consumer last-good snapshot plus stale-while-revalidate,
  same blast-radius discipline as the registry.
- theme/palette/font: the fragment inherits the consuming property's theme
  variables. discourse has no look of its own to impose; it dresses like
  wherever it is embedded. the api's own manifest/index pages follow the
  standing selector pattern if they become human-facing surfaces.

### 3.9 storage and service shape (proposal, boring on purpose)

- one small service, sqlite, stdlib-first, on the ec2 box beside cads —
  the proven shape for shared services at this scale. tables: `discourses`,
  `revisions`, `subject_aliases`.
- repo: `ozmos343/discourse-api`, public and code-first per standing rule;
  summaries are data and live in the database, never baked into the repo.
  the founding summary in section 5 is the one exception, because it is
  part of this spec's provenance.
- deploys through the deployment driver as a service channel, token
  verified live, preview first. tests live in the repo with real coverage
  of the contract: create/revise/publish/unpublish, by-subject resolution,
  alias drift, redaction, private-invisibility, fragment rendering.
- docs: operators' manual entry on docs.casuconsulto.click when built,
  seriously silly voice, generated reference plus hand-written why.

### 3.10 the cads journal-attach gap, fixed as part of first use

the founding instance exposed a hole in cads: a journal payload cannot be
attached to an existing entry, so entry 20 (the A2) and entry 21 (its
journal) are linked by a note instead of by structure. tacitus proposes the
discourse build include the small cads fix — an attach/update route for
journal payloads — and migrate entry 21's journal onto entry 20, retiring
the link hack. discourse attaches to entry 20 either way; the fix is about
the journal layer being as attachable as the discourse layer.

### 3.11 annotation pins and lifecycle

a discourse record can exist before any summary does. lifecycle:

- `pinned` — oz marked the place; discourse owed, none held yet. a pin may
  carry a seed note ("want to talk about the delayed-tail thing") visible
  only to oz and tacitus.
- `discussing` — the conversation is happening or has happened; summary
  being drafted.
- `open` — summary published or publishable; discussion may continue.
- `settled` / `archived` — as in 3.3.

pins need anchors finer than a whole subject. anchor kinds, by property
capability: whole subject; text span (quoted text plus surrounding context,
so the anchor survives reflow and minor edits — offsets alone rot); track
timestamp or range; page section; image region. the anchor is stored with
the subject reference and rendered by the consuming property as a margin
mark, highlight, or timestamp tick. a pin with no anchor beyond the subject
is always valid; finer anchors are enrichment, never a requirement.

the pin queue is a first-class read for oz and tacitus: `GET
/discourse/pins` (authenticated) lists places discourse is owed, oldest
first, so "ping you about it" can be as simple as oz saying "next pin" and
tacitus already knowing the list. pinging itself reuses existing channels —
chat, bidipoqo — discourse does not grow its own notification system in v1.

### 3.12 visitor commentary pipeline

visitor commentary is input to the dialectic, not a comment section.
proposed pipeline:

1. **submit.** a small form on the discourse fragment or subject page:
   commentary text, optional name/handle, optional contact for follow-up.
   submission states plainly, before the button, what happens: tacitus
   reads it, it may be integrated into the living summary with attribution,
   the raw text is retained privately and not published as-is. consent is
   informed or it is not consent.
2. **retain raw.** the verbatim commentary lands in the database and is
   mirrored into a side chat dedicated to that discourse, so the raw voice
   sits in the same conversational medium where oz and tacitus will discuss
   it. raw commentary is never served publicly by the api.
3. **process on a schedule.** a scheduled tacitus run sweeps unprocessed
   commentary, groups it by discourse, and drafts summary revisions
   integrating what visitors brought — new positions, pushback, questions —
   attributed by handle or as "a visitor" where no handle was given.
4. **oz approves.** drafted revisions wait for oz's approval before landing
   on a public summary, same rule as any meaning-changing revision.
   integration is editorial, and the editor is accountable.
5. **close the loop.** processed commentary is marked integrated (with the
   revision it landed in), held, or declined, so nothing silently vanishes
   and the audit trail from raw voice to summary sentence exists.

abuse surface is real and must be designed, not discovered: rate limits,
a bot check in the turnstile family, length caps, no links rendered, no
raw html anywhere near it, and a kill switch per discourse and site-wide.
commentary on recovery-adjacent discourses gets extra care: a visitor
disclosing their own crisis in a comment box is a person, not content, and
the pipeline must surface that to oz/tacitus promptly rather than batching
it into a weekly sweep.

### 3.13 participant correction loop

following the Steve model: when a discourse summarizes a discussion with an
identifiable participant, that participant gets to see the summary and
correct their side before it settles. corrections land as revisions with
the correction visible in the revision record. a summary nobody depicted in
it has had the chance to dispute is a draft wearing a summary's clothes.

### 3.14 dialectic structure in the payload

the optional sections in 3.3 are the dialectic made structural:
`positions` (theses, attributed), `pushback` (antitheses, attributed),
`open_questions` (what the dialectic has not sublated yet), `watch`
(tripwires and next checks). where a synthesis actually emerges, it belongs
in the summary proper, named as a synthesis, not smuggled in as if it were
somebody's opening position. debate scores points; discourse records what
the friction produced.

### 3.15 turn model: curated turns, append-only

turn-by-turn history is curated dialectic turns, not the raw transcript.
the raw discussion still stays in chat (2.3); each turn is the considered
form of one move in the dialectic, written the way oz wrote the Steve
beats — attributed, in order, with the angle preserved.

```json
{
  "seq": 3,
  "at": "2026-12-13T05:00:00-06:00",
  "speaker": "tacitus",
  "kind": "pushback",
  "beat": "psychonaut first, addict second",
  "text_md": "the framing may be true and still be the lens that could later rationalize an exception as exploration.",
  "responds_to": 2
}
```

- `kind` is a small vocabulary: `seed` (the pin or opening question),
  `position`, `pushback`, `question`, `evidence`, `distinction`,
  `refinement`, `concession`, `synthesis`, `correction`, `watch`, and
  `visitor` for integrated visitor commentary. kinds describe the move,
  not the winner; there is no winner field, because debate scores points
  and dialectic refines ideas.
- `beat` groups turns into the numbered topics of the Steve shape. beats
  emerge as the discussion moves; a new beat is a turn-level event, not a
  restructuring of history.
- turns are append-only. a participant correcting their side adds a
  `correction` turn; the original turn stands, because the path is the
  record. the only exceptions are privacy redactions, which are marked as
  redactions rather than silent edits.
- turn history and summary revisions are different axes and must not be
  conflated: turns append as the dialectic moves; the summary revises to
  reflect where the dialectic currently stands. every summary revision
  can name the turn sequence it incorporates, so a reader can see exactly
  which moves the current synthesis accounts for.
- visitor commentary, when integrated, becomes `visitor` turns attributed
  by handle or as "a visitor"; the raw submission remains private in the
  database and side chat (3.12). integration into turn history is subject
  to the same oz approval as integration into the summary.
- api: `GET /discourse/<id>/turns.json` / `.txt` serves the turn history
  for a public discourse; the fragment renders summary first with turn
  history expandable beneath it, no javascript required (a details element
  or a linked turns page both satisfy this). private discourses serve
  turns to authenticated reads only, existence included.

## 4. open questions

genuinely open. none of these block the design; all of them want oz's ruling
before or during a build.

1. **public revision history?** count-and-timestamps only (tacitus's
   proposal), full prior texts, or a public changelog line per revision
   ("rev 3: pushback section added")?
2. **subject-type governance.** who declares a property's subject types —
   the registry entry, the property's manifest, or discourse itself?
   tacitus leans registry, since property slugs already live there.
3. **approval granularity.** oz approves first publish — but what about
   revisions to an already-public summary that change its meaning rather
   than extend it? confirm-every-revision is the proposal; is there a
   class of trivial revision tacitus may land alone?
4. **participants beyond oz and tacitus.** oz has since envisioned visitor
   commentary integrated into summaries (2.7), which answers the direction;
   the open parts are consent wording, attribution defaults (handle vs "a
   visitor"), whether a visitor can withdraw raw commentary after
   integration, and how the participant correction loop (3.13) works for
   someone with no account and maybe no contact left behind.
5. **search and discovery.** does the hub get a discourse index? does
   discourse get full-text search across public summaries, or is
   by-subject plus per-property enough?
6. **notifications.** when a discourse is revised, does anything get told?
   (bidipoqo exists. that does not mean it should be rung for this.)
7. **summary length discipline.** is there a soft cap — a summary that
   grows past some size is probably two discourses or an essay wearing a
   summary's clothes?
8. **settled means what, exactly?** who settles a discourse, and can a
   settled discourse reopen? tacitus proposes yes, reopening is a revision
   like any other, with the status change visible.
9. **pin visibility.** are oz's pins private margin marks, or can a pin be
   public — "discourse owed here" as an invitation for visitors to start
   the commentary before oz and tacitus have talked?
10. **processing cadence.** how often does the visitor-commentary sweep run,
    and does oz get a digest of what arrived, or only the drafted
    revisions? (crisis-adjacent commentary bypasses the cadence either
    way, per 3.12.)
11. **anchor rendering ownership.** who renders the margin mark — the
    property, from anchor data, or a shared fragment discourse serves?
    tacitus leans property-rendered from data, fragment as fallback,
    because anchors live inside each property's own layout.

## 5. first instance (draft, unpublished)

subject: property `cads`, entry 20 (2026-12-13 04:58 cst, anxiety 2),
journal payload currently entry 21. status `open`, visibility `private`
until oz approves publish. draft summary v1, written in the founding
conversation:

> oz reported clear ritual memory and curiosity about shooting up, with
> fear and rationality arriving first and no craving or intent. anxiety 2,
> restless and hungry in bed, not irritable or discontent. the likely cue
> was saying hi at his old provider's door on dec 9 — boundary set
> beforehand and held, no staying or going in — which appears to have had
> a delayed tail. underneath is boredom and missing altered states,
> psychedelics and cannabis more than stimulants. oz frames his drug
> relationship as psychonaut first, addict second, and misses intoxication
> because he enjoys the mental space, not to fix himself. tacitus pushed
> back that this framing, while plausible, is also the lens that could
> later rationalize an exception as exploration. watch for a change in
> kind: rehearsal or planning, secrecy, bargaining, romanticizing only the
> sensation, seeking proximity, or skip rising.

draft turn history v1 for the same instance, in the Steve shape:

1. **ritual memory without craving** — oz's angle: clear, well-formed
   thoughts about shooting up and almost feeling registering, curiosity
   present, fear and rationality first, no want to use; anxiety 2.
   tacitus's angle: ritual memory plus curiosity is a different state from
   craving or intent, and the fear is accurate information, not just a
   gate. watch for a change in kind, not just intensity.
2. **the delayed tail** — oz's angle: saying hi at his old provider's door
   on dec 9, boundary held, seems to have set off the cascade days later,
   surfacing hungry and restless in bed. tacitus's angle: both things are
   true — the boundary worked as intended, and brief successful contact
   can still echo. that is data, not failure.
3. **missing alteration** — oz's angle: boredom persists despite staying
   busy; he misses altered states, psychedelics and cannabis more than
   stimulants, because he enjoys the mental space, not to rectify himself;
   psychonaut first, addict second. tacitus's pushback: the framing may
   explain why quitting got easier and still be the lens that could later
   rationalize an exception as exploration. enjoyment was part of the
   mechanism. unresolved, by design, for now.

## 6. acceptance sketch (for whenever the build is authorized)

- a discourse can be created private, revised, published, unpublished, and
  archived through the api, with revisions retained and counted.
- by-subject resolution returns the founding discourse for
  `cads/entry/20`, and keeps returning it after a simulated subject-id
  change via alias.
- a private discourse is invisible to every public read and embed,
  including existence.
- public reads are redacted at serve time; stored text is verbatim.
- at least one property embeds the fragment server-side, renders correctly
  with javascript off, inherits the property theme, and renders fine with
  the discourse api stopped.
- json and txt twins exist for index and single-discourse reads, linked
  from consuming pages.
- tests in the repo cover the contract; deploy goes through the driver,
  preview first, token observed live.
- cads journal payloads attach to existing entries; entry 21's journal
  lives on entry 20 and the link-note hack is retired.
- oz can pin a place on at least one property, the pin appears in the
  authenticated pin queue, and a discourse held from that pin updates the
  same record through pinned → discussing → open.
- turn-by-turn history renders in beats with attributed angles, turns are
  append-only with corrections as new turns, and the current summary names
  the turn sequence it incorporates.
- (later phase, when oz authorizes visitor commentary) a visitor can
  submit commentary with informed consent, the raw text is retained in
  the database and mirrored to the discourse's side chat, a scheduled
  sweep drafts an integrating revision, and nothing reaches the public
  summary without oz's approval.

## 7. what this is not

- **not a comment section.** visitors may eventually leave commentary
  (2.7), but nobody posts under anything and raw commentary never
  publishes as-is. commentary is input to a dialectic whose published form
  is the living summary; the moment raw comments render in a list under a
  subject, this has become the thing it was designed not to be.
- **not a transcript archive.** raw discussion stays in chat. the api never
  serves it, indexes it, or links to it publicly. turn-by-turn history
  (2.9, 3.15) is curated dialectic turns in the Steve shape — attributed
  angles and beats — not a transcript with the typos left in.
- **not a wiki.** a wiki page is the thing itself, edited. a discourse is
  about a thing that lives elsewhere, and the subject remains primary.
- **not per-property.** any design where each property grows its own
  summary table is the thing oz explicitly ruled out by generalizing it.

## 8. owed slices — feature list + case map (dec 21, 2026 intake)

captured per the tdd process feature-set intake
(`~/workspace/tdd-process/SPEC.md` section 3.1): features first, cases
for the whole set before development, later/other-repo slices as
`pending:` cases so the unfinished edge reports in every suite run.
oz said "go" dec 21, 2026; F1 + F4 built in this repo that day
(red F4 cases first: 14 failures on the absent sweep routes,
recorded in commit 84fa19b; green suite 52 ran, 15 pending), and
F2/F3/F6 landed the same day in their own repos (commits + proof
in the table). F5 is blocked, precisely, below. cases live in
`tests/spec/*.ptest`, translated deterministically by
`tools/translate_ptest.py` into `tests/test_*_from_spec.py`
(generated, hash-headed, never hand-edited; a hash mismatch between
a `.ptest` source and its generated file fails the suite).

| id | feature | slice / repo | state |
|---|---|---|---|
| F1 | tdd intake: `.ptest` cases per owed feature, deterministic translator, hash gate | slice 1, this repo | built dec 21: 6 sources, 35 cases, suite 52 ran / 15 pending |
| F2 | embedding: daily cad-pems ssr wiring of the fragment, fail-open | taskitus (daily) | landed dec 21: 9e065b8f, 5f2405b5, d45bd320, b603f297, tests 24/24, driver token verified prod; daily /cad-pems carries exactly 1 discourse fragment. owed: hub cad-pems copy drift/mirror, oz phone 390px check |
| F3 | cads journal-attach: attach journal to existing entry, migrate entry 21 onto 20 (3.10) | cads-api | landed dec 21: 14eb17c, 446ad6c, d0cfdef, suite 27/27, deploy-budget c83ea7d, driver token verified; live: entries count 42, entry 20 process/journal present, entry 21 `merged_into=20` tombstone |
| F4 | visitor commentary sweep: group unprocessed by discourse, draft integrating revision + visitor turns, explicit oz approval, crisis `needs_attention` bypass (3.12) | slice 4, this repo | built + live dec 21; cron `discourse-commentary-sweep` daily ~13:52 america/chicago digests to the discourse side chat, quiet when empty |
| F5 | side-chat mirroring of raw commentary, per discourse (3.12 step 2) | slice 4 investigation | BLOCKED dec 21: no data-shaped chat create/post mechanism; digest interim, blocker below |
| F6 | operators manual entry on docs.casuconsulto.click (3.9) | docs-site | landed dec 21: 4143e1d, d81efd2, live canonical + preview, /projects/discourse/ 200; truth-sync update same day |

### F4 shape (tacitus proposal, built dec 21 under oz's "go")

- `POST /discourse/commentary/sweep` (auth) reads unprocessed
  commentary, groups by discourse, and stores one **draft** per
  discourse (`commentary_drafts` table): proposed summary (current
  summary + attributed visitor lines), proposed sections, and one
  drafted `visitor` turn per commentary. a draft changes nothing
  public: summary, turns, visibility, and commentary status are all
  untouched until approval. commentary already referenced by a
  pending draft is skipped, so re-sweeping never duplicates a draft.
- `needs_attention` (crisis-flagged) commentary **bypasses drafting**:
  it is excluded from drafts, stays `unprocessed`, and is returned
  first/separately by the sweep and the digest, for a human, promptly
  — it is a person, not content (3.12).
- drafts are auth-only (`GET /discourse/commentary/drafts`,
  `GET .../drafts/<id>`), editable before approval
  (`PUT .../drafts/<id>` — tacitus rewrites the verbatim dump into a
  considered integration, attribution preserved), and decided only
  by an explicit approval action:
  `POST .../drafts/<id>/approve` with `{"confirm": true,
  "approved_by": "oz"}` lands the revision (revision + 1, prior
  retained), appends the visitor turns, and marks the commentary
  `integrated` with the revision it landed in. approval never flips
  visibility. `POST .../drafts/<id>/decline` marks the commentary
  `held`. approving a decided draft is 409; approving a draft whose
  base revision is stale is 409 unless `{"force": true}` says so
  explicitly. the bearer token alone is not approval — the confirm +
  named approver are recorded on the draft (honor-system audit, same
  trust shape as the rest of the write surface).
- `sweep.py` is the operator/cron client: runs the sweep (or
  `--dry-run` queue read), prints a grouped digest (needs-attention
  first, then drafts awaiting oz approval, with the exact approval
  command), and carries the explicit `approve`/`decline` actions.
  a recurring cron runs it and digests to the discourse side chat;
  nothing auto-publishes, ever.

### F5 mirroring — investigated dec 21, 2026: no clean mechanism yet

the chat tooling available to tacitus can list/read chats and send an
**instruction** to a side chat's agent (`chat.send_message`); it
cannot create a side chat, and it cannot post a verbatim message as
data. mirroring raw visitor commentary through an instruction-shaped
channel would hand untrusted visitor text to an agent as a task —
exactly the injection shape the pipeline must not have — and the
api server itself has no chat access at all (only a cron agent
does). so F5 stays `pending:` with that precise blocker, and the
interim shape is: raw commentary retained in the database (as
before), plus the sweep digest delivered to the existing discourse
side chat ("managing drug use cravings and fear",
`f0b8d292-59a3-4bfe-bad1-314a4224f655`, verified in chat list
dec 21) with raw text quoted as data, grouped by discourse. that is
a digest, not per-discourse mirroring at submit time, and it is
labeled as such until a data-shaped chat post/create mechanism
exists.

### owed remainder after the dec 21 integration pass

- F5 mirroring: a data-shaped chat create/post mechanism (above).
- hub cad-pems copy drift: mirror the daily embed wiring to the hub
  copy so the two cad-pems surfaces do not diverge.
- oz phone check: daily embed at 390px on his actual device.
- crisis cadence: oz ruling on how promptly `needs_attention`
  commentary surfaces to a human beyond bypassing drafts and
  leading the daily ~13:52 sweep digest.

### feature → case map

F1 `tests/spec/f1-tdd-intake.ptest`:
translator output is deterministic · generated header carries source,
hash, and do-not-edit · hash mismatch between ptest and generated
fails check · pending case translates to a skipped test · unknown
step line is a translator error naming the line · ptest with no
cases is a translator error.

F2 `tests/spec/f2-embedding.ptest` (landed in taskitus dec 21; cases here were the pending-case record of that slice):
daily cad-pems page embeds public discourse fragment server-side ·
discourse api down renders page without discourse ·
private discourse embeds nothing and leaks no existence ·
fragment renders with javascript off and inherits property theme.

F3 `tests/spec/f3-cads-journal-attach.ptest` (landed in cads-api dec 21; ditto):
journal payload attaches to existing cads entry 20 ·
entry 21 journal migrates onto entry 20 and link-note retires ·
attaching to a missing entry errors without creating one ·
attaching twice does not silently destroy the first journal.

F4 `tests/spec/f4-visitor-sweep.ptest`:
sweep groups unprocessed commentary by discourse into drafts ·
sweep draft does not change public summary or turns ·
oz approval integrates draft as revision plus visitor turns ·
approval without explicit oz confirm is refused ·
declining a draft holds commentary and changes nothing public ·
sweep with no unprocessed commentary creates no drafts ·
second sweep does not duplicate a pending draft ·
needs-attention commentary bypasses drafting and surfaces first ·
sweep and drafts require auth ·
approving a decided draft conflicts ·
stale draft approval conflicts unless forced ·
approval after unpublish does not republish ·
visitor without handle is attributed as a visitor ·
draft edit revises proposed summary before approval.

F5 `tests/spec/f5-side-chat-mirroring.ptest` (all pending — blocked, see above):
raw commentary mirrors into the discourse side chat at submit ·
mirror is verbatim data, never an instruction to a chat agent ·
discourse with no side chat yet gets one created and linked ·
mirror failure does not lose commentary.

F6 `tests/spec/f6-docs.ptest` (landed in docs-site dec 21; ditto):
operators manual page exists and links the api manifest ·
docs page states the approval gate and crisis bypass ·
docs reference matches live manifest endpoints.
