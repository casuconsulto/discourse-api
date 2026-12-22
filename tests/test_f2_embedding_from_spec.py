"""generated from tests/spec/f2-embedding.ptest
source sha256: 1aac861a0b140e31766f1e756d1f07f74b07610444631a6bf4ff6d7b58d43eb7
generator: tools/translate_ptest.py (deterministic, no timestamp)
do not edit — amend the case in the .ptest source and retranslate:
  python3 tools/translate_ptest.py
"""

import unittest

from spec_steps import SpecWorld, run_steps


class F2EmbeddingFromSpecTest(SpecWorld):
    @unittest.skip("pending: daily cad-pems page embeds public discourse fragment server-side [happy]")
    def test_01_daily_cad_pems_page_embeds_public_discourse_fragment_server_side_happy(self):
        """case: daily cad-pems page embeds public discourse fragment server-side [happy]
        given a public discourse exists for subject cads/entry/20
        when the daily cad-pems page renders server-side
        expect the discourse fragment is in the html with summary and turns link"""
        run_steps(self, [
            'given a public discourse exists for subject cads/entry/20',
            'when the daily cad-pems page renders server-side',
            'expect the discourse fragment is in the html with summary and turns link',
        ])

    @unittest.skip("pending: discourse api down renders page without discourse [error]")
    def test_02_discourse_api_down_renders_page_without_discourse_error(self):
        """case: discourse api down renders page without discourse [error]
        given the discourse api is stopped or timing out
        when the daily cad-pems page renders server-side
        expect the page renders fine with no discourse and no error surface"""
        run_steps(self, [
            'given the discourse api is stopped or timing out',
            'when the daily cad-pems page renders server-side',
            'expect the page renders fine with no discourse and no error surface',
        ])

    @unittest.skip("pending: private discourse embeds nothing and leaks no existence [error]")
    def test_03_private_discourse_embeds_nothing_and_leaks_no_existence_error(self):
        """case: private discourse embeds nothing and leaks no existence [error]
        given a private discourse exists for the page subject
        when the daily cad-pems page renders server-side
        expect no fragment, placeholder, or count reveals the discourse"""
        run_steps(self, [
            'given a private discourse exists for the page subject',
            'when the daily cad-pems page renders server-side',
            'expect no fragment, placeholder, or count reveals the discourse',
        ])

    @unittest.skip("pending: fragment renders with javascript off and inherits property theme [boundary]")
    def test_04_fragment_renders_with_javascript_off_and_inherits_property_theme_bound(self):
        """case: fragment renders with javascript off and inherits property theme [boundary]
        given a public discourse embedded in a themed property page
        when the page renders with javascript disabled
        expect summary and expandable turns render in the property theme variables"""
        run_steps(self, [
            'given a public discourse embedded in a themed property page',
            'when the page renders with javascript disabled',
            'expect summary and expandable turns render in the property theme variables',
        ])
