import os
import unittest


class TestSmoke(unittest.TestCase):

    def test_tests_run(self):
        self.assertTrue(True)

    def test_requirements_file_exists(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.assertTrue(os.path.isfile(os.path.join(root, "requirements.txt")))


if __name__ == "__main__":
    unittest.main()