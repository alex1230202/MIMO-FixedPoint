"""Independent checks on the software reference and generated measurements."""
import csv
import unittest
import model as m
import numpy as np


class DetectorTests(unittest.TestCase):
    def test_noiseless_all_labels(self):
        g = np.broadcast_to(np.eye(2),(16,2,2))
        y = m.SYMBOLS
        np.testing.assert_array_equal(m.linear(g,y,0),m.LABELS)
        np.testing.assert_array_equal(m.linear(g,y,.2),m.LABELS)
        np.testing.assert_array_equal(m.metrics(m.words(g,y)).argmin(1),m.LABELS)

    def test_complex_oracle(self):
        for w in (6,8,10,12):
            v = m.vectors(w)
            z = v[:,::2]+1j*v[:,1::2]
            ref = m.float_metrics(z[:,2:].reshape(-1,2,2),z[:,:2])
            np.testing.assert_allclose(m.metrics(v),ref,rtol=1e-12,atol=1e-9)

    def test_distance_width(self):
        for w in (6,8,10,12):
            costs = m.metrics(m.vectors(w))
            self.assertLess(costs.max(),2**(2*w+6))
            self.assertGreaterEqual(costs.min(),0)

    def test_tie_order(self):
        v = np.zeros((1,12),int)
        self.assertEqual(m.metrics(v).argmin(),0)
        with open('results/cases.csv') as f:
            case = next(csv.DictReader(f))
        costs = m.metrics(np.fromstring(case['words'],sep=' ',dtype=int)[None,:])[0]
        self.assertEqual(costs.argmin(),3)
        self.assertEqual(costs[3],costs[6])

    def test_quantizer(self):
        v = np.array([[-5.,-4.,0.,.5/32,1.5/32,4.]])
        q,clip = m.quantize(v,8)
        np.testing.assert_equal(q,[[-128,-128,0,0,2,127]])
        self.assertTrue(clip[0])

    def test_shared_scale(self):
        a = np.random.default_rng(51000).normal(size=(4096,12))
        for w in (6,8):
            q,clip = m.quantize(a,w,'block')
            self.assertFalse(clip.any())
            np.testing.assert_array_equal(m.quantize(a/2,w,'block')[0],q)

    def test_recount(self):
        with open('results/batches.csv') as f:
            records = list(csv.DictReader(f))
        with open('results/summary.csv') as f:
            table = list(csv.DictReader(f))
        self.assertEqual(len(table),120)
        for r in table:
            group = [a for a in records if all(a[k]==r[k] for k in ('method','rho','db'))]
            self.assertEqual(len({a['seed'] for a in group}),16)
            self.assertEqual(int(r['errors']),sum(int(a['errors']) for a in group))
            self.assertEqual(float(r['ber']),int(r['errors'])/262144)


if __name__=='__main__':
    unittest.main()
