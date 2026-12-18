import unittest
import numpy as np
import pandas as pd
from core import A, LOG_COLS, encode_log, decode_log, choose_indices

class CoreTests(unittest.TestCase):
    def test_log_roundtrip_preserves_features_and_labels(self):
        train = pd.read_csv(A / 'data/splits/train.csv', nrows=100)
        actual = decode_log(encode_log(train))
        np.testing.assert_allclose(actual[LOG_COLS], train[LOG_COLS], rtol=1e-12, atol=1e-9)
        self.assertTrue(actual.attack_cat.equals(train.attack_cat))
        self.assertTrue(actual.label.equals(train.label))
        self.assertTrue(actual.proto.equals(train.proto))

    def test_rank_larger_is_more_inlier_and_ties_are_stable(self):
        np.testing.assert_array_equal(choose_indices([.2,.8,.8,-1],2,'IF',42), [1,2])

    def test_random_is_reproducible_without_replacement(self):
        a = choose_indices(np.arange(12),5,'random',42)
        np.testing.assert_array_equal(a, choose_indices(np.arange(12),5,'random',42))
        self.assertEqual(len(set(a)),5)
        with self.assertRaises(ValueError): choose_indices([1],2,'IF',42)

if __name__ == '__main__': unittest.main()
