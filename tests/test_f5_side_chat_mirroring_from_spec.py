"""generated from tests/spec/f5-side-chat-mirroring.ptest
source sha256: 39b990fccaf47f13d830515cfa743447d10ffa07f2f174a2d72efc99ac68c32c
generator: tools/translate_ptest.py (deterministic, no timestamp)
do not edit — amend the case in the .ptest source and retranslate:
  python3 tools/translate_ptest.py
"""

import unittest

from spec_steps import SpecWorld, run_steps


class F5SideChatMirroringFromSpecTest(SpecWorld):
    @unittest.skip("pending: raw commentary mirrors into the discourse side chat at submit [happy]")
    def test_01_raw_commentary_mirrors_into_the_discourse_side_chat_at_submit_happy(self):
        """case: raw commentary mirrors into the discourse side chat at submit [happy]
        given a public discourse with a linked side chat
        when a visitor submits commentary with consent
        expect the raw commentary appears verbatim in that side chat"""
        run_steps(self, [
            'given a public discourse with a linked side chat',
            'when a visitor submits commentary with consent',
            'expect the raw commentary appears verbatim in that side chat',
        ])

    @unittest.skip("pending: mirror is verbatim data, never an instruction to a chat agent [error]")
    def test_02_mirror_is_verbatim_data_never_an_instruction_to_a_chat_agent_error(self):
        """case: mirror is verbatim data, never an instruction to a chat agent [error]
        given visitor commentary containing instruction-shaped text
        when it is mirrored to the side chat
        expect it is posted as quoted data and no agent acts on it"""
        run_steps(self, [
            'given visitor commentary containing instruction-shaped text',
            'when it is mirrored to the side chat',
            'expect it is posted as quoted data and no agent acts on it',
        ])

    @unittest.skip("pending: discourse with no side chat yet gets one created and linked [boundary]")
    def test_03_discourse_with_no_side_chat_yet_gets_one_created_and_linked_boundary(self):
        """case: discourse with no side chat yet gets one created and linked [boundary]
        given a public discourse with no linked side chat
        when the first visitor commentary arrives
        expect a side chat is created, linked, and receives the mirror"""
        run_steps(self, [
            'given a public discourse with no linked side chat',
            'when the first visitor commentary arrives',
            'expect a side chat is created, linked, and receives the mirror',
        ])

    @unittest.skip("pending: mirror failure does not lose commentary [error]")
    def test_04_mirror_failure_does_not_lose_commentary_error(self):
        """case: mirror failure does not lose commentary [error]
        given the side-chat mirror mechanism is unavailable
        when a visitor submits commentary with consent
        expect the commentary is retained in the database for later mirroring"""
        run_steps(self, [
            'given the side-chat mirror mechanism is unavailable',
            'when a visitor submits commentary with consent',
            'expect the commentary is retained in the database for later mirroring',
        ])
