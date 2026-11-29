import unittest
from unittest.mock import Mock, patch

from metdata.anilist import AniList
from models.movie import Movie
from models.series import Series


class AniListMetadataTests(unittest.TestCase):
    def setUp(self):
        self.provider = AniList({})

    @patch("metdata.anilist.requests.post")
    def test_anime_route_resolves_anilist_series_ids_and_episode_suffix(self, post):
        response = Mock()
        response.json.return_value = {
            "data": {
                "Media": {
                    "format": "TV",
                    "title": {
                        "english": "Bleach: Thousand-Year Blood War",
                        "romaji": "Bleach: Sennen Kessen-hen",
                        "native": "BLEACH 千年血戦篇",
                    },
                    "startDate": {"year": 2022},
                    "seasonYear": 2022,
                }
            }
        }
        post.return_value = response

        result = self.provider.get_metadata("anilist:anime:12345:1:2", "anime")

        self.assertIsInstance(result, Series)
        self.assertEqual(result.titles, [
            "Bleach: Thousand-Year Blood War",
            "Bleach: Sennen Kessen-hen",
            "BLEACH 千年血戦篇",
        ])
        self.assertEqual(result.languages, ["en", "en", "ja"])
        self.assertEqual((result.season, result.episode), ("S01", "E02"))
        self.assertEqual(result.seasonless_episode, 2)
        self.assertTrue(result.is_anime)
        self.assertEqual(post.call_args.kwargs["json"]["variables"]["id"], 12345)

    @patch("metdata.anilist.requests.post")
    def test_movie_route_resolves_anilist_movie_and_release_year(self, post):
        response = Mock()
        response.json.return_value = {
            "data": {
                "Media": {
                    "format": "MOVIE",
                    "title": {
                        "english": "Example Anime Film",
                        "romaji": "Example Movie",
                        "native": None,
                    },
                    "startDate": {"year": 2024},
                    "seasonYear": 2024,
                }
            }
        }
        post.return_value = response

        result = self.provider.get_metadata("movie:anilist:54321", "movie")

        self.assertIsInstance(result, Movie)
        self.assertEqual(result.titles, ["Example Anime Film", "Example Movie"])
        self.assertEqual(result.year, 2024)
        self.assertTrue(result.is_anime)

    def test_anilist_namespace_is_detected_with_optional_media_type(self):
        self.assertTrue(AniList.is_anilist_id("anilist:12345:1:2"))
        self.assertTrue(AniList.is_anilist_id("series:anilist:12345:1:2"))
        self.assertFalse(AniList.is_anilist_id("tmdb:12345:1:2"))

    @patch("metdata.anilist.requests.post")
    def test_graphql_errors_are_reported(self, post):
        response = Mock()
        response.json.return_value = {"errors": [{"message": "Not found"}]}
        post.return_value = response

        with self.assertRaisesRegex(ValueError, "Not found"):
            self.provider.get_metadata("anilist:12345:1:2", "series")


if __name__ == "__main__":
    unittest.main()
