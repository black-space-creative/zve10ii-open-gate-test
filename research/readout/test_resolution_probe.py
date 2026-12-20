import unittest
import numpy as np
from readout import resolution_probe as r


def chart(w,h,sx,sy,offset=(0,0)):
    points=[]
    for fx in (.1,.5,.9):
        for fy in (.1,.5,.9):
            px,py=w*fx,h*fy
            points.append([(px-offset[0])/sx,(py-offset[1])/sy,px,py])
    return dict(width=w,height=h,markers=points)


def sinusoid(n,cycles,amp=.2,axis="x"):
    x=(np.arange(n)+.5)/n
    img=np.tile(.5+amp*np.cos(2*np.pi*cycles*x+.3),(24,1))
    return img if axis=="x" else img.T


def upscale(p,n):
    old=(np.arange(p.shape[1])+.5)/p.shape[1]
    new=(np.arange(n)+.5)/n
    return np.stack([np.interp(new,old,row) for row in p])


class ResolutionTests(unittest.TestCase):
    def test_ideal_open_gate(self):
        out=r.compare_geometry(chart(3840,2160,10,10),chart(3840,2560,10,10))
        self.assertAlmostEqual(out["estimated_relative_horizontal_field"],1)
        self.assertAlmostEqual(out["estimated_relative_vertical_field"],2560/2160)
        self.assertAlmostEqual(out["relative_vertical_stretch"],1)
        self.assertTrue(out["affine_quality_both"])

    def test_stretch_distinguished_from_coverage(self):
        out=r.compare_geometry(chart(3840,2160,10,10),chart(3840,2560,10,10*2560/2160))
        self.assertAlmostEqual(out["estimated_relative_vertical_field"],1)
        self.assertAlmostEqual(out["relative_vertical_stretch"],2560/2160)

    def test_geometry_rejects_bad_markers(self):
        s=chart(3840,2160,10,10)
        with self.assertRaises(ValueError):r.geometry(s["markers"][:3],3840,2160)
        wrong=[m.copy() for m in s["markers"]]
        wrong[0][2]=-1
        with self.assertRaises(ValueError):r.geometry(wrong,3840,2160)
        dup=s["markers"]+[s["markers"][0]]
        with self.assertRaises(ValueError):r.geometry(dup,3840,2160)

    def test_known_modulation_x_and_y(self):
        for axis in ("x","y"):
            out=r.patch_signal(sinusoid(128,12,.2,axis),axis,12)
            self.assertAlmostEqual(out["fundamental_over_dc"],.4,places=12)
            self.assertLess(out["residual_rms_over_dc"],1e-12)

    def test_higher_sampling_vs_negative_control(self):
        stock=sinusoid(80,45)
        candidate=sinusoid(128,45)
        out=r.compare_pattern(stock,upscale(stock,128),candidate,"x",45)
        self.assertTrue(out["pattern_outside_conservative_stock_band"])
        self.assertIsNone(out["stock"]["fundamental_over_dc"])
        self.assertGreater(out["candidate_minus_upscale_fundamental_over_dc"],.2)

    def test_no_false_gain_upscaled_only(self):
        stock=sinusoid(80,15)
        control=upscale(stock,128)
        out=r.compare_pattern(stock,control,control,"x",15)
        self.assertEqual(out["candidate_minus_upscale_fundamental_over_dc"],0)
        self.assertFalse(out["pattern_outside_conservative_stock_band"])

    def test_reject_mismatch_and_unsafe_band(self):
        s=sinusoid(80,12);u=upscale(s,128)
        with self.assertRaises(ValueError):r.compare_pattern(s,u,u[:,:100],"x",12)
        with self.assertRaises(ValueError):r.compare_pattern(s,u,u,"x",64)
        with self.assertRaises(ValueError):r.patch_signal(np.zeros((24,80)),"x",10)
        with self.assertRaises(ValueError):r.patch_signal(s,"bad",10)


if __name__=="__main__":unittest.main()
