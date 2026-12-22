"""generated from tests/spec/f1-tdd-intake.ptest
source sha256: 44776cc524c47c7561fe4492fc4eccb085ba788fdae5f733aa97a12e64e26ebb
generator: tools/translate_ptest.py (deterministic, no timestamp)
do not edit — amend the case in the .ptest source and retranslate:
  python3 tools/translate_ptest.py
"""

import unittest

from spec_steps import SpecWorld, run_steps


class F1TddIntakeFromSpecTest(SpecWorld):
    def test_01_translator_output_is_deterministic_happy(self):
        """case: translator output is deterministic [happy]
        given a ptest source with one executable case
        when the translator renders it twice
        expect both renders are byte-identical"""
        run_steps(self, [
            'given a ptest source with one executable case',
            'when the translator renders it twice',
            'expect both renders are byte-identical',
        ])

    def test_02_generated_header_carries_source_hash_and_do_not_edit_happy(self):
        """case: generated header carries source, hash, and do-not-edit [happy]
        given a ptest source with one executable case
        when the translator renders it
        expect the header names the source path and its sha256
        expect the header says do not edit"""
        run_steps(self, [
            'given a ptest source with one executable case',
            'when the translator renders it',
            'expect the header names the source path and its sha256',
            'expect the header says do not edit',
        ])

    def test_03_hash_mismatch_between_ptest_and_generated_fails_check_error(self):
        """case: hash mismatch between ptest and generated fails check [error]
        given a translated ptest source in a temp tree
        when the ptest source changes without retranslating
        expect translation check reports a hash mismatch"""
        run_steps(self, [
            'given a translated ptest source in a temp tree',
            'when the ptest source changes without retranslating',
            'expect translation check reports a hash mismatch',
        ])

    def test_04_pending_case_translates_to_a_skipped_test_boundary(self):
        """case: pending case translates to a skipped test [boundary]
        given a ptest source with one pending case
        when the translator renders it
        expect the generated test is skipped as pending"""
        run_steps(self, [
            'given a ptest source with one pending case',
            'when the translator renders it',
            'expect the generated test is skipped as pending',
        ])

    def test_05_unknown_step_line_is_a_translator_error_naming_the_line_error(self):
        """case: unknown step line is a translator error naming the line [error]
        given a ptest source with an unimplemented step line
        when the translator renders it with step validation
        expect a translator error naming the unknown step"""
        run_steps(self, [
            'given a ptest source with an unimplemented step line',
            'when the translator renders it with step validation',
            'expect a translator error naming the unknown step',
        ])

    def test_06_ptest_with_no_cases_is_a_translator_error_boundary(self):
        """case: ptest with no cases is a translator error [boundary]
        given a ptest source with only a subject header
        when the translator renders it
        expect a translator error saying no cases"""
        run_steps(self, [
            'given a ptest source with only a subject header',
            'when the translator renders it',
            'expect a translator error saying no cases',
        ])
