import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np
from color import color_match as c

M = np.array([[1.05,-.03,-.02],[-.04,1.07,-.03],[.03,-.06,1.03]])
META = dict(domain=c.DOMAIN,source="ZVE10II",reference="S1H",
            neutralized_export=False,illumination_id="synthetic",sony_input_transform="synthetic",
            reference_input_transform="synthetic",resolve_export_settings="synthetic",
            capture_log="synthetic",physical_patch_source="synthetic")


def dataset(matrix=M, hold_matrix=None):
    rng=np.random.default_rng(120)
    rows=[]
    for split,n in (("train",10),("holdout",6)):
        samples=rng.uniform(.03,.55,size=(n,3))
        for take in range(2):
            pair=f"{split}-{take}"
            # Different take-specific exposure and neutral balance.
            gs=np.array([1.05,1,.98])*(1+take*.1)
            gr=np.array([.99,1,1.04])*(1-take*.08)
            local=matrix if split=="train" or hold_matrix is None else hold_matrix
            items=[("gray","anchor",np.full(3,.18),np.full(3,.18)),
                   ("neutral","neutral",np.full(3,.35),np.full(3,.35))]
            items += [(f"{split}-{i}","skin" if i==0 else "color",v,c.apply_matrix(v,local))
                      for i,v in enumerate(samples)]
            for patch,kind,x,y in items:
                raw=np.concatenate([x/gs,y/gr])
                rows.append(dict(split=split,pair_id=pair,patch_id=patch,kind=kind,
                                 **dict(zip(c.RGB_FIELDS,raw))))
    return rows


class ColorTests(unittest.TestCase):
    def test_recovers_known_matrix(self):
        out=c.fit(dataset(),META)
        self.assertEqual(out["status"],"candidate_for_visual_review")
        m=np.array(out["matrix_rows_output_columns_input"])
        np.testing.assert_allclose(m,M,atol=.005)
        np.testing.assert_allclose(m.sum(axis=1),1,atol=1e-12)
        self.assertGreater(out["metrics"]["holdout"]["chromatic"]["relative_improvement"],.9)
        self.assertEqual(out["metrics"]["holdout"]["chromatic"]["count"],12)

    def test_identity_kept(self):
        out=c.fit(dataset(np.eye(3)),META)
        self.assertEqual(out["status"],"hold_keep_identity")
        np.testing.assert_allclose(out["matrix_rows_output_columns_input"],np.eye(3),atol=1e-12)

    def test_heldout_mismatch_rejected(self):
        out=c.fit(dataset(M,np.linalg.inv(M)),META)
        self.assertEqual(out["status"],"hold_keep_identity")
        self.assertLess(out["metrics"]["holdout"]["chromatic"]["relative_improvement"],0)

    def test_neutral_and_signed_hdr(self):
        x=np.array([[.1,.1,.1],[4,4,4],[-.2,.7,2]])
        y=c.apply_matrix(x,M)
        np.testing.assert_allclose(y[:2],x[:2])
        np.testing.assert_allclose(y[2],M@x[2])
        self.assertLess(y[2,0],0)
        self.assertGreater(y[2,2],1)

    def test_invalid_metadata(self):
        for changes in ({"domain":"DI_LOG"},{"reference":"unknown"},{"neutralized_export":True},{"capture_log":""}):
            with self.assertRaises(ValueError): c.fit(dataset(),dict(META,**changes))

    def test_leakage_and_missing(self):
        rows=dataset()
        with self.assertRaises(ValueError): c.fit(rows+[rows[0]],META)
        with self.assertRaises(ValueError): c.fit(rows[:-1],META)
        # Identical patch ID in both splits; rename all repeated holdout instances.
        for r in rows:
            if r["split"]=="holdout" and r["patch_id"]=="holdout-0":
                r["patch_id"]="train-0"
        with self.assertRaises(ValueError): c.fit(rows,META)

    def test_bad_anchor_and_poor_coverage(self):
        rows=dataset()
        rows[0]["sony_r"]=0
        with self.assertRaises(ValueError): c.fit(rows,META)
        rows=dataset()
        for r in rows:
            if r["kind"] in ("color","skin") and r["split"]=="train":
                r.update(sony_r=.18,sony_g=.18,sony_b=.18)
        # All training patches in each take have one chromatic direction at most,
        # but two different take gains may add a second. Force normalized neutrals.
        for r in rows:
            if r["kind"] in ("color","skin") and r["split"]=="train":
                a=next(a for a in rows if a["pair_id"]==r["pair_id"] and a["kind"]=="anchor")
                r.update({f:a[f] for f in c.RGB_FIELDS})
        with self.assertRaises(ValueError): c.fit(rows,META)

    def test_patch_and_sampling(self):
        x=np.zeros((16,16,3))
        x[:]=[-.1,.18,1.8]
        x[1,1]=10
        med,mad=c.patch_rgb(x,(0,0,8,8))
        np.testing.assert_allclose(med,[-.1,.18,1.8])
        np.testing.assert_allclose(mad,0)
        with self.assertRaises(ValueError): c.patch_rgb(x,(9,9,8,8))
        row=dict(split="train",pair_id="a",patch_id="gray",kind="anchor",
                 sony_file="a.exr",reference_file="b.exr")
        for side in ("sony","reference"):
            row.update({f"{side}_{v}":n for v,n in zip(("x","y","w","h"),(0,0,8,8))})
        result=c.sample_rows([row],Path("."),reader=lambda p:x)
        self.assertEqual(result[0]["sony_r"],-.1)
        self.assertEqual(result[0]["reference_b"],1.8)
        with self.assertRaises(ValueError):
            c.sample_rows([row,dict(row,pair_id="b")],Path("."),reader=lambda p:x)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
    def test_float_exr_roundtrip(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"synthetic.exr"
            rgb=np.array([[-.06,.18,4],[.5,-.02,2],[.22,1.5,-.1],[0,0,0]],np.float32).reshape(2,2,3)
            gbr=rgb[:,:,[1,2,0]].transpose(2,0,1).astype("<f4")
            subprocess.run(["ffmpeg","-nostdin","-v","error","-f","rawvideo","-pix_fmt","gbrpf32le",
                            "-s","2x2","-i","pipe:0","-frames:v","1","-c:v","exr","-format","float",str(path)],
                           input=gbr.tobytes(),check=True)
            np.testing.assert_array_equal(c.read_exr(path),rgb)


if __name__=="__main__":
    unittest.main()
