import re

import requests

from metdata.metadata_provider_base import MetadataProvider
from models.movie import Movie
from models.series import Series


class AniList(MetadataProvider):
    API_URL = "https://graphql.anilist.co"
    MEDIA_TYPES = {"anime", "movie", "series"}
    QUERY = """
        query ($id: Int!) {
            Media(id: $id, type: ANIME) {
                format
                title {
                    english
                    romaji
                    native
                }
                startDate {
                    year
                }
                seasonYear
            }
        }
    """

    @classmethod
    def is_anilist_id(cls, media_id):
        parts = media_id.split(":")
        return any(part.lower() == "anilist" for part in parts[:2])

    def get_metadata(self, id, type):
        self.logger.info(f"Getting metadata for {type} with AniList ID {id}")
        anilist_id, id_type, season, episode = self._parse_id(id)

        response = requests.post(
            self.API_URL,
            json={
                "query": self.QUERY,
                "variables": {"id": anilist_id},
            },
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        if payload.get("errors"):
            messages = "; ".join(error.get("message", "Unknown GraphQL error")
                                 for error in payload["errors"])
            raise ValueError(f"AniList query failed for ID {anilist_id}: {messages}")

        media = (payload.get("data") or {}).get("Media")
        if not media:
            raise ValueError(f"AniList did not find anime ID {anilist_id}")

        titles, languages = self._get_titles(media.get("title") or {})
        if not titles:
            raise ValueError(f"AniList returned no titles for anime ID {anilist_id}")

        format_is_movie = media.get("format") == "MOVIE"
        resolved_type = "movie" if format_is_movie else "series"
        requested_type = type.lower()
        if requested_type not in self.MEDIA_TYPES:
            raise ValueError(f"Unsupported AniList media type: {type}")
        if id_type and id_type != "anime" and id_type != resolved_type:
            raise ValueError(f"AniList ID type {id_type} does not match {resolved_type} media")
        if requested_type != "anime" and requested_type != resolved_type:
            raise ValueError(
                f"AniList media format {media.get('format')} does not match {requested_type} route"
            )

        if resolved_type == "movie":
            if season is not None or episode is not None:
                raise ValueError(f"AniList movie ID {anilist_id} must not include season or episode")
            year = (media.get("startDate") or {}).get("year") or media.get("seasonYear")
            result = Movie(id=id, titles=titles, year=year, languages=languages, is_anime=True)
        else:
            if season is None or episode is None:
                raise ValueError("AniList series IDs must include an episode number")
            result = Series(
                id=id,
                titles=titles,
                season=f"S{season:02d}",
                episode=f"E{episode:02d}",
                languages=languages,
                seasonless_episode=episode,
                is_anime=True,
            )

        self.logger.info(f"Got metadata for {type} with AniList ID {id}")
        return result

    @classmethod
    def _parse_id(cls, media_id):
        parts = media_id.removesuffix(".json").split(":")
        id_type = None

        if parts and parts[0].lower() in cls.MEDIA_TYPES:
            id_type = parts.pop(0).lower()
        if parts and parts[0].lower() == "anilist":
            parts.pop(0)
        if parts and parts[0].lower() in cls.MEDIA_TYPES and id_type is None:
            id_type = parts.pop(0).lower()

        if not parts or not re.fullmatch(r"\d+", parts[0]):
            raise ValueError(f"Invalid AniList ID: {media_id}")
        anilist_id = int(parts.pop(0))

        if len(parts) == 0:
            return anilist_id, id_type, None, None
        if len(parts) == 1:
            return anilist_id, id_type, 1, cls._parse_number(parts[0], "episode")
        if len(parts) == 2:
            season = cls._parse_number(parts[0], "season")
            episode = cls._parse_number(parts[1], "episode")
            return anilist_id, id_type, season, episode
        raise ValueError(f"Invalid AniList series ID suffix: {media_id}")

    @staticmethod
    def _parse_number(value, name):
        match = re.fullmatch(r"[SsEe]?(\d+)", value)
        if not match:
            raise ValueError(f"Invalid AniList {name} number: {value}")
        return int(match.group(1))

    def _get_titles(self, titles):
        english = titles.get("english")
        romaji = titles.get("romaji")
        native = titles.get("native")

        values = []
        languages = []
        for title, language in (
            (english, "en"),
            (romaji, "en"),
            (native, "ja"),
        ):
            if title and title not in values:
                values.append(self.replace_weird_characters(title))
                languages.append(language)
        return values, languages
