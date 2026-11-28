import unittest

from utils.title_matching import title_prefix_matches


class TitleMatchingTests(unittest.TestCase):
    def test_short_metadata_title_matches_expanded_release_title(self):
        self.assertTrue(title_prefix_matches("Bleach", "BLEACH Thousand Year Blood War"))

    def test_title_match_requires_a_word_boundary(self):
        self.assertFalse(title_prefix_matches("Bleach", "Bleacher Report"))


if __name__ == "__main__":
    unittest.main()
