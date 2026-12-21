"""Offline evidence gate and abstract interruption model. No device I/O."""
import argparse
import json
from pathlib import Path

COMPONENTS = ("buffer", "sensor_window", "movie_selector", "sensor_row",
              "output_size", "encoder", "display")
OUTCOMES = ("refused_before_write", "local_undo_ack", "lost_reply", "undo_incomplete")
SITE_IDS = tuple(f"mode_select_{i}" for i in range(1, 5)) + tuple(
    f"row_fix_{i}" for i in range(1, 8))
CHECKS = (
    "complete_error_free_observation",
    "seven_identity_records_verified",
    "all_76_legacy_records_accounted_for",
    "runtime_dependent_records_reviewed_in_matching_context",
    "encoder_spans_match_baseline",
    "persistent_state_matches_baseline",
    "service_cleanup_independently_confirmed",
    "stock_controls_and_restart_behavior",
    "stock_clip_integrity",
    "original_protections_intact",
    "no_unresolved_faults",
    "independent_review",
)
STATUSES = {"match", "mismatch", "unknown"}
CONTEXT_KEYS = {"body_id", "firmware_id", "configuration_id", "observation_id", "artifact_id"}


def blank_evidence():
    return {
        "schema_version": 1,
        "baseline": {k: "" for k in sorted(CONTEXT_KEYS)},
        "post": {k: "" for k in sorted(CONTEXT_KEYS)},
        "upstream_ready": None,  # advisory, deliberately never a substitute for evidence
        "checks": dict.fromkeys(CHECKS, "unknown"),
        "new_sites": dict.fromkeys(SITE_IDS, "unknown"),
    }


def assess(record):
    """Review a manually documented comparison; does not authenticate evidence."""
    if not isinstance(record, dict) or set(record) != set(blank_evidence()):
        raise ValueError("Unexpected or missing top-level fields")
    if type(record["schema_version"]) is not int or record["schema_version"] != 1:
        raise ValueError("Unsupported schema")
    if record["upstream_ready"] is not None and type(record["upstream_ready"]) is not bool:
        raise ValueError("READY must be true, false, or null")
    missing, mismatches = [], []
    if record["upstream_ready"] is False:
        mismatches.append("upstream_not_ready_unresolved")
    for phase in ("baseline", "post"):
        context = record[phase]
        if not isinstance(context, dict) or set(context) != CONTEXT_KEYS:
            raise ValueError(f"Invalid {phase} context")
        for key, value in context.items():
            if not isinstance(value, str):
                raise ValueError(f"Invalid {phase}.{key}")
            if not value.strip():
                missing.append(f"{phase}.{key}")
    for key in ("body_id", "firmware_id", "configuration_id"):
        a, b = record["baseline"][key], record["post"][key]
        if a.strip() and b.strip() and a != b:
            mismatches.append(f"context.{key}")
    for key in ("observation_id", "artifact_id"):
        a, b = record["baseline"][key], record["post"][key]
        if a.strip() and b.strip() and a == b:
            mismatches.append(f"reused.{key}")
    for group, expected in (("checks", CHECKS), ("new_sites", SITE_IDS)):
        items = record[group]
        if not isinstance(items, dict) or set(items) - set(expected):
            raise ValueError(f"Invalid fields in {group}")
        for key in expected:
            status = items.get(key, "unknown")
            if not isinstance(status, str) or status not in STATUSES:
                raise ValueError(f"Invalid evidence status: {group}.{key}")
            if status == "mismatch":
                mismatches.append(f"{group}.{key}")
            elif status == "unknown":
                missing.append(f"{group}.{key}")
    decision = ("HOLD_MISMATCH" if mismatches else
                "HOLD_MISSING_EVIDENCE" if missing else
                "DOCUMENTED_BASELINE_MATCH_FOR_REVIEW")
    return {"decision": decision, "mismatches": mismatches, "missing": missing,
            "upstream_ready_advisory": record["upstream_ready"],
            "hardware_authorization": False, "evidence_authenticated": False}


def interruption(direction, index, outcome):
    """Abstract labels only; order is illustrative, not a camera procedure."""
    if direction not in ("forward", "inverse") or outcome not in OUTCOMES:
        raise ValueError("Invalid scenario")
    if type(index) is not int or not 0 <= index < len(COMPONENTS):
        raise ValueError("Invalid component index")
    start, target = ("baseline", "candidate") if direction == "forward" else ("candidate", "baseline")
    states = dict.fromkeys(COMPONENTS, start)
    for component in COMPONENTS[:index]:
        states[component] = target
    if outcome in ("lost_reply", "undo_incomplete"):
        states[COMPONENTS[index]] = "unknown"
    # Even an acknowledged local undo is not a global evidence comparison.
    return {"direction": direction, "interrupted_component": COMPONENTS[index],
            "outcome": outcome, "abstract_state": states,
            "all_abstract_components_baseline": all(x == "baseline" for x in states.values()),
            "whole_camera_baseline_proved": False}


def matrix():
    return [interruption(d, i, o) for d in ("forward", "inverse")
            for i in range(len(COMPONENTS)) for o in OUTCOMES]


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate evidence key: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("template", "matrix", "assess"))
    parser.add_argument("record", nargs="?")
    args = parser.parse_args()
    if args.operation == "assess":
        if not args.record:
            parser.error("assess requires a local evidence JSON file")
        result = assess(json.loads(Path(args.record).read_text(), object_pairs_hook=_unique_pairs))
    else:
        if args.record:
            parser.error("record only applies to assess")
        result = blank_evidence() if args.operation == "template" else matrix()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
