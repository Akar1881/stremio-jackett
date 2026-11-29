import json
import unittest
from types import SimpleNamespace

from utils.detection import detect_languages
from utils.filter.language_filter import LanguageFilter
from utils.filter.max_size_filter import MaxSizeFilter
from utils.filter.quality_exclusion_filter import QualityExclusionFilter
from utils.filter.results_per_quality_filter import ResultsPerQualityFilter
from utils.filter.title_exclusion_filter import TitleExclusionFilter
from utils.general import is_video_file
from utils.parse_config import parse_config
from utils.stremio_parser import parse_to_stremio_streams
from utils.string_encoding import encodeb64
from models.movie import Movie
from torrent.torrent_item import TorrentItem


def torrent(languages=None, resolution="1080p", quality=None, size=None, title="Release"):
    parsed_data = SimpleNamespace(
        resolution=resolution,
        quality=quality,
        raw_title=title
    )
    return SimpleNamespace(
        languages=languages,
        parsed_data=parsed_data,
        video_file_size=size,
        size=size,
        raw_title=title
    )


class ConfigurationFilterTests(unittest.TestCase):
    def test_language_filter_excludes_unknown_and_mixed_languages(self):
        english = torrent(["en"])
        multilingual = torrent(["en", "fr"])
        unknown = torrent([])
        language_filter = LanguageFilter({
            "languages": ["en"],
            "getAllLanguages": False
        })

        self.assertEqual(language_filter([english, multilingual, unknown]), [english])
        selected_both = LanguageFilter({
            "languages": ["en", "fr"],
            "getAllLanguages": False
        })
        self.assertEqual(selected_both([multilingual]), [multilingual])
        selected_multi = LanguageFilter({
            "languages": ["en", "multi"],
            "getAllLanguages": False
        })
        self.assertEqual(selected_multi([multilingual]), [multilingual])

    def test_unmarked_release_uses_selected_indexer_language(self):
        english_indexer_result = torrent([])
        english_indexer_result.indexer_language = "en"
        french_indexer_result = torrent([])
        french_indexer_result.indexer_language = "fr"
        language_filter = LanguageFilter({
            "languages": ["en"],
            "getAllLanguages": False
        })

        self.assertEqual(
            language_filter([english_indexer_result, french_indexer_result]),
            [english_indexer_result]
        )

    def test_multilingual_filter_requires_multilingual_option(self):
        multilingual = torrent(["multi", "en", "fr"])
        english_only = LanguageFilter({
            "languages": ["en"],
            "getAllLanguages": False
        })
        multi_selected = LanguageFilter({
            "languages": ["multi"],
            "getAllLanguages": False
        })

        self.assertEqual(english_only([multilingual]), [])
        self.assertEqual(multi_selected([multilingual]), [multilingual])

    def test_language_detection_does_not_assume_unknown_is_english(self):
        self.assertEqual(detect_languages("Unmarked.Release.1080p"), [])
        self.assertEqual(detect_languages("Brazilian.Portuguese.Release"), ["pt-BR"])

    def test_max_size_uses_video_file_bytes(self):
        under_limit = torrent(size=5 * 1024 ** 3)
        over_limit = torrent(size=7 * 1024 ** 3)
        unknown_size = torrent(size=None)
        max_size_filter = MaxSizeFilter({"maxSize": "5"}, "movie")

        self.assertEqual(
            max_size_filter([under_limit, over_limit, unknown_size]),
            [under_limit, unknown_size]
        )
        self.assertEqual(
            MaxSizeFilter({"maxSize": "5"}, "series")([over_limit, unknown_size]),
            [over_limit, unknown_size]
        )

    def test_4k_exclusion_checks_resolution_and_quality(self):
        four_k_resolution = torrent(resolution="2160p")
        four_k_quality = torrent(resolution="unknown", quality="4k")
        uhdrip = torrent(resolution="unknown", title="Release.UHD.BluRay")
        full_hd = torrent(resolution="1080p")
        unknown = torrent(resolution="unknown")
        quality_filter = QualityExclusionFilter({"exclusion": ["4k"]})

        self.assertEqual(quality_filter([four_k_resolution, four_k_quality, uhdrip, full_hd]), [full_hd])

        unknown_filter = QualityExclusionFilter({"exclusion": ["unknown"]})
        self.assertEqual(unknown_filter([unknown, full_hd]), [full_hd])

    def test_results_per_quality_groups_4k_and_2160p(self):
        first = torrent(resolution="4k")
        second = torrent(resolution="2160p")
        full_hd = torrent(resolution="1080p")
        for item in (first, second, full_hd):
            item.parsed_data = SimpleNamespace(
                data=SimpleNamespace(resolution=item.parsed_data.resolution)
            )
        quality_filter = ResultsPerQualityFilter({"resultsPerQuality": 1})

        self.assertEqual(quality_filter([first, second, full_hd]), [first, full_hd])

    def test_exclusion_keywords_are_case_insensitive(self):
        excluded = torrent(title="Release.HARDcoded")
        included = torrent(title="Clean.Release")
        title_filter = TitleExclusionFilter({"exclusionKeywords": ["hardcoded"]})

        self.assertEqual(title_filter([excluded, included]), [included])

    def test_short_exclusion_keyword_does_not_match_inside_title_words(self):
        jujutsu = torrent(title="JUJUTSU KAISEN S03E03")
        telesync = torrent(title="Jujutsu.Kaisen.S03E03.TS.1080p")
        title_filter = TitleExclusionFilter({"exclusionKeywords": ["ts"]})

        self.assertEqual(title_filter([jujutsu, telesync]), [jujutsu])

    def test_video_file_detection_is_case_insensitive(self):
        self.assertTrue(is_video_file("Movie.MKV"))
        self.assertTrue(is_video_file("Episode.ts"))
        self.assertFalse(is_video_file("Subtitles.srt"))

    def test_legacy_config_keeps_language_and_receives_safe_defaults(self):
        config = parse_config(encodeb64(json.dumps({
            "language": "fr",
            "addonHost": "http://localhost",
            "debrid": "false"
        })))

        self.assertEqual(config["languages"], ["fr"])
        self.assertEqual(config["maxSize"], 0)
        self.assertEqual(config["metadataProvider"], "cinemeta")
        self.assertFalse(config["getAllLanguages"])
        self.assertFalse(config["debrid"])

    def test_debrid_disabled_emits_only_enabled_direct_streams(self):
        parsed_data = SimpleNamespace(data=SimpleNamespace(
            resolution="1080p",
            quality=None,
            codec=None,
            audio=[]
        ))
        item = TorrentItem(
            "Example.Movie.1080p",
            1024 ** 3,
            "magnet:?xt=urn:btih:0123456789abcdef0123456789abcdef01234567",
            "0123456789abcdef0123456789abcdef01234567",
            "magnet:?xt=urn:btih:0123456789abcdef0123456789abcdef01234567",
            "10",
            ["en"],
            "Test",
            "public",
            type="movie",
            parsed_data=parsed_data
        )
        media = Movie("tt1234567", ["Example Movie"], "2024", ["en"])
        config = {
            "addonHost": "http://localhost",
            "debrid": False,
            "torrenting": True,
            "maxResults": 5
        }

        streams = parse_to_stremio_streams([item], config, media)

        self.assertEqual(len(streams), 1)
        self.assertIn("infoHash", streams[0])
        self.assertNotIn("url", streams[0])


if __name__ == "__main__":
    unittest.main()
