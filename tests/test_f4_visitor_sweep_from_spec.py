"""generated from tests/spec/f4-visitor-sweep.ptest
source sha256: 71722ac405cf969b12f38912cb4b86bc164cda489c6d3432becbafbf1d5ee85c
generator: tools/translate_ptest.py (deterministic, no timestamp)
do not edit — amend the case in the .ptest source and retranslate:
  python3 tools/translate_ptest.py
"""

import unittest

from spec_steps import SpecWorld, run_steps


class F4VisitorSweepFromSpecTest(SpecWorld):
    def test_01_sweep_groups_unprocessed_commentary_by_discourse_into_drafts_happy(self):
        """case: sweep groups unprocessed commentary by discourse into drafts [happy]
        given two public discourses each with unprocessed visitor commentary
        when the sweep runs
        expect one draft per discourse grouping only its own commentary"""
        run_steps(self, [
            'given two public discourses each with unprocessed visitor commentary',
            'when the sweep runs',
            'expect one draft per discourse grouping only its own commentary',
        ])

    def test_02_sweep_draft_does_not_change_public_summary_or_turns_happy(self):
        """case: sweep draft does not change public summary or turns [happy]
        given a public discourse with unprocessed visitor commentary
        when the sweep runs
        expect the sweep created a draft for that discourse
        expect the public summary and revision are unchanged
        expect no visitor turn is public yet
        expect the commentary is still unprocessed"""
        run_steps(self, [
            'given a public discourse with unprocessed visitor commentary',
            'when the sweep runs',
            'expect the sweep created a draft for that discourse',
            'expect the public summary and revision are unchanged',
            'expect no visitor turn is public yet',
            'expect the commentary is still unprocessed',
        ])

    def test_03_oz_approval_integrates_draft_as_revision_plus_visitor_turns_happy(self):
        """case: oz approval integrates draft as revision plus visitor turns [happy]
        given a swept draft awaiting approval
        when oz explicitly approves the draft
        expect the summary revision increments with visitor attribution
        expect a visitor turn is appended
        expect the commentary is integrated at the new revision"""
        run_steps(self, [
            'given a swept draft awaiting approval',
            'when oz explicitly approves the draft',
            'expect the summary revision increments with visitor attribution',
            'expect a visitor turn is appended',
            'expect the commentary is integrated at the new revision',
        ])

    def test_04_approval_without_explicit_oz_confirm_is_refused_error(self):
        """case: approval without explicit oz confirm is refused [error]
        given a swept draft awaiting approval
        when approval is attempted without explicit oz confirm
        expect the approval is refused and nothing is integrated"""
        run_steps(self, [
            'given a swept draft awaiting approval',
            'when approval is attempted without explicit oz confirm',
            'expect the approval is refused and nothing is integrated',
        ])

    def test_05_declining_a_draft_holds_commentary_and_changes_nothing_public_boundary(self):
        """case: declining a draft holds commentary and changes nothing public [boundary]
        given a swept draft awaiting approval
        when oz explicitly declines the draft
        expect the commentary is held
        expect the public summary and revision are unchanged"""
        run_steps(self, [
            'given a swept draft awaiting approval',
            'when oz explicitly declines the draft',
            'expect the commentary is held',
            'expect the public summary and revision are unchanged',
        ])

    def test_06_sweep_with_no_unprocessed_commentary_creates_no_drafts_boundary(self):
        """case: sweep with no unprocessed commentary creates no drafts [boundary]
        given a public discourse with no visitor commentary
        when the sweep runs
        expect no draft is created for that discourse"""
        run_steps(self, [
            'given a public discourse with no visitor commentary',
            'when the sweep runs',
            'expect no draft is created for that discourse',
        ])

    def test_07_second_sweep_does_not_duplicate_a_pending_draft_boundary(self):
        """case: second sweep does not duplicate a pending draft [boundary]
        given a swept draft awaiting approval
        when the sweep runs again
        expect no second draft covers the same commentary"""
        run_steps(self, [
            'given a swept draft awaiting approval',
            'when the sweep runs again',
            'expect no second draft covers the same commentary',
        ])

    def test_08_needs_attention_commentary_bypasses_drafting_and_surfaces_first_crisis(self):
        """case: needs-attention commentary bypasses drafting and surfaces first [crisis]
        given a public discourse with crisis-flagged and ordinary commentary
        when the sweep runs
        expect needs-attention commentary is surfaced separately first
        expect no draft contains the crisis-flagged commentary
        expect the crisis-flagged commentary stays unprocessed"""
        run_steps(self, [
            'given a public discourse with crisis-flagged and ordinary commentary',
            'when the sweep runs',
            'expect needs-attention commentary is surfaced separately first',
            'expect no draft contains the crisis-flagged commentary',
            'expect the crisis-flagged commentary stays unprocessed',
        ])

    def test_09_sweep_and_drafts_require_auth_error(self):
        """case: sweep and drafts require auth [error]
        given a public discourse with unprocessed visitor commentary
        when the sweep and draft list are requested without auth
        expect both are refused with 401"""
        run_steps(self, [
            'given a public discourse with unprocessed visitor commentary',
            'when the sweep and draft list are requested without auth',
            'expect both are refused with 401',
        ])

    def test_10_approving_a_decided_draft_conflicts_error(self):
        """case: approving a decided draft conflicts [error]
        given a draft oz already approved
        when oz approves the same draft again
        expect a 409 conflict and no second revision"""
        run_steps(self, [
            'given a draft oz already approved',
            'when oz approves the same draft again',
            'expect a 409 conflict and no second revision',
        ])

    def test_11_stale_draft_approval_conflicts_unless_forced_error(self):
        """case: stale draft approval conflicts unless forced [error]
        given a swept draft whose discourse was revised after the sweep
        when oz approves the stale draft without force
        expect a 409 conflict and nothing is integrated
        when oz approves the stale draft with force
        expect the draft integrates at a new revision"""
        run_steps(self, [
            'given a swept draft whose discourse was revised after the sweep',
            'when oz approves the stale draft without force',
            'expect a 409 conflict and nothing is integrated',
            'when oz approves the stale draft with force',
            'expect the draft integrates at a new revision',
        ])

    def test_12_approval_after_unpublish_does_not_republish_boundary(self):
        """case: approval after unpublish does not republish [boundary]
        given a swept draft whose discourse was unpublished after the sweep
        when oz explicitly approves the draft
        expect the draft integrates and the discourse stays private"""
        run_steps(self, [
            'given a swept draft whose discourse was unpublished after the sweep',
            'when oz explicitly approves the draft',
            'expect the draft integrates and the discourse stays private',
        ])

    def test_13_visitor_without_handle_is_attributed_as_a_visitor_boundary(self):
        """case: visitor without handle is attributed as a visitor [boundary]
        given a public discourse with unprocessed commentary and no handle
        when the sweep runs and oz explicitly approves the draft
        expect the visitor turn speaker is a visitor"""
        run_steps(self, [
            'given a public discourse with unprocessed commentary and no handle',
            'when the sweep runs and oz explicitly approves the draft',
            'expect the visitor turn speaker is a visitor',
        ])

    def test_14_draft_edit_revises_proposed_summary_before_approval_happy(self):
        """case: draft edit revises proposed summary before approval [happy]
        given a swept draft awaiting approval
        when tacitus edits the draft proposed summary
        expect the stored draft carries the edited summary
        expect the public summary is still unchanged"""
        run_steps(self, [
            'given a swept draft awaiting approval',
            'when tacitus edits the draft proposed summary',
            'expect the stored draft carries the edited summary',
            'expect the public summary is still unchanged',
        ])
