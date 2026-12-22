# discourse — history / design notes

notes moved out of the README in the newcomer readme pass. the design
record proper is `../SPEC.md`; this file keeps the dated operational
edges that used to sit in the README.

## honest edges (as recorded dec 21, 2026)

- visitor commentary sweep: unprocessed commentary is grouped by
  discourse into stored integration drafts (proposed summary +
  visitor turns); tacitus (oz's ai agent) may edit a draft, only oz's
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
  level; wiring a property to fetch-and-include it is per-property
  work.
- public redaction follows the cleared-names discipline shared with
  oz's check-in tracker (cads): a short cleared list in `redact.py`
  may be named; everyone else known to the system becomes a role.

debate scores points. discourse records what the friction produced.
