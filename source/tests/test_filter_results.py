import sys
import unittest
from importlib.machinery import ModuleSpec
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock, patch

rtn_module = ModuleType("RTN")
for name in ("DefaultRanking", "RTN", "SettingsModel", "parse", "sort_torrents", "title_match"):
    setattr(rtn_module, name, Mock())
rtn_module.__path__ = []
rtn_module.__spec__ = ModuleSpec("RTN", loader=None, is_package=True)
rtn_models_module = ModuleType("RTN.models")
rtn_models_module.CustomRank = Mock()
rtn_models_module.__spec__ = ModuleSpec("RTN.models", loader=None)
bencode_module = ModuleType("bencode")
bencode_module.bdecode = Mock()
bencode_module.bencode = Mock()
sys.modules.setdefault("RTN", rtn_module)
sys.modules.setdefault("RTN.models", rtn_models_module)
sys.modules.setdefault("bencode", bencode_module)

from metdata.tmdb import TMDB
from torrent.torrent_item import TorrentItem
from torrent.torrent_service import TorrentService
from utils.filter_results import filter_out_non_matching
from utils.stremio_parser import parse_to_stremio_streams


class FilterResultsTests(unittest.TestCase):
    def test_matches_seasonless_release_and_rejects_other_episode_numbers(self):
        matching = SimpleNamespace(
            parsed_data=SimpleNamespace(seasons=[], episodes=[1])
        )
        non_matching = SimpleNamespace(
            parsed_data=SimpleNamespace(seasons=[], episodes=[27, 50])
        )

        results = filter_out_non_matching(
            [matching, non_matching], "S02", "E01", seasonless_episode=1
        )

        self.assertEqual(results, [matching])

    @patch("torrent.torrent_service.parse")
    def test_selects_torrent_file_by_seasonless_episode(self, parse):
        parse.return_value = SimpleNamespace(seasons=[], episodes=[1])
        service = TorrentService()

        result = service._TorrentService__find_episode_file(
            [{"path": ["Bleach.Thousand-Year.Blood.War.01.mkv"], "length": 100}],
            [2],
            [1],
            seasonless_episode=1
        )

        self.assertEqual(result["title"], "Bleach.Thousand-Year.Blood.War.01.mkv")

    @patch("torrent.torrent_service.parse")
    def test_does_not_match_same_episode_from_a_different_explicit_season(self, parse):
        parse.return_value = SimpleNamespace(seasons=[1], episodes=[1])
        service = TorrentService()

        result = service._TorrentService__find_episode_file(
            [{"path": ["Bleach.S01E01.mkv"], "length": 100}],
            [2],
            [1],
            seasonless_episode=1
        )

        self.assertIsNone(result)

    def test_bleach_tmdb_ids_produce_direct_streams_for_selected_episodes(self):
        response = Mock()
        response.json.return_value = {
            "name": "Bleach",
            "seasons": [
                {"season_number": 0, "episode_count": 4},
                {"season_number": 1, "episode_count": 366},
                {
                    "season_number": 2,
                    "name": "Thousand-Year Blood War",
                    "episode_count": 50,
                },
            ],
        }
        cases = [
            ("30984:1:119.json", "S01", "E119", [1], [119], "Bleach.S01E119.mkv"),
            (
                "30984:2:1",
                "S02",
                "E01",
                [2],
                [1],
                "Bleach.Thousand-Year.Blood.War.S02E01.mkv",
            ),
        ]
        service = TorrentService()
        config = {
            "addonHost": "http://localhost",
            "debrid": False,
            "maxResults": 5,
            "torrenting": True,
        }

        with patch("metdata.tmdb.requests.get", return_value=response), patch(
                "torrent.torrent_service.parse") as parse:
            provider = TMDB({
                "tmdbApi": "test-key",
                "languages": ["en"],
                "getAllLanguages": False,
            })
            for stream_id, season, episode, parsed_seasons, parsed_episodes, filename in cases:
                media = provider.get_metadata(stream_id.replace(".json", ""), "series")
                parsed_data = SimpleNamespace(
                    seasons=parsed_seasons,
                    episodes=parsed_episodes,
                    data=SimpleNamespace(
                        resolution="1080p",
                        quality=None,
                        codec=None,
                        audio=[],
                    ),
                )
                item = TorrentItem(
                    filename,
                    1024 ** 3,
                    "magnet:?xt=urn:btih:0123456789abcdef0123456789abcdef01234567",
                    "0123456789abcdef0123456789abcdef01234567",
                    "magnet:?xt=urn:btih:0123456789abcdef0123456789abcdef01234567",
                    "10",
                    ["en"],
                    "Test",
                    "public",
                    type="series",
                    parsed_data=parsed_data,
                )
                self.assertEqual((media.season, media.episode), (season, episode))
                self.assertEqual(
                    filter_out_non_matching(
                        [item], media.season, media.episode, media.seasonless_episode
                    ),
                    [item],
                )

                parse.return_value = SimpleNamespace(
                    seasons=parsed_seasons,
                    episodes=parsed_episodes,
                )
                file_details = service._TorrentService__find_episode_file(
                    [{"path": [filename], "length": 1024 ** 3}],
                    [int(season[1:])],
                    [int(episode[1:])],
                    media.seasonless_episode,
                )
                self.assertIsNotNone(file_details)
                item.file_index = file_details["file_index"]
                item.file_name = file_details["title"]

                streams = parse_to_stremio_streams([item], config, media)
                self.assertEqual(len(streams), 1)
                self.assertEqual(streams[0]["infoHash"], item.info_hash)


if __name__ == "__main__":
    unittest.main()
