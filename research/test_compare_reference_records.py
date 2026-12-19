import hashlib
import tempfile
import unittest
from pathlib import Path
from compare_reference_records import checked_bytes, words, differences, side_records, structural_ast_digest, compare


def fake_design(old, new):
    return {"patches": [{"kind": "R", "note": side + " picture", "old": old, "new": new}
                        for side in ("left", "right")]}


class Tests(unittest.TestCase):
    def test_exact_provenance(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"t"
            p.write_bytes(b"abc")
            pin = hashlib.sha1(b"blob 3\0abc").hexdigest()
            self.assertEqual(checked_bytes(p, pin), b"abc")
            p.write_bytes(b"abcd")
            with self.assertRaises(ValueError):
                checked_bytes(p, pin)

    def test_word_validation(self):
        for s in ["", "00"*2999, "GG"*3000, None]:
            with self.assertRaises(ValueError):
                words(s)
        self.assertEqual(len(words("af"*3000)), 1500)

    def test_diff_requires_complete_records(self):
        with self.assertRaises(ValueError):
            differences(("aa",), ("bb",))

    def test_reject_ambiguous_sides(self):
        d = fake_design("00"*3000, "00"*3000)
        d["patches"][1]["note"] = "left duplicate"
        with self.assertRaises(ValueError):
            side_records(d)

    def test_ast_equivalence_not_text_equivalence(self):
        self.assertEqual(structural_ast_digest(b'"""one"""\nx = 3 # hello\n'),
                         structural_ast_digest(b'"""two"""\nx=3\n'))
        self.assertNotEqual(structural_ast_digest(b'x=3'), structural_ast_digest(b'x=4'))

    def test_synthetic_cross_body_comparison(self):
        def rec(values):
            return "".join(values.get(i, "0000") for i in range(1500))
        a_stock, a_default, a_native = rec({}), rec({1:"1111"}), rec({1:"1111", 2:"2222"})
        z_stock, z_default = rec({7:"7777"}), rec({1:"1111", 7:"7777"})
        f_stock, f_native = rec({8:"8888"}), rec({1:"1111", 2:"2222", 8:"8888"})
        designs = {
            "zve_default": fake_design(z_stock,z_default),
            "a6700_default": fake_design(a_stock,a_default),
            "a6700_native": fake_design(a_stock,a_native),
            "fx30_native": fake_design(f_stock,f_native),
        }
        r = compare(designs)["L"]
        self.assertEqual(r["zve_vs_a6700_stock_differing_words"], 1)
        self.assertEqual(r["native_delta_overlap_with_zve_stock_differences"], 0)
        self.assertEqual(r["native_same_change_values_count"], 2)
        self.assertTrue(r["native_change_masks_equal"])


if __name__ == "__main__":
    unittest.main()
