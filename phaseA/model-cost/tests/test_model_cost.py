"""Tests for model_cost.py pure functions. Stdlib only, no network,
no model calls, no config files, no secrets."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from model_cost import (  # noqa: E402
    AGENT_PASS_MAX_INPUT_PER_M, AGENT_PASS_MAX_OUTPUT_PER_M,
    DEEP_BUDGET_SECONDS, MAX_RETRIES, allowance_window_remaining,
    budget_exceeded, classify_model_error, estimate_cost,
    is_model_in_agent_pass, job_cost, over_budget, parse_usage,
    preflight_model, should_retry, step_budgets,
)


class TestClassify(unittest.TestCase):
    def test_402_not_in_plan_never_retries(self):
        # The exact failure seen 2026-11-29 for gemini-3.8-flash.
        r = classify_model_error(402, "'gemini-3.8-flash' isn't included "
                                 "in your current subscription (Agent Pass).")
        self.assertEqual(r["kind"], "not_in_plan")
        self.assertFalse(r["retry"])

    def test_429_never_retries(self):
        r = classify_model_error(429, "rate_limited")
        self.assertEqual(r["kind"], "rate_limited")
        self.assertFalse(r["retry"])

    def test_empty_content_is_a_result_not_a_retry(self):
        # The free-model cliff failure: empty content twice, no retry loop.
        r = classify_model_error(None, "Model returned empty content (no usable text).")
        self.assertEqual(r["kind"], "empty_content")
        self.assertFalse(r["retry"])

    def test_transient_5xx_may_retry_once(self):
        r = classify_model_error(503, "Service Unavailable")
        self.assertEqual(r["kind"], "transient")
        self.assertTrue(r["retry"])

    def test_timeout_is_transient(self):
        r = classify_model_error(None, "timed out after 120s")
        self.assertEqual(r["kind"], "transient")

    def test_400_never_retries(self):
        self.assertFalse(classify_model_error(400, "bad request")["retry"])


class TestRetryBudget(unittest.TestCase):
    def test_one_retry_max(self):
        self.assertTrue(should_retry("transient", 1))
        self.assertFalse(should_retry("transient", 2))
        self.assertFalse(should_retry("transient", 3))

    def test_only_transient_retries(self):
        for kind in ("not_in_plan", "rate_limited", "empty_content",
                     "bad_request", "unknown"):
            self.assertFalse(should_retry(kind, 1), kind)
        self.assertEqual(MAX_RETRIES, 1)


class TestBudgets(unittest.TestCase):
    def test_step_budgets_fit_inside_300s(self):
        b = step_budgets()
        self.assertLessEqual(sum(b.values()), DEEP_BUDGET_SECONDS)
        self.assertEqual(DEEP_BUDGET_SECONDS, 300)

    def test_no_model_scoring_step_in_budget(self):
        # Satellite model scoring was removed as an evidence step.
        self.assertNotIn("satellite-scoring", step_budgets())
        self.assertNotIn("candidate-verification-model", step_budgets())

    def test_budget_exceeded(self):
        self.assertTrue(budget_exceeded(300))
        self.assertTrue(budget_exceeded(301))
        self.assertFalse(budget_exceeded(299))

    def test_over_budget(self):
        self.assertTrue(over_budget(1.00, 1.00))
        self.assertFalse(over_budget(0.99, 1.00))


class TestCost(unittest.TestCase):
    def test_estimate_cost_with_2x_boost(self):
        # GLM 5.3 Flash boost: allowance charge is half the list cost.
        c = estimate_cost(1_000_000, 1_000_000, 0.20, 1.00, boost=2.0)
        self.assertEqual(c["list_cost_usd"], 1.20)
        self.assertEqual(c["allowance_charge_usd"], 0.60)

    def test_estimate_cost_no_boost(self):
        c = estimate_cost(500_000, 100_000, 0.20, 1.00, boost=1.0)
        self.assertEqual(c["list_cost_usd"], 0.20)

    def test_estimate_cost_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            estimate_cost(-1, 0, 0.20, 1.00)
        with self.assertRaises(ValueError):
            estimate_cost(0, 0, 0.20, 1.00, boost=0)

    def test_job_cost_sums_calls(self):
        total = job_cost([
            estimate_cost(1000, 300, 0.20, 1.00, boost=2.0),
            estimate_cost(2000, 500, 0.20, 1.00, boost=2.0),
        ])
        self.assertEqual(total["calls"], 2)
        self.assertAlmostEqual(total["list_cost_usd"], 0.0014, places=6)

    def test_parse_usage_present(self):
        u = parse_usage({"usage": {"prompt_tokens": 1200,
                                   "completion_tokens": 300,
                                   "total_tokens": 1500}})
        self.assertEqual(u, {"prompt_tokens": 1200, "completion_tokens": 300,
                             "total_tokens": 1500})

    def test_parse_usage_missing(self):
        # Current call_model discards usage entirely: this is the gap.
        self.assertIsNone(parse_usage({}))
        self.assertIsNone(parse_usage({"choices": []}))

    def test_allowance_window(self):
        self.assertEqual(allowance_window_remaining(2.50, 1.00), 1.50)
        self.assertEqual(allowance_window_remaining(2.50, 3.00), 0.0)


class TestPassMembership(unittest.TestCase):
    def test_named_included(self):
        self.assertTrue(is_model_in_agent_pass("gpt-5.6-luna"))
        self.assertTrue(is_model_in_agent_pass("mimo-v2.5-pro"))

    def test_price_rule_boundary_inclusive(self):
        self.assertTrue(is_model_in_agent_pass(
            "some-cheap-model", AGENT_PASS_MAX_INPUT_PER_M,
            AGENT_PASS_MAX_OUTPUT_PER_M))

    def test_price_rule_excludes_expensive(self):
        self.assertFalse(is_model_in_agent_pass(
            "some-model", 0.21, 1.00))
        self.assertFalse(is_model_in_agent_pass(
            "some-model", 0.20, 1.01))

    def test_known_excluded(self):
        # Proven 2026-11-29, plus the same family by the public rule.
        for m in ("gemini-3.8-flash", "claude-sonnet-5.5",
                  "gpt-6-luna", "glm-5.3"):
            self.assertFalse(is_model_in_agent_pass(m), m)

    def test_unknown_without_price_data(self):
        self.assertIsNone(is_model_in_agent_pass("unlisted-model"))

    def test_preflight_blocks_unconfirmed(self):
        ok, _ = preflight_model("gemini-3.8-flash")
        self.assertFalse(ok)
        ok, _ = preflight_model("unlisted-model")
        self.assertFalse(ok)
        ok, _ = preflight_model("gpt-5.6-luna")
        self.assertTrue(ok)


if __name__ == "__main__":
    unittest.main()
