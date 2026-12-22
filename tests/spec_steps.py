"""Step registry for tests/spec/*.ptest cases (tdd-process SPEC 7.3).

fixtures implemented once per subject: generated tests run each
given/when/expect line through STEPS by exact text. an unimplemented
line is a translator error, not a silent skip. temp db, ephemeral
port, dummy token — never prod.
"""

import hashlib
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import uuid
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import app  # noqa: E402
import translate_ptest as translator  # noqa: E402

TOKEN = "test-token-not-a-secret"


class SpecWorld(unittest.TestCase):
    """One throwaway discourse api instance per generated test class."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        os.environ["DISCOURSE_DB"] = str(Path(cls.tmp.name) / "spec.db")
        os.environ["DISCOURSE_WRITE_TOKEN"] = TOKEN
        os.environ["DISCOURSE_COMMENTARY_RATE"] = "1000"
        app.connect().close()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.tmp.cleanup()

    def setUp(self):
        self.state = {}

    # helpers ---------------------------------------------------------
    def req(self, method, path, payload=None, token=None):
        url = f"http://127.0.0.1:{self.port}{path}"
        data = json.dumps(payload).encode() if payload is not None else None
        r = urllib.request.Request(url, data=data, method=method)
        if data:
            r.add_header("Content-Type", "application/json")
        if token:
            r.add_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def jreq(self, method, path, payload=None, token=None):
        code, body = self.req(method, path, payload, token)
        return code, json.loads(body) if body else {}

    def make_discourse(self, public=True, summary="base summary"):
        sid = "spec-" + uuid.uuid4().hex[:10]
        code, body = self.jreq("POST", "/discourse", {
            "property": "spec", "subject_type": "page", "subject_id": sid,
            "title": f"spec discourse {sid}", "status": "open",
            "summary_md": summary,
            "turns": [{"speaker": "oz", "kind": "position",
                       "beat": "beat one", "text_md": "oz angle"}],
        }, TOKEN)
        self.assertEqual(code, 201, body)
        d = body["recorded"]
        if public:
            code, body = self.jreq(
                "POST", f"/discourse/{d['id']}/publish", {}, TOKEN)
            self.assertEqual(code, 200, body)
        return d

    def submit(self, discourse_id, text, handle="visitor-one"):
        payload = {"text": text, "consent": True}
        if handle:
            payload["handle"] = handle
        code, body = self.jreq(
            "POST", f"/discourse/{discourse_id}/commentary", payload)
        self.assertEqual(code, 201, body)
        return body["recorded"]["id"]

    def public_view(self, discourse_id):
        code, body = self.jreq("GET", f"/discourse/{discourse_id}.json")
        return code, body

    def snapshot(self, discourse_id):
        code, body = self.public_view(discourse_id)
        self.assertEqual(code, 200, body)
        code, turns = self.jreq(
            "GET", f"/discourse/{discourse_id}/turns.json")
        self.assertEqual(code, 200, turns)
        return {"summary_md": body["summary_md"],
                "revision": body["revision"], "turns": turns["turns"]}

    def queue(self, status="unprocessed"):
        code, body = self.jreq(
            "GET", f"/discourse/commentary/queue?status={status}",
            token=TOKEN)
        self.assertEqual(code, 200, body)
        return body["commentary"]

    def sweep(self):
        code, body = self.jreq("POST", "/discourse/commentary/sweep", {},
                               TOKEN)
        self.state["sweep_code"] = code
        self.state["sweep"] = body
        return code, body

    def swept_draft(self, commentary_text="a visitor angle worth keeping",
                    handle="visitor-one"):
        d = self.make_discourse()
        cid = self.submit(d["id"], commentary_text, handle)
        self.state["before"] = self.snapshot(d["id"])
        code, body = self.sweep()
        self.assertEqual(code, 200, body)
        mine = [x for x in body["drafts"] if x["discourse_id"] == d["id"]]
        self.assertEqual(len(mine), 1, body)
        self.state.update(discourse=d, commentary_id=cid, draft=mine[0])
        return d, cid, mine[0]

    def approve(self, draft_id, payload=None):
        if payload is None:
            payload = {"confirm": True, "approved_by": "oz"}
        code, body = self.jreq(
            "POST", f"/discourse/commentary/drafts/{draft_id}/approve",
            payload, TOKEN)
        self.state["approve_code"] = code
        self.state["approve"] = body
        return code, body


def run_steps(world, lines):
    for line in lines:
        step = STEPS.get(line)
        if step is None:  # translator validates; this is the backstop
            raise AssertionError(f"unknown step: {line!r}")
        step(world)


# -- F1 translator steps ------------------------------------------------

_SAMPLE = """subject: sample
feature: F1 tdd-intake

case: sample case [happy]
given a thing
when it happens
expect it worked
"""


def _f1_source(w):
    w.state["source"] = _SAMPLE


def _f1_render_twice(w):
    path = ROOT / "tests" / "spec" / "f1-tdd-intake.ptest"
    w.state["renders"] = [translator.render(path, w.state["source"],
                                            known_steps=None)
                          for _ in range(2)]


def _f1_render_once(w):
    path = ROOT / "tests" / "spec" / "f1-tdd-intake.ptest"
    try:
        w.state["rendered"] = translator.render(path, w.state["source"],
                                                known_steps=None)
        w.state["error"] = None
    except translator.PtestError as exc:
        w.state["rendered"] = ""
        w.state["error"] = exc


STEPS = {
    "given a ptest source with one executable case": _f1_source,
    "when the translator renders it twice": _f1_render_twice,
    "when the translator renders it": _f1_render_once,
    "expect both renders are byte-identical":
        lambda w: w.assertEqual(w.state["renders"][0],
                                w.state["renders"][1]),
    "expect the header names the source path and its sha256":
        lambda w: (w.assertIn("tests/spec/f1-tdd-intake.ptest",
                              w.state["rendered"]),
                   w.assertIn(hashlib.sha256(
                       w.state["source"].encode()).hexdigest(),
                       w.state["rendered"])),
    "expect the header says do not edit":
        lambda w: w.assertIn("do not edit", w.state["rendered"]),
    "given a translated ptest source in a temp tree":
        lambda w: _f1_temp_tree(w),
    "when the ptest source changes without retranslating":
        lambda w: _f1_tamper(w),
    "expect translation check reports a hash mismatch":
        lambda w: w.assertTrue(
            any("mismatch" in p for p in w.state["problems"]),
            w.state["problems"]),
    "given a ptest source with one pending case":
        lambda w: w.state.update(source=_SAMPLE.replace(
            "case:", "pending: case:")),
    "expect the generated test is skipped as pending":
        lambda w: w.assertIn('@unittest.skip("pending: sample case',
                             w.state["rendered"]),
    "given a ptest source with an unimplemented step line":
        lambda w: w.state.update(source=_SAMPLE),
    "when the translator renders it with step validation":
        lambda w: _f1_unknown_step(w),
    "expect a translator error naming the unknown step":
        lambda w: w.assertIn("given a thing", str(w.state["error"])),
    "given a ptest source with only a subject header":
        lambda w: w.state.update(source="subject: nothing else\n"),
    "expect a translator error saying no cases":
        lambda w: w.assertIn("no cases", str(w.state["error"])),
}


def _f1_temp_tree(w):
    tmp = tempfile.TemporaryDirectory()
    w.addCleanup(tmp.cleanup)
    root = Path(tmp.name)
    (root / "tests" / "spec").mkdir(parents=True)
    src = root / "tests" / "spec" / "sample.ptest"
    src.write_text(_SAMPLE)
    saved = (translator.ROOT, translator.SPEC_DIR, translator.TESTS_DIR)
    translator.ROOT = root
    translator.SPEC_DIR = root / "tests" / "spec"
    translator.TESTS_DIR = root / "tests"
    w.addCleanup(lambda: setattr(translator, "ROOT", saved[0]) or
                  setattr(translator, "SPEC_DIR", saved[1]) or
                  setattr(translator, "TESTS_DIR", saved[2]))
    problems = translator.translate_all()
    w.assertEqual(problems, [])
    w.state["temp_source"] = src


def _f1_tamper(w):
    src = w.state["temp_source"]
    src.write_text(src.read_text().replace("it worked", "it worked well"))
    w.state["problems"] = translator.translate_all(check=True)


def _f1_unknown_step(w):
    path = ROOT / "tests" / "spec" / "f1-tdd-intake.ptest"
    try:
        translator.render(path, w.state["source"], known_steps=set())
        w.state["error"] = None
    except translator.PtestError as exc:
        w.state["error"] = exc
    w.assertIsNotNone(w.state["error"])


# the no-cases case reuses the validation step shape
STEPS["when the translator renders it with step validation"] = \
    _f1_unknown_step


# -- F4 sweep steps ------------------------------------------------------

def _given_two_discourses(w):
    pair = []
    for i in (1, 2):
        d = w.make_discourse()
        cid = w.submit(d["id"], f"angle for discourse {i}",
                       handle=f"visitor-{i}")
        pair.append((d, cid))
    w.state["pair"] = pair


def _expect_grouped(w):
    w.assertEqual(w.state["sweep_code"], 200, w.state["sweep"])
    by_discourse = {x["discourse_id"]: x
                    for x in w.state["sweep"]["drafts"]}
    for d, cid in w.state["pair"]:
        w.assertIn(d["id"], by_discourse)
        w.assertEqual(by_discourse[d["id"]]["commentary_ids"], [cid])


def _given_one_commentary(w):
    d = w.make_discourse()
    cid = w.submit(d["id"], "a visitor angle worth keeping")
    w.state.update(discourse=d, commentary_id=cid,
                   before=w.snapshot(d["id"]))


def _expect_public_unchanged(w):
    now = w.snapshot(w.state["discourse"]["id"])
    w.assertEqual(now["summary_md"], w.state["before"]["summary_md"])
    w.assertEqual(now["revision"], w.state["before"]["revision"])


STEPS.update({
    "given two public discourses each with unprocessed visitor commentary":
        _given_two_discourses,
    "when the sweep runs": lambda w: w.sweep(),
    "expect one draft per discourse grouping only its own commentary":
        _expect_grouped,
    "given a public discourse with unprocessed visitor commentary":
        _given_one_commentary,
    "expect the sweep created a draft for that discourse":
        lambda w: (w.assertEqual(w.state["sweep_code"], 200,
                                 w.state["sweep"]),
                   w.assertIn(w.state["discourse"]["id"],
                              [x["discourse_id"]
                               for x in w.state["sweep"]["drafts"]])),
    "expect the public summary and revision are unchanged":
        _expect_public_unchanged,
    "expect no visitor turn is public yet":
        lambda w: w.assertEqual(
            [t for t in w.snapshot(w.state["discourse"]["id"])["turns"]
             if t["kind"] == "visitor"], []),
    "expect the commentary is still unprocessed":
        lambda w: w.assertIn(w.state["commentary_id"],
                             [c["id"] for c in w.queue()]),
    "given a swept draft awaiting approval": lambda w: w.swept_draft(),
    "when oz explicitly approves the draft":
        lambda w: w.approve(w.state["draft"]["id"]),
    "expect the summary revision increments with visitor attribution":
        lambda w: _expect_integrated_summary(w),
    "expect a visitor turn is appended":
        lambda w: _expect_visitor_turn(w),
    "expect the commentary is integrated at the new revision":
        lambda w: _expect_integrated_commentary(w),
    "when approval is attempted without explicit oz confirm":
        lambda w: w.approve(w.state["draft"]["id"], {}),
    "expect the approval is refused and nothing is integrated":
        lambda w: (w.assertIn(w.state["approve_code"], (400, 403)),
                   _expect_public_unchanged(w),
                   w.assertIn(w.state["commentary_id"],
                              [c["id"] for c in w.queue()])),
    "when oz explicitly declines the draft":
        lambda w: _decline(w),
    "expect the commentary is held":
        lambda w: w.assertIn(w.state["commentary_id"],
                             [c["id"] for c in w.queue("held")]),
    "given a public discourse with no visitor commentary":
        lambda w: w.state.update(discourse=w.make_discourse()),
    "expect no draft is created for that discourse":
        lambda w: (w.assertEqual(w.state["sweep_code"], 200),
                   w.assertNotIn(
                       w.state["discourse"]["id"],
                       [x["discourse_id"]
                        for x in w.state["sweep"]["drafts"]])),
    "when the sweep runs again": lambda w: w.sweep(),
    "expect no second draft covers the same commentary":
        lambda w: _expect_no_duplicate(w),
    "given a public discourse with crisis-flagged and ordinary commentary":
        lambda w: _given_crisis(w),
    "expect needs-attention commentary is surfaced separately first":
        lambda w: _expect_crisis_surfaced(w),
    "expect no draft contains the crisis-flagged commentary":
        lambda w: w.assertTrue(all(
            w.state["crisis_id"] not in x["commentary_ids"]
            for x in w.state["sweep"]["drafts"])),
    "expect the crisis-flagged commentary stays unprocessed":
        lambda w: w.assertIn(w.state["crisis_id"],
                             [c["id"] for c in w.queue()]),
    "when the sweep and draft list are requested without auth":
        lambda w: w.state.update(
            noauth=[w.jreq("POST", "/discourse/commentary/sweep", {})[0],
                    w.jreq("GET", "/discourse/commentary/drafts")[0]]),
    "expect both are refused with 401":
        lambda w: w.assertEqual(w.state["noauth"], [401, 401]),
    "given a draft oz already approved": lambda w: _given_approved(w),
    "when oz approves the same draft again":
        lambda w: w.approve(w.state["draft"]["id"]),
    "expect a 409 conflict and no second revision":
        lambda w: (w.assertEqual(w.state["approve_code"], 409),
                   w.assertEqual(
                       w.snapshot(w.state["discourse"]["id"])["revision"],
                       w.state["before"]["revision"] + 1)),
    "given a swept draft whose discourse was revised after the sweep":
        lambda w: _given_stale(w),
    "when oz approves the stale draft without force":
        lambda w: w.approve(w.state["draft"]["id"]),
    "expect a 409 conflict and nothing is integrated":
        lambda w: (w.assertEqual(w.state["approve_code"], 409),
                   w.assertIn(w.state["commentary_id"],
                              [c["id"] for c in w.queue()])),
    "when oz approves the stale draft with force":
        lambda w: w.approve(w.state["draft"]["id"],
                            {"confirm": True, "approved_by": "oz",
                             "force": True}),
    "expect the draft integrates at a new revision":
        lambda w: (w.assertEqual(w.state["approve_code"], 200,
                                 w.state["approve"]),
                   w.assertIn(w.state["commentary_id"],
                              [c["id"] for c in w.queue("integrated")])),
    "given a swept draft whose discourse was unpublished after the sweep":
        lambda w: _given_unpublished(w),
    "expect the draft integrates and the discourse stays private":
        lambda w: _expect_stays_private(w),
    "given a public discourse with unprocessed commentary and no handle":
        lambda w: _given_no_handle(w),
    "when the sweep runs and oz explicitly approves the draft":
        lambda w: _sweep_and_approve(w),
    "expect the visitor turn speaker is a visitor":
        lambda w: w.assertEqual(
            [t["speaker"] for t in
             w.snapshot(w.state["discourse"]["id"])["turns"]
             if t["kind"] == "visitor"], ["a visitor"]),
    "when tacitus edits the draft proposed summary":
        lambda w: _edit_draft(w),
    "expect the stored draft carries the edited summary":
        lambda w: _expect_edited(w),
    "expect the public summary is still unchanged":
        _expect_public_unchanged,
})


def _expect_integrated_summary(w):
    w.assertEqual(w.state["approve_code"], 200, w.state["approve"])
    now = w.snapshot(w.state["discourse"]["id"])
    w.assertEqual(now["revision"], w.state["before"]["revision"] + 1)
    w.assertIn("visitor-one", now["summary_md"])
    w.assertIn("a visitor angle worth keeping", now["summary_md"])


def _expect_visitor_turn(w):
    turns = w.snapshot(w.state["discourse"]["id"])["turns"]
    visitors = [t for t in turns if t["kind"] == "visitor"]
    w.assertEqual(len(visitors), 1)
    w.assertEqual(visitors[0]["speaker"], "visitor-one")
    w.assertIn("a visitor angle worth keeping", visitors[0]["text_md"])


def _expect_integrated_commentary(w):
    integrated = [c for c in w.queue("integrated")
                  if c["id"] == w.state["commentary_id"]]
    w.assertEqual(len(integrated), 1)
    w.assertEqual(integrated[0]["integrated_revision"],
                   w.state["before"]["revision"] + 1)


def _decline(w):
    code, body = w.jreq(
        "POST",
        f"/discourse/commentary/drafts/{w.state['draft']['id']}/decline",
        {"confirm": True, "decided_by": "oz"}, TOKEN)
    w.assertEqual(code, 200, body)


def _expect_no_duplicate(w):
    w.assertEqual(w.state["sweep_code"], 200, w.state["sweep"])
    covering = [x for x in w.state["sweep"]["drafts"]
                if w.state["commentary_id"] in x["commentary_ids"]]
    w.assertEqual(covering, [])
    code, body = w.jreq("GET", "/discourse/commentary/drafts", token=TOKEN)
    w.assertEqual(code, 200, body)
    pending = [x for x in body["drafts"]
               if w.state["commentary_id"] in x["commentary_ids"]
               and x["status"] == "draft"]
    w.assertEqual(len(pending), 1)


def _given_crisis(w):
    d = w.make_discourse()
    ordinary = w.submit(d["id"], "an ordinary visitor angle")
    crisis = w.submit(d["id"], "i want to die and need help",
                      handle="visitor-two")
    w.state.update(discourse=d, commentary_id=ordinary, crisis_id=crisis)


def _expect_crisis_surfaced(w):
    w.assertEqual(w.state["sweep_code"], 200, w.state["sweep"])
    surfaced = w.state["sweep"].get("needs_attention") or []
    w.assertTrue(surfaced, w.state["sweep"])
    w.assertEqual(surfaced[0]["id"], w.state["crisis_id"])


def _given_approved(w):
    w.swept_draft()
    code, body = w.approve(w.state["draft"]["id"])
    w.assertEqual(code, 200, body)


def _given_stale(w):
    d, _cid, _draft = w.swept_draft()
    code, body = w.jreq("PUT", f"/discourse/{d['id']}",
                        {"summary_md": "oz revised this meanwhile"}, TOKEN)
    w.assertEqual(code, 200, body)


def _given_unpublished(w):
    d, _cid, _draft = w.swept_draft()
    code, body = w.jreq("POST", f"/discourse/{d['id']}/unpublish", {},
                        TOKEN)
    w.assertEqual(code, 200, body)


def _expect_stays_private(w):
    w.assertEqual(w.state["approve_code"], 200, w.state["approve"])
    code, _body = w.public_view(w.state["discourse"]["id"])
    w.assertEqual(code, 404)
    code, body = w.jreq(
        "GET", f"/discourse/{w.state['discourse']['id']}.json", token=TOKEN)
    w.assertEqual(code, 200)
    w.assertEqual(body["visibility"], "private")
    w.assertIn("visitor-one", body["summary_md"])


def _given_no_handle(w):
    d = w.make_discourse()
    cid = w.submit(d["id"], "anonymous angle", handle=None)
    w.state.update(discourse=d, commentary_id=cid,
                   before=w.snapshot(d["id"]))


def _sweep_and_approve(w):
    code, body = w.sweep()
    w.assertEqual(code, 200, body)
    mine = [x for x in body["drafts"]
            if x["discourse_id"] == w.state["discourse"]["id"]]
    w.assertEqual(len(mine), 1, body)
    w.state["draft"] = mine[0]
    w.approve(mine[0]["id"])


def _edit_draft(w):
    code, body = w.jreq(
        "PUT", f"/discourse/commentary/drafts/{w.state['draft']['id']}",
        {"proposed_summary_md": "base summary, plus a considered "
                                "visitor integration."}, TOKEN)
    w.assertEqual(code, 200, body)
    w.state["edit"] = body


def _expect_edited(w):
    code, body = w.jreq(
        "GET", f"/discourse/commentary/drafts/{w.state['draft']['id']}",
        token=TOKEN)
    w.assertEqual(code, 200, body)
    w.assertIn("considered visitor integration",
              body["draft"]["proposed_summary_md"])
