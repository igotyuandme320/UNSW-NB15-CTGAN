"""Correct CTGAN 0.12.1 named-condition offsets without changing fitted weights.

Upstream's generation helper indexes the never-populated matrix-start array.
Training uses conditional starts correctly. This adapter uses those same starts
for the named sampling request; it never changes a generated attack label.
"""
from types import MethodType
import numpy as np

ADAPTER_VERSION = 'conditional-offset-v1'


def _conditional_vector(self, condition_info, batch):
    col = int(condition_info['discrete_column_id'])
    value = int(condition_info['value_id'])
    if not (0 <= col < self._n_discrete_columns):
        raise ValueError('Invalid discrete column')
    if not (0 <= value < self._discrete_column_n_category[col]):
        raise ValueError('Invalid category in conditional column')
    vector = np.zeros((batch, self._n_categories), dtype='float32')
    vector[:, int(self._discrete_column_cond_st[col]) + value] = 1
    return vector


def install_conditioning_fix(model):
    sampler = model._data_sampler
    cardinalities = sampler._discrete_column_n_category.tolist()
    expected_starts = np.cumsum([0] + cardinalities[:-1])
    np.testing.assert_array_equal(sampler._discrete_column_cond_st, expected_starts)
    audit = {'adapter': ADAPTER_VERSION, 'category_cardinalities': cardinalities,
             'conditional_starts': expected_starts.tolist(),
             'upstream_matrix_starts': sampler._discrete_column_matrix_st.tolist(),
             'training_sampler_modified': False, 'generated_labels_reassigned': False,
             'upstream_source': 'https://github.com/sdv-dev/CTGAN/blob/v0.12.1/ctgan/data_sampler.py'}
    sampler.generate_cond_from_condition_column_info = MethodType(_conditional_vector, sampler)
    transformer = getattr(model, '_transformer', None)
    if transformer is not None:
        rows = []
        for cat in ['Analysis', 'Backdoor', 'Shellcode', 'Worms']:
            info = transformer.convert_column_name_value_to_id('attack_cat', cat)
            expected = int(expected_starts[info['discrete_column_id']] + info['value_id'])
            actual = np.flatnonzero(sampler.generate_cond_from_condition_column_info(info, 1)[0]).tolist()
            assert actual == [expected]
            rows.append({'attack_cat': cat, 'expected_active_index': expected, 'actual_active_index': actual[0]})
        audit['target_conditions'] = rows
    return audit
