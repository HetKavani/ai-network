"""Offline tests for routing capability assertions and service contracts (issue #9)."""

import unittest

from coding_agent.agent import build_coding_agent_card
from orchestrator.intent_parser import _rule_based_fallback_parser
from src.agent import build_agent_card as build_paper_agent_card
from test_intelligent_routing import PORT, TEST_CASES, verify_routing_result
from weather_agent.agent import build_weather_agent_card


class RoutingAssertionTests(unittest.TestCase):
    def test_expected_capabilities_match_parser_and_agent_cards(self):
        skills_by_port = {
            str(PORT): {"general-chat"},
            "8000": {skill.id for skill in build_paper_agent_card().skills},
            "8002": {skill.id for skill in build_coding_agent_card().skills},
            "8004": {skill.id for skill in build_weather_agent_card().skills},
        }

        for label, query, expected_cap, expected_port in TEST_CASES:
            with self.subTest(label=label):
                intent = _rule_based_fallback_parser(query)
                self.assertEqual(intent.capability, expected_cap)
                self.assertIn(expected_cap, skills_by_port[str(expected_port)])
                verify_routing_result(
                    actual_capability=intent.capability,
                    selected_agent_url=f"http://127.0.0.1:{expected_port}",
                    expected_capability=expected_cap,
                    expected_port=expected_port,
                )

    def test_right_agent_with_wrong_skill_fails(self):
        with self.assertRaisesRegex(AssertionError, "Expected capability"):
            verify_routing_result(
                actual_capability="code-debugging",
                selected_agent_url="http://127.0.0.1:8002",
                expected_capability="code-generation",
                expected_port="8002",
            )

        with self.assertRaisesRegex(AssertionError, "Expected capability"):
            verify_routing_result(
                actual_capability="citation-lookup",
                selected_agent_url="http://127.0.0.1:8000",
                expected_capability="paper-search",
                expected_port="8000",
            )

    def test_wrong_port_with_right_skill_fails(self):
        with self.assertRaisesRegex(AssertionError, "Expected port"):
            verify_routing_result(
                actual_capability="code-generation",
                selected_agent_url="http://127.0.0.1:8000",
                expected_capability="code-generation",
                expected_port="8002",
            )
