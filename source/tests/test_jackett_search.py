import sys
import unittest
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock
from urllib.parse import parse_qs, urlparse

from models.movie import Movie
from models.series import Series

rtn_module = ModuleType("RTN")
rtn_module.parse = Mock()
sys.modules.setdefault("RTN", rtn_module)

from jackett.jackett_service import JackettService


class JackettSearchTests(unittest.TestCase):
    def setUp(self):
        self.service = JackettService({
            "jackettApiKey": "test-key",
            "jackettHost": "http://jackett",
            "getAllLanguages": True
        })

    def test_all_languages_searches_english_title_on_english_indexer_only(self):
        response = SimpleNamespace(text="<rss />", raise_for_status=Mock())
        session = Mock()
        session.get.return_value = response
        self.service._JackettService__session = session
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

        self.service._JackettService__search_series_indexer(series, indexer)

        self.assertEqual(session.get.call_count, 3)
        queried_titles = {
            parse_qs(urlparse(call.args[0]).query)["q"][0]
            for call in session.get.call_args_list
        }
        self.assertEqual(queried_titles, {"The Vampire Diaries"})

    def test_non_anime_movies_and_series_skip_anime_indexers(self):
        anime_indexer = SimpleNamespace(is_anime_indexer=True)
        general_indexer = SimpleNamespace(is_anime_indexer=False)
        indexers = [anime_indexer, general_indexer]

        for media in (
            Movie("tmdb:123", ["Example"], 2024, ["en"]),
            Series("tmdb:123:1:1", ["Example"], "S01", "E01", ["en"]),
        ):
            with self.subTest(media_type=media.type):
                result = self.service._JackettService__filter_indexers_for_media(indexers, media)
                self.assertEqual(result, [general_indexer])

    def test_anilist_anime_keeps_anime_indexers(self):
        anime_indexer = SimpleNamespace(is_anime_indexer=True)
        general_indexer = SimpleNamespace(is_anime_indexer=False)
        indexers = [anime_indexer, general_indexer]
        media = Series(
            "anilist:123:1:1",
            ["Example"],
            "S01",
            "E01",
            ["en"],
            is_anime=True,
        )

        result = self.service._JackettService__filter_indexers_for_media(indexers, media)

        self.assertEqual(result, indexers)

    def test_indexers_are_classified_from_categories_conservatively(self):
        xml = """<indexers>
            <indexer id="anime-only">
                <title>Example General Tracker</title>
                <link>http://example.test</link>
                <type>public</type>
                <language>en-US</language>
                <caps><categories>
                    <category id="5000" name="TV">
                        <subcat id="5070" name="Anime" />
                    </category>
                </categories></caps>
            </indexer>
            <indexer id="general">
                <title>General Tracker</title>
                <link>http://example.test</link>
                <type>public</type>
                <language>en-US</language>
                <caps><categories>
                    <category id="2000" name="Movies" />
                    <category id="5000" name="TV">
                        <subcat id="5070" name="Anime" />
                        <subcat id="5030" name="TV" />
                    </category>
                </categories></caps>
            </indexer>
        </indexers>"""

        indexers = self.service._JackettService__get_indexer_from_xml(xml)

        self.assertEqual(indexers[0].category_ids, {5070})
        self.assertTrue(indexers[0].is_anime_indexer)
        self.assertEqual(indexers[1].category_ids, {5070, 5030, 2000})
        self.assertFalse(indexers[1].is_anime_indexer)


if __name__ == "__main__":
    unittest.main()
