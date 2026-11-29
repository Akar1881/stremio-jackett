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

from utils.filter_results import filter_out_non_matching
from torrent.torrent_service import TorrentService


class FilterResultsTests(unittest.TestCase):
    def test_matches_absolute_episode_for_release_without_season_number(self):
        matching = SimpleNamespace(
            parsed_data=SimpleNamespace(seasons=[], episodes=list(range(27, 51)))
        )
        non_matching = SimpleNamespace(
            parsed_data=SimpleNamespace(seasons=[], episodes=[26, 28])
        )

        results = filter_out_non_matching(
            [matching, non_matching], "S02", "E01", absolute_episode=27
        )

        self.assertEqual(results, [matching])

    @patch("torrent.torrent_service.parse")
    def test_selects_torrent_file_by_absolute_episode(self, parse):
        parse.return_value = SimpleNamespace(seasons=[1], episodes=[28])
        service = TorrentService()

        result = service._TorrentService__find_episode_file(
            [{"path": ["Bleach.S01E28.mkv"], "length": 100}],
            [2],
            [2],
            absolute_episode=28
        )

        self.assertEqual(result["title"], "Bleach.S01E28.mkv")


if __name__ == "__main__":
    unittest.main()
