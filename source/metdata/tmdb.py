import re
import requests

from metdata.metadata_provider_base import MetadataProvider
from models.media import Media
from models.movie import Movie
from models.series import Series
from utils.logger import setup_logger

class TMDB(MetadataProvider):
    def __init__(self, config):
        super().__init__(config)
        self._indexers = None
        
    @property
    def indexers(self):
        return self._indexers
    @indexers.setter
    def indexers(self, indexers_):
        self._indexers = indexers_
    
    def get_metadata(self, id, type):
        self.logger.info("Getting metadata for " + type + " with id " + id)

        full_id = id.split(":")
        item_id, suffix = self._extract_id_and_suffix(full_id, type)
        if self.config.get('getAllLanguages', False) and self._indexers:
            languages = list(dict.fromkeys(indexer.language for indexer in self._indexers if indexer.language))
        else:
            languages = self.config['languages']
        if not languages:
            languages = ["en"]

        titles = []
        year = None
        series_metadata = None
        is_imdb_id = re.fullmatch(r"tt\d+", item_id, re.IGNORECASE) is not None
        for language in languages:
            if is_imdb_id:
                url = f"https://api.themoviedb.org/3/find/{item_id}"
                response = requests.get(url, params={
                    "api_key": self.config['tmdbApi'],
                    "external_source": "imdb_id",
                    "language": language
                }, timeout=15)
                response.raise_for_status()
                data = response.json()
                results = data["movie_results" if type == "movie" else "tv_results"]
                if not results:
                    raise ValueError(f"TMDB did not find {type} metadata for IMDb ID {item_id}")
                metadata = results[0]
            else:
                endpoint = "movie" if type == "movie" else "tv"
                response = requests.get(
                    f"https://api.themoviedb.org/3/{endpoint}/{item_id}",
                    params={"api_key": self.config['tmdbApi'], "language": language},
                    timeout=15
                )
                response.raise_for_status()
                metadata = response.json()

            if type == "series":
                series_metadata = metadata

            title = metadata.get("title" if type == "movie" else "name")
            if title:
                titles.append(self.replace_weird_characters(title))
            if type == "movie" and year is None:
                year = (metadata.get("release_date") or "")[:4] or None

        if not titles:
            raise ValueError(f"TMDB returned no localized titles for {type} ID {item_id}")

        if type == "movie":
            result = Movie(id=id, titles=titles, year=year, languages=languages)
        else:
            if len(suffix) < 2:
                raise ValueError("Series IDs must include season and episode numbers")
            season_number = int(suffix[0].lstrip("Ss"))
            episode_number = int(suffix[1].lstrip("Ee"))
            episode_offset = self._get_episode_offset(series_metadata, season_number)
            absolute_episode = (
                episode_offset + episode_number
                if episode_offset is not None
                else None
            )
            if absolute_episode is None:
                self.logger.warning(
                    f"Could not determine absolute episode number for TMDB series ID {item_id}, "
                    f"season {season_number}"
                )
            result = Series(
                id=id,
                titles=titles,
                season="S{:02d}".format(season_number),
                episode="E{:02d}".format(episode_number),
                languages=languages,
                absolute_episode=absolute_episode
            )

        self.logger.info("Got metadata for " + type + " with id " + id)
        return result

    @staticmethod
    def _extract_id_and_suffix(full_id, media_type):
        id_parts = list(full_id)
        if id_parts[0].lower() == "tmdb":
            id_parts.pop(0)
        if id_parts[0].lower() in {"movie", "tv", "series"}:
            id_parts.pop(0)
        if not id_parts:
            raise ValueError(f"Missing TMDB ID for {media_type}")
        return id_parts[0], id_parts[1:]

    @staticmethod
    def _get_episode_offset(metadata, season_number):
        if season_number <= 1:
            return 0
        if not metadata:
            return None

        season_counts = {
            season.get("season_number"): season.get("episode_count")
            for season in metadata.get("seasons", [])
            if season.get("season_number") is not None
        }
        previous_seasons = range(1, season_number)
        if any(season not in season_counts for season in previous_seasons):
            return None
        counts = [season_counts[season] for season in previous_seasons]
        if any(not isinstance(count, int) or count < 0 for count in counts):
            return None
        return sum(counts)
