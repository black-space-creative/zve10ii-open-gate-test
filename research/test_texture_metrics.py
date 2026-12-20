import unittest
import numpy as np
from texture_metrics import check_patch, flat_metrics, texture_metrics, compare


class TextureTests(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(1220)
        self.noise=rng.normal(0,0.02,size=(64,32,32,3))
        self.flat=np.full(self.noise.shape,0.5)
        self.noisy=self.flat+self.noise

    def test_constant_is_zero_noise_and_undefined_correlation(self):
        r=flat_metrics(self.flat)
        for ch in ("Y","Cb","Cr"):
            self.assertEqual(r[ch]["temporal_rms"],0)
            self.assertEqual(r[ch]["adjacent_frame_difference_rms"],0)
            self.assertIsNone(r[ch]["lag1_residual_correlation"])

    def test_noise_magnitude_recovers_known_signal(self):
        m=flat_metrics(self.noisy)
        self.assertAlmostEqual(m["Y"]["temporal_rms"],0.02,delta=0.001)

    def test_temporal_smoothing_reduces_difference_and_increases_correlation(self):
        smooth=self.flat+(self.noise+np.roll(self.noise,1,axis=0))/2
        a,b=flat_metrics(self.noisy)["Y"],flat_metrics(smooth)["Y"]
        self.assertLess(b["adjacent_frame_difference_rms"],a["adjacent_frame_difference_rms"])
        self.assertGreater(b["lag1_residual_correlation"],a["lag1_residual_correlation"]+0.3)

    def test_texture_proxy_detects_synthetic_checkerboard_softening(self):
        yy,xx=np.indices((32,32))
        a=self.flat.copy()
        a[:,:,:,0]=0.5+0.15*((xx+yy)%2*2-1)
        b=a.copy()
        b[:,:,:,0]=(a[:,:,:,0]+np.roll(a[:,:,:,0],1,axis=2))/2
        self.assertGreater(texture_metrics(a)["luma_neighbor_difference_rms"],0.29)
        self.assertEqual(texture_metrics(b)["luma_neighbor_difference_rms"],0)

    def test_rejects_bad_shape_and_values(self):
        for a in (self.flat[:3],self.flat[:,:,:,0],self.flat+1,self.flat*np.nan):
            with self.assertRaises(ValueError):
                check_patch(a)

    def test_shape_match_is_required(self):
        with self.assertRaises(ValueError):
            compare(self.flat,self.flat,self.flat[:,:16],self.flat)

    def test_comparison_has_no_quality_verdict(self):
        r=compare(self.flat,self.flat,self.noisy,self.flat)
        self.assertIn("not pure detail",r["scope"])
        self.assertGreater(r["candidate"]["flat"]["Y"]["temporal_rms"],r["stock"]["flat"]["Y"]["temporal_rms"])


if __name__=="__main__":
    unittest.main()
