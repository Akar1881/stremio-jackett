import sys
import unittest
from importlib.machinery import ModuleSpec
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

rtn_module = ModuleType("RTN")
for name in ("DefaultRanking", "RTN", "SettingsModel", "parse", "sort_torrents", "title_match"):
    setattr(rtn_module, name, Mock())
rtn_module.__path__ = []
rtn_module.__spec__ = ModuleSpec("RTN", loader=None, is_package=True)
rtn_models_module = ModuleType("RTN.models")
rtn_models_module.CustomRank = Mock()
rtn_models_module.__spec__ = ModuleSpec("RTN.models", loader=None)
sys.modules.setdefault("RTN", rtn_module)
sys.modules.setdefault("RTN.models", rtn_models_module)

from utils.filter_results import filter_out_non_matching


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


if __name__ == "__main__":
    unittest.main()
