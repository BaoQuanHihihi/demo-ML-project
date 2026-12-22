"""Test hàm thuần chọn dòng mẫu của scripts/export_lib/sampling.py."""

import numpy as np
import pytest

from export_lib.sampling import equal_quotas, proportional_quotas, stratified_positions

# Số dòng test thật của 10 lớp (docs/03 mục 2)
TEST_ROWS = {0: 55323, 1: 4771, 2: 41146, 3: 43213, 4: 34087, 5: 1566, 6: 26685, 7: 24, 8: 693, 9: 112}


class TestEqualQuotas:
    def test_splits_evenly_when_every_class_has_enough(self):
        assert equal_quotas({0: 50, 1: 50, 2: 50}, 30) == {0: 10, 1: 10, 2: 10}

    def test_small_classes_give_all_and_rest_is_redistributed(self):
        quotas = equal_quotas(TEST_ROWS, 1000)

        assert sum(quotas.values()) == 1000
        assert quotas[7] == 24  # Backdoor: lấy hết
        assert all(quotas[c] in (108, 109) for c in TEST_ROWS if c != 7)

    def test_never_exceeds_available(self):
        available = {0: 3, 1: 100, 2: 7}
        quotas = equal_quotas(available, 60)

        assert sum(quotas.values()) == 60
        assert all(quotas[c] <= available[c] for c in available)

    def test_uneven_remainder_is_deterministic(self):
        assert equal_quotas({0: 10, 1: 10, 2: 10}, 10) == equal_quotas({0: 10, 1: 10, 2: 10}, 10)
        assert sum(equal_quotas({0: 10, 1: 10, 2: 10}, 10).values()) == 10

    def test_raises_when_total_exceeds_population(self):
        with pytest.raises(ValueError, match="vượt"):
            equal_quotas({0: 2, 1: 3}, 6)


class TestProportionalQuotas:
    def test_follows_weights_with_largest_remainder(self):
        quotas = proportional_quotas({0: 1, 1: 1, 2: 1}, {0: 10, 1: 10, 2: 10}, 10)

        assert quotas == {0: 4, 1: 3, 2: 3}  # dư 1 → lớp id nhỏ nhất khi phần lẻ bằng nhau

    def test_real_test_split_keeps_its_class_shares(self):
        quotas = proportional_quotas(TEST_ROWS, TEST_ROWS, 5000)

        assert sum(quotas.values()) == 5000
        assert quotas[7] == 0  # Backdoor 24 / 207.620 dòng → 0,58 dòng, thua phần dư của lớp khác
        for cls, quota in quotas.items():
            exact = 5000 * TEST_ROWS[cls] / sum(TEST_ROWS.values())
            assert abs(quota - exact) < 1

    def test_raises_when_quota_exceeds_available(self):
        with pytest.raises(ValueError, match="lớp 1"):
            proportional_quotas({0: 1, 1: 9}, {0: 100, 1: 5}, 10)

    def test_raises_on_non_positive_total_weight(self):
        with pytest.raises(ValueError):
            proportional_quotas({0: 0, 1: 0}, {0: 5, 1: 5}, 2)


class TestStratifiedPositions:
    @pytest.fixture
    def labels(self):
        return np.repeat(np.arange(3), [5, 10, 20])

    def test_takes_quota_rows_from_each_class_without_repeats(self, labels):
        positions = stratified_positions(labels, {0: 5, 1: 3, 2: 4}, seed=42)

        assert len(positions) == 12
        assert len(set(positions.tolist())) == 12
        assert np.bincount(labels[positions], minlength=3).tolist() == [5, 3, 4]

    def test_same_seed_same_rows_and_order(self, labels):
        first = stratified_positions(labels, {0: 2, 1: 3, 2: 4}, seed=42)
        second = stratified_positions(labels, {0: 2, 1: 3, 2: 4}, seed=42)

        np.testing.assert_array_equal(first, second)

    def test_rows_are_shuffled_across_classes(self, labels):
        positions = stratified_positions(labels, {0: 5, 1: 10, 2: 20}, seed=42)

        assert not np.all(np.diff(labels[positions]) >= 0)

    def test_zero_quota_class_is_skipped(self, labels):
        positions = stratified_positions(labels, {0: 0, 1: 2, 2: 0}, seed=42)

        assert set(labels[positions].tolist()) == {1}
