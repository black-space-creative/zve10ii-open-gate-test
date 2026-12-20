import unittest
from benchmark import benchmark_review as b


def ready(*args):
    rows = b.plan(*args)
    for r in rows:
        for f in b.REQUIRED:
            r[f] = "recorded"
        r["frame_rate_exact"] = "24000/1001"
        r["source_clip"] = r["clip_id"] + "/original"
        r["review_master"] = r["clip_id"] + ".mov"
    return rows


def scored(review, value="4"):
    return [dict(r, rating_1_to_5=value) for r in review]


class BenchmarkTests(unittest.TestCase):
    def test_matrix(self):
        rows = b.plan()
        self.assertEqual(len(rows), 54)
        self.assertEqual(b.check_design(rows, completed=False), {"1","2","3"})
        self.assertEqual(len(b.plan(b.CORE+(b.MICRO,))), 72)
        self.assertEqual(len(b.plan(b.CORE,1)), 18)
        self.assertEqual(sum(w for w,_ in b.SCENES.values()),100)

    def test_blind_repeatable(self):
        k, r = b.blind(ready(), 91)
        self.assertEqual((k,r), b.blind(ready(),91))
        self.assertNotEqual(k, b.blind(ready(),92)[0])
        self.assertEqual(len({row["review_id"] for row in k}),54)
        self.assertTrue(all("group" not in row and "clip_id" not in row for row in r))

    def test_invalid_design_and_missing_metadata(self):
        with self.assertRaises(ValueError): b.blind(b.plan(),91)
        with self.assertRaises(ValueError): b.blind(ready()[:-1],91)
        rows=ready()
        rows[1]["source_clip"]=rows[0]["source_clip"]
        with self.assertRaises(ValueError): b.blind(rows,91)
        rows=ready()
        rows[0]["frame_rate_exact"]="24"
        with self.assertRaises(ValueError): b.blind(rows,91)

    def test_summary_scores_and_stock_delta(self):
        key, review = b.blind(ready(), 91)
        labels = {r["review_id"]:r["group"] for r in key}
        ratings = [dict(r, rating_1_to_5="3" if labels[r["review_id"]]=="ZVE10II_stock" else "5") for r in review]
        out = b.summarize(key, ratings)
        self.assertEqual(out["groups"]["S1H_stock"]["weighted_preference_1_to_5"],5)
        self.assertEqual(out["groups"]["ZVE10II_stock"]["weighted_preference_1_to_5"],3)
        self.assertEqual(out["groups"]["BMCC25_stock"]["scenes"]["texture"]["paired_delta_vs_sony"],[2,2,2])

    def test_refuses_partial_duplicate_and_invalid_scores(self):
        k,r=b.blind(ready(), 91)
        s=scored(r)
        for invalid in (s[:-1], s+[s[0]], [dict(s[0], rating_1_to_5="6")]+s[1:], [dict(s[0], scene="wrong")]+s[1:]):
            with self.assertRaises(ValueError): b.summarize(k, invalid)

    def test_pilot_no_weighted_scores(self):
        k,r=b.blind(ready(b.CORE,1), 91)
        result=b.summarize(k,scored(r))
        self.assertEqual(result["design"],"pilot_one_repeat")
        self.assertNotIn("weighted_preference_1_to_5", result["groups"]["S1H_stock"])

if __name__=="__main__": unittest.main()
