"""Regression: a later discrete column must address its own conditional block."""
import os
import unittest
from types import SimpleNamespace
import numpy as np
from ctgan.data_sampler import DataSampler
from ctgan.data_transformer import SpanInfo


class ConditioningTests(unittest.TestCase):
    def setUp(self):
        # Three categories, a continuous mixture encoding, then two categories.
        self.data = np.array([
            [1, 0, 0, .1, 1, 0, 1, 0],
            [0, 1, 0, .2, 0, 1, 0, 1],
            [0, 0, 1, .3, 1, 0, 1, 0],
        ], dtype=float)
        spans = [[SpanInfo(3, 'softmax')], [SpanInfo(1, 'tanh'), SpanInfo(2, 'softmax')], [SpanInfo(2, 'softmax')]]
        self.sampler = DataSampler(self.data, spans, log_frequency=True)
        if not os.environ.get('TEST_UPSTREAM_CONDITIONING'):
            from ctgan_conditioning import install_conditioning_fix
            install_conditioning_fix(SimpleNamespace(_data_sampler=self.sampler))

    def test_second_discrete_column_targets_its_block(self):
        vector = self.sampler.generate_cond_from_condition_column_info({'discrete_column_id': 1, 'value_id': 1}, 3)
        np.testing.assert_array_equal(vector, [[0, 0, 0, 0, 1]] * 3)

    def test_first_discrete_column_still_targets_its_block(self):
        vector = self.sampler.generate_cond_from_condition_column_info({'discrete_column_id': 0, 'value_id': 2}, 2)
        np.testing.assert_array_equal(vector, [[0, 0, 1, 0, 0]] * 2)

    def test_install_does_not_change_training_conditions_or_source_rows(self):
        np.random.seed(42)
        first = DataSampler(self.data, [[SpanInfo(3, 'softmax')], [SpanInfo(1, 'tanh'), SpanInfo(2, 'softmax')], [SpanInfo(2, 'softmax')]], True).sample_condvec(32)
        np.random.seed(42)
        after = self.sampler.sample_condvec(32)
        for expected, actual in zip(first, after):
            np.testing.assert_array_equal(actual, expected)


if __name__ == '__main__':
    unittest.main()
