import unittest
from unittest.mock import Mock, patch

from metdata.tmdb import TMDB


class TMDBMetadataTests(unittest.TestCase):
    def setUp(self):
        self.provider = TMDB({
            "tmdbApi": "test-key",
            "languages": ["en"],
            "getAllLanguages": False
        })

    @patch("metdata.tmdb.requests.get")
    def test_tmdb_series_id_preserves_season_and_episode(self, get):
        response = Mock()
        response.json.return_value = {"name": "Example Series"}
        get.return_value = response

        result = self.provider.get_metadata("tmdb:12345:2:7", "series")

        self.assertEqual(result.titles, ["Example Series"])
        self.assertEqual(result.season, "S02")
        self.assertEqual(result.episode, "E07")
        get.assert_called_once()
        self.assertIn("/tv/12345", get.call_args.args[0])

    @patch("metdata.tmdb.requests.get")
    def test_prefixed_tmdb_series_id_preserves_episode_parts(self, get):
        response = Mock()
        response.json.return_value = {"name": "Example Series"}
        get.return_value = response

        result = self.provider.get_metadata("tmdb:tv:12345:2:7", "series")

        self.assertEqual((result.season, result.episode), ("S02", "E07"))
        self.assertIn("/tv/12345", get.call_args.args[0])

    @patch("metdata.tmdb.requests.get")
    def test_bleach_season_episode_numbers_stay_local_to_the_tmdb_season(self, get):
        response = Mock()
        response.json.return_value = {
            "name": "Bleach",
            "seasons": [
                {"season_number": 0, "episode_count": 3},
                {"season_number": 1, "episode_count": 366},
                {
                    "season_number": 2,
                    "name": "Thousand-Year Blood War",
                    "episode_count": 50,
                },
            ],
        }
        get.return_value = response

        original_bleach = self.provider.get_metadata("30984:1:119", "series")
        thousand_year_blood_war = self.provider.get_metadata("30984:2:1", "series")

        self.assertEqual(original_bleach.seasonless_episode, 119)
        self.assertEqual(thousand_year_blood_war.seasonless_episode, 1)

    @patch("metdata.tmdb.requests.get")
    def test_imdb_movie_id_uses_tmdb_find(self, get):
        response = Mock()
        response.json.return_value = {
            "movie_results": [{
                "title": "Example Movie",
                "release_date": "2024-01-02"
            }]
        }
        get.return_value = response

        result = self.provider.get_metadata("tt1234567", "movie")

        self.assertEqual(result.titles, ["Example Movie"])
        self.assertEqual(result.year, "2024")
        self.assertIn("/find/tt1234567", get.call_args.args[0])
        self.assertEqual(get.call_args.kwargs["params"]["external_source"], "imdb_id")


if __name__ == "__main__":
    unittest.main()
