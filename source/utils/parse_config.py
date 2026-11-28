import json

from utils.string_encoding import decodeb64


def _parse_bool(value):
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes", "on"}
    return bool(value)


def parse_config(b64config):
    config = json.loads(decodeb64(b64config))

    legacy_language = config.pop("language", None)
    config.setdefault("languages", [legacy_language] if legacy_language else ["en"])
    config.setdefault("getAllLanguages", False)
    config.setdefault("maxSize", 0)
    config.setdefault("resultsPerQuality", 1)
    config.setdefault("maxResults", 5)
    config.setdefault("sort", "quality")
    config.setdefault("exclusionKeywords", [])
    config.setdefault("exclusion", [])
    config.setdefault("metadataProvider", "cinemeta")
    config.setdefault("tmdbApi", "")
    config.setdefault("jackett", False)
    config.setdefault("jackettHost", "")
    config.setdefault("jackettApiKey", "")
    config.setdefault("cache", False)
    config.setdefault("torrenting", False)
    config.setdefault("debrid", True)
    config.setdefault("debridKey", "")
    config.setdefault("service", "realdebrid")

    config["languages"] = [language for language in config["languages"] if language]
    config["exclusionKeywords"] = [
        str(keyword).strip() for keyword in config["exclusionKeywords"] if str(keyword).strip()
    ]
    config["exclusion"] = [str(quality).strip() for quality in config["exclusion"]]
    for key in ("getAllLanguages", "jackett", "cache", "torrenting", "debrid"):
        config[key] = _parse_bool(config[key])

    return config
