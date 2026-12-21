import json
import unittest
from recovery.recovery_model import (COMPONENTS, SITE_IDS, CHECKS, assess,
                                     blank_evidence, interruption, matrix, _unique_pairs)


def complete():
    item = blank_evidence()
    for phase in ("baseline", "post"):
        item[phase].update(body_id="test-body", firmware_id="test-fw",
                           configuration_id="test-profile", observation_id=phase,
                           artifact_id=phase + "-artifact")
    item["checks"] = dict.fromkeys(CHECKS, "match")
    item["new_sites"] = dict.fromkeys(SITE_IDS, "match")
    item["upstream_ready"] = True
    return item


class RecoveryTests(unittest.TestCase):
    def test_blank_and_ready(self):
        item = blank_evidence()
        item["upstream_ready"] = True
        self.assertEqual(assess(item)["decision"], "HOLD_MISSING_EVIDENCE")

    def test_complete_is_review_only(self):
        result = assess(complete())
        self.assertEqual(result["decision"], "DOCUMENTED_BASELINE_MATCH_FOR_REVIEW")
        self.assertFalse(result["hardware_authorization"])
        self.assertFalse(result["evidence_authenticated"])

    def test_not_ready_blocks_pending_review(self):
        item = complete()
        item["upstream_ready"] = False
        self.assertEqual(assess(item)["decision"], "HOLD_MISMATCH")

    def test_missing_site(self):
        item = complete()
        del item["new_sites"][SITE_IDS[-1]]
        self.assertEqual(assess(item)["missing"], ["new_sites." + SITE_IDS[-1]])

    def test_readiness_does_not_override_mismatch(self):
        item = complete()
        item["new_sites"][SITE_IDS[0]] = "mismatch"
        self.assertEqual(assess(item)["decision"], "HOLD_MISMATCH")

    def test_wrong_body_and_reused_artifact(self):
        item = complete()
        item["post"]["body_id"] = "other"
        item["post"]["artifact_id"] = item["baseline"]["artifact_id"]
        self.assertEqual(set(assess(item)["mismatches"]), {"context.body_id", "reused.artifact_id"})

    def test_cleanup_unknown(self):
        item = complete()
        item["checks"]["service_cleanup_independently_confirmed"] = "unknown"
        self.assertEqual(assess(item)["decision"], "HOLD_MISSING_EVIDENCE")

    def test_extra_or_invalid_fields(self):
        item = complete()
        item["new_sites"]["unknown_site"] = "match"
        with self.assertRaises(ValueError):
            assess(item)
        item = complete()
        item["checks"][CHECKS[0]] = True
        with self.assertRaises(ValueError):
            assess(item)

    def test_duplicate_evidence_key(self):
        with self.assertRaises(ValueError):
            json.loads('{"a":1,"a":2}', object_pairs_hook=_unique_pairs)

    def test_interrupted_forward(self):
        item = interruption("forward", 2, "lost_reply")
        self.assertEqual(list(item["abstract_state"].values())[:4],
                         ["candidate", "candidate", "unknown", "baseline"])

    def test_inverse_local_undo_can_leave_candidate(self):
        item = interruption("inverse", 3, "local_undo_ack")
        self.assertEqual(item["abstract_state"][COMPONENTS[3]], "candidate")
        self.assertFalse(item["all_abstract_components_baseline"])

    def test_first_refusal_not_proof(self):
        item = interruption("forward", 0, "refused_before_write")
        self.assertTrue(item["all_abstract_components_baseline"])
        self.assertFalse(item["whole_camera_baseline_proved"])

    def test_matrix_exhaustive_by_model(self):
        cases = matrix()
        self.assertEqual(len(cases), 56)
        self.assertEqual(sum("unknown" in c["abstract_state"].values() for c in cases), 28)
        self.assertEqual(sum(c["all_abstract_components_baseline"] for c in cases), 2)
        self.assertFalse(any(c["whole_camera_baseline_proved"] for c in cases))


if __name__ == "__main__":
    unittest.main()
