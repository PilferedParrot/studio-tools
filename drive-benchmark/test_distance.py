from statistics import mean, median
import unittest
from distance import check_render, generated, sections, sensitivity


class TestDrive(unittest.TestCase):
    def test_frame_median_reversal(self):
        a,b = (list(generated(x)) for x in (False,True))
        self.assertEqual(median(t for _,t in a)-median(t for _,t in b), -4)
        self.assertTrue(sensitivity(a,b,0,50)[2])
        self.assertFalse(sensitivity(a,a,0,50)[2])
        for width in (5,10):
            deltas = [x-y for x,y in zip(sections(a,0,50,width), sections(b,0,50,width))]
            self.assertGreater(min(deltas),0)
            self.assertAlmostEqual(mean(deltas),5.2)

    def test_residual_within_bin_bias(self):
        # Compress the same five regions into just one 10 m section.
        a,b = ([(int(x*2)/10,t) for x,t in generated(v)] for v in (False,True))
        self.assertEqual(sections(a,0,10)[0]-sections(b,0,10)[0],-4)
        self.assertAlmostEqual(mean(sections(a,0,10,2))-mean(sections(b,0,10,2)),5.2)

    def test_boundary(self):
        self.assertEqual(sections([(22099.9,3),(22100,5),(22110,6),(22120,7)],22100,22120),[5,6])

    def test_gaps_reverse_and_bad_time(self):
        for data in ([(1,1)],[(12,2),(1,1)],[(1,0),(11,1)],[(1,1),(11,float('nan'))]):
            with self.assertRaises(ValueError):
                sections(data,0,20)

    def test_render_counts(self):
        def log(n):
            return f'--pt-bounces=2\nworld appearance: path tracing on, {n} bounces, 1 spp\n'
        for counts in ([2,2,3,2], [3]*4):
            with self.assertRaises(ValueError):
                for count in counts:
                    check_render(log(count),2)
        self.assertIn('2 bounces',check_render(log(2),2))
        for text in ('--pt-bounces=2',log(2)+log(3),log('?')):
            with self.assertRaises(ValueError):
                check_render(text,2)


if __name__ == '__main__':
    unittest.main()
