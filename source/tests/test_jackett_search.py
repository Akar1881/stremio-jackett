import sys
import unittest
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock
from urllib.parse import parse_qs, urlparse

from models.series import Series

rtn_module = ModuleType("RTN")
rtn_module.parse = Mock()
sys.modules.setdefault("RTN", rtn_module)

from jackett.jackett_service import JackettService


class JackettSearchTests(unittest.TestCase):
    def test_all_languages_searches_english_title_on_english_indexer_only(self):
        service = JackettService({
            "jackettApiKey": "test-key",
            "jackettHost": "http://jackett",
            "getAllLanguages": True
        })
        response = SimpleNamespace(text="<rss />", raise_for_status=Mock())
        session = Mock()
        session.get.return_value = response
        service._JackettService__session = session
        series = Series(
            "tmdb:123:1:3",
            ["Дневники вампира", "The Vampire Diaries", "吸血鬼日记"],
            "S01",
            "E03",
            ["ru", "en", "zh"]
        )
        indexer = SimpleNamespace(
            id="test-indexer",
            language="en",
            tv_search_capatabilities=None
        )

        service._JackettService__search_series_indexer(series, indexer)

        self.assertEqual(session.get.call_count, 3)
        queried_titles = {
            parse_qs(urlparse(call.args[0]).query)["q"][0]
            for call in session.get.call_args_list
        }
        self.assertEqual(queried_titles, {"The Vampire Diaries"})


if __name__ == "__main__":
    unittest.main()
