"""Read-only source comparison. Reports aggregate counts, never bytes or offsets.

Only reads provenance-pinned public JSON/source files supplied by the operator.
Does not import upstream modules, create replacement records, access firmware or
a camera, or establish hardware compatibility.
"""
import argparse
import ast
import hashlib
import json
import re
from pathlib import Path

WORDS = 1500
RGB = Path(__file__).resolve().parent
NAMES = ("zve_default", "a6700_default", "a6700_native", "fx30_native")


def checked_bytes(path, expected_sha):
    data = path.read_bytes()
    actual = hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
    if actual != expected_sha:
        raise ValueError(f"git blob identity mismatch: {path.name}")
    return data


def words(encoded):
    if not isinstance(encoded, str) or not re.fullmatch(r"[0-9a-fA-F]{6000}", encoded):
        raise ValueError("expected 3000-byte picture record as hexadecimal")
    return tuple(encoded[i:i+4].lower() for i in range(0, len(encoded), 4))


def side_records(design):
    result = {}
    for p in design["patches"]:
        if p.get("kind") != "R":
            continue
        note = p.get("note", "")
        side = "L" if note.startswith("left ") else "R" if note.startswith("right ") else None
        if side is None or side in result:
            raise ValueError("missing or ambiguous picture record orientation")
        result[side] = (words(p["old"]), words(p["new"]))
    if set(result) != {"L", "R"}:
        raise ValueError("expected exactly two picture records")
    return result


def differences(a, b):
    if len(a) != WORDS or len(b) != WORDS:
        raise ValueError("record length mismatch")
    return {i for i, (x, y) in enumerate(zip(a, b)) if x != y}


def compare(designs):
    parsed = {name: side_records(designs[name]) for name in NAMES}
    result = {}
    for side in ("L", "R"):
        (zs, zd), (as_, ad), (ans, an), (fs, fn) = (parsed[n][side] for n in NAMES)
        stock_cross = differences(zs, as_)
        default_cross = differences(zd, ad)
        native_delta = differences(ad, an)
        a_changes, f_changes = differences(ans, an), differences(fs, fn)
        result[side] = {
            "words_per_record": WORDS,
            "zve_vs_a6700_stock_differing_words": len(stock_cross),
            "zve_vs_a6700_default_differing_words": len(default_cross),
            "cross_body_difference_positions_unchanged": stock_cross == default_cross,
            "a6700_default_vs_native_differing_words": len(native_delta),
            "native_delta_overlap_with_zve_stock_differences": len(native_delta & stock_cross),
            "a6700_native_stock_matches_a6700_default_stock": not differences(as_, ans),
            "a6700_vs_fx30_native_differing_words": len(differences(an, fn)),
            "a6700_vs_fx30_stock_differing_words": len(differences(ans, fs)),
            "a6700_native_changed_words_from_stock": len(a_changes),
            "fx30_native_changed_words_from_stock": len(f_changes),
            "native_change_masks_equal": a_changes == f_changes,
            "native_same_change_values_count": sum(an[i] == fn[i] for i in a_changes & f_changes),
        }
    return result


def structural_ast_digest(data):
    tree = ast.parse(data)
    if (tree.body and isinstance(tree.body[0], ast.Expr)
            and isinstance(tree.body[0].value, ast.Constant)
            and isinstance(tree.body[0].value.value, str)):
        tree.body.pop(0)  # only module-level docstring; comments/source locations absent from AST
    return hashlib.sha256(ast.dump(tree, include_attributes=False).encode()).hexdigest()


def make_report(input_dir, manifest):
    designs = {}
    for item in manifest["designs"]:
        name = item["key"]
        data = checked_bytes(input_dir / (name + ".json"), item["git_blob_sha1"])
        d = json.loads(data)
        if d.get("design") != item["design"]:
            raise ValueError("unexpected design identifier")
        designs[name] = d
    if set(designs) != set(NAMES):
        raise ValueError("required designs missing")
    modules = {}
    for item in manifest["source_modules"]:
        key = item["key"]
        data = checked_bytes(input_dir / key, item["git_blob_sha1"])
        name = Path(key).name
        modules.setdefault(name, {})[str(Path(key).parent)] = structural_ast_digest(data)
    return {
        "scope": "Static aggregate comparison of published artifacts, not a firmware port or proof of hardware operation.",
        "record_comparison": compare(designs),
        "module_ast_comparison": {
            name: {"variant_count": len(v), "structural_ast_equal": len(set(v.values())) == 1}
            for name, v in sorted(modules.items())
        },
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs", type=Path, required=True,
                   help="directory with exact artifacts named by reference_manifest_v0.3.json keys")
    args = p.parse_args()
    manifest = json.loads((RGB / "reference_manifest_v0.3.json").read_text())
    print(json.dumps(make_report(args.inputs, manifest), indent=2))


if __name__ == "__main__":
    main()
