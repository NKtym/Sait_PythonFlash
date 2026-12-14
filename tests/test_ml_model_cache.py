import unittest

from ml_model import train_and_evaluate


class ModelCacheTests(unittest.TestCase):
    def setUp(self):
        train_and_evaluate.cache_clear()

    def tearDown(self):
        train_and_evaluate.cache_clear()

    def test_training_result_is_reused(self):
        first = train_and_evaluate()
        second = train_and_evaluate()
        info = train_and_evaluate.cache_info()
        self.assertIs(first, second)
        self.assertEqual(info.misses, 1)
        self.assertEqual(info.hits, 1)
        self.assertEqual(first["dataset_size"], 150)


if __name__ == "__main__":
    unittest.main()
