from utils.filter.base_filter import BaseFilter
from utils.logger import setup_logger

logger = setup_logger(__name__)


class LanguageFilter(BaseFilter):
    def __init__(self, config):
        super().__init__(config)

    def filter(self, data):
        if self.config.get('getAllLanguages', False):
            logger.info(f"Skipping language filtering because of 'getAllLanguages' setting.")
            return data

        selected_languages = {
            language.lower() for language in self.config.get('languages', [])
        }
        filtered_data = []
        for torrent in data:
            torrent_languages = {
                language.lower() for language in (torrent.languages or [])
            }
            if not torrent_languages:
                indexer_language = getattr(torrent, "indexer_language", None)
                if indexer_language and indexer_language.lower() in selected_languages:
                    filtered_data.append(torrent)
                continue

            if "multi" in torrent_languages:
                if "multi" in selected_languages:
                    filtered_data.append(torrent)
                continue

            if len(torrent_languages) > 1 and "multi" in selected_languages:
                filtered_data.append(torrent)
                continue

            if torrent_languages.issubset(selected_languages):
                filtered_data.append(torrent)
        return filtered_data

    def can_filter(self):
        return self.config.get('languages') is not None
