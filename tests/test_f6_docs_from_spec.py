"""generated from tests/spec/f6-docs.ptest
source sha256: 444b6a69b19af3eac706a128225087987dfe066f862a5298f348f8d58c6d6b40
generator: tools/translate_ptest.py (deterministic, no timestamp)
do not edit — amend the case in the .ptest source and retranslate:
  python3 tools/translate_ptest.py
"""

import unittest

from spec_steps import SpecWorld, run_steps


class F6DocsFromSpecTest(SpecWorld):
    @unittest.skip("pending: operators manual page exists and links the api manifest [happy]")
    def test_01_operators_manual_page_exists_and_links_the_api_manifest_happy(self):
        """case: operators manual page exists and links the api manifest [happy]
        given the docs site is live
        when the discourse operators page is requested
        expect it renders and links the discourse api manifest"""
        run_steps(self, [
            'given the docs site is live',
            'when the discourse operators page is requested',
            'expect it renders and links the discourse api manifest',
        ])

    @unittest.skip("pending: docs page states the approval gate and crisis bypass [boundary]")
    def test_02_docs_page_states_the_approval_gate_and_crisis_bypass_boundary(self):
        """case: docs page states the approval gate and crisis bypass [boundary]
        given the discourse operators page
        when oz reads the visitor commentary section
        expect it states nothing publishes without oz approval
        expect it states crisis commentary bypasses the sweep batch"""
        run_steps(self, [
            'given the discourse operators page',
            'when oz reads the visitor commentary section',
            'expect it states nothing publishes without oz approval',
            'expect it states crisis commentary bypasses the sweep batch',
        ])

    @unittest.skip("pending: docs reference matches live manifest endpoints [error]")
    def test_03_docs_reference_matches_live_manifest_endpoints_error(self):
        """case: docs reference matches live manifest endpoints [error]
        given the live discourse manifest endpoint list
        when the docs reference is checked against it
        expect every manifest endpoint appears in the docs reference"""
        run_steps(self, [
            'given the live discourse manifest endpoint list',
            'when the docs reference is checked against it',
            'expect every manifest endpoint appears in the docs reference',
        ])
