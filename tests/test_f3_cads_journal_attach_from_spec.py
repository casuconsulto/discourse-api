"""generated from tests/spec/f3-cads-journal-attach.ptest
source sha256: 8b982d0060c79b3f13a163b2e1545631b8ab32ceace8a8086a279cde1a7b8d67
generator: tools/translate_ptest.py (deterministic, no timestamp)
do not edit — amend the case in the .ptest source and retranslate:
  python3 tools/translate_ptest.py
"""

import unittest

from spec_steps import SpecWorld, run_steps


class F3CadsJournalAttachFromSpecTest(SpecWorld):
    @unittest.skip("pending: journal payload attaches to existing cads entry 20 [happy]")
    def test_01_journal_payload_attaches_to_existing_cads_entry_20_happy(self):
        """case: journal payload attaches to existing cads entry 20 [happy]
        given cads entry 20 exists with no journal payload
        when a journal payload is attached to entry 20 through the api
        expect entry 20 carries the journal and no new entry is created"""
        run_steps(self, [
            'given cads entry 20 exists with no journal payload',
            'when a journal payload is attached to entry 20 through the api',
            'expect entry 20 carries the journal and no new entry is created',
        ])

    @unittest.skip("pending: entry 21 journal migrates onto entry 20 and link-note retires [happy]")
    def test_02_entry_21_journal_migrates_onto_entry_20_and_link_note_retires_happy(self):
        """case: entry 21 journal migrates onto entry 20 and link-note retires [happy]
        given entry 21 holds the journal for entry 20 via a link note
        when the migration runs
        expect the journal lives on entry 20 and the link-note hack is gone"""
        run_steps(self, [
            'given entry 21 holds the journal for entry 20 via a link note',
            'when the migration runs',
            'expect the journal lives on entry 20 and the link-note hack is gone',
        ])

    @unittest.skip("pending: attaching to a missing entry errors without creating one [error]")
    def test_03_attaching_to_a_missing_entry_errors_without_creating_one_error(self):
        """case: attaching to a missing entry errors without creating one [error]
        given no cads entry exists with id 999999
        when a journal payload is attached to entry 999999
        expect an error response and still no entry 999999"""
        run_steps(self, [
            'given no cads entry exists with id 999999',
            'when a journal payload is attached to entry 999999',
            'expect an error response and still no entry 999999',
        ])

    @unittest.skip("pending: attaching twice does not silently destroy the first journal [boundary]")
    def test_04_attaching_twice_does_not_silently_destroy_the_first_journal_boundary(self):
        """case: attaching twice does not silently destroy the first journal [boundary]
        given cads entry 20 already carries a journal payload
        when a second journal payload is attached to entry 20
        expect the first journal is retained or the attach is refused explicitly"""
        run_steps(self, [
            'given cads entry 20 already carries a journal payload',
            'when a second journal payload is attached to entry 20',
            'expect the first journal is retained or the attach is refused explicitly',
        ])
