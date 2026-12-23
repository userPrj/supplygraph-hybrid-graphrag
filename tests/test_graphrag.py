"""Automated verification tests for SupplyGraph Hybrid GraphRAG System."""
from __future__ import annotations
import unittest
from app.retriever import HybridGraphRAGEngine


class TestHybridGraphRAG(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = HybridGraphRAGEngine()

    def test_multi_hop_customs_hold_finds_secondary_supplier(self) -> None:
        res = self.engine.query(
            "Which secondary supplier mitigates a customs hold disrupting Plant B?",
            mode="hybrid_graph",
        )
        self.assertEqual(res["status"], "grounded")
        doc_ids = [r["doc_id"] for r in res["results"]]
        self.assertIn("CTR-2026-05", doc_ids)
        self.assertGreater(len(res["subgraph_triples"]), 0)

    def test_exact_clause_lookup_returns_inline_citation(self) -> None:
        res = self.engine.query("What is the cure period under clause 4.2 for Apex Precision Components?")
        self.assertEqual(res["status"], "grounded")
        self.assertIn("[CTR-2026-01 §4.2]", res["citations"])

    def test_out_of_domain_query_triggers_abstention(self) -> None:
        res = self.engine.query("What is our corporate cryptocurrency treasury policy for Mars cargo?")
        self.assertEqual(res["status"], "abstained")
        self.assertEqual(res["citations"], [])

    def test_soc2_policy_escalation_links_vp_procurement(self) -> None:
        res = self.engine.query("If a vendor has a SOC 2 exception, who must approve their renewal?")
        self.assertEqual(res["status"], "grounded")
        entities_in_graph = {t["dst"] for t in res["subgraph_triples"]} | {t["src"] for t in res["subgraph_triples"]}
        self.assertIn("VP-PROCUREMENT", entities_in_graph)

    def test_invalid_mode_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            self.engine.query("test query", mode="unsupported_mode")


if __name__ == "__main__":
    unittest.main()
