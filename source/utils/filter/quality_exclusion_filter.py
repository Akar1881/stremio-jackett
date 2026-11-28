import re

from utils.filter.base_filter import BaseFilter
from utils.logger import setup_logger

logger = setup_logger(__name__)


class QualityExclusionFilter(BaseFilter):
    def __init__(self, config):
        super().__init__(config)

    RIPS = ["HDRIP", "BRRIP", "BDRIP", "WEBRIP", "TVRIP", "VODRIP", "HDRIP"]
    CAMS = ["CAM", "TS", "TC", "R5", "DVDSCR", "HDTV", "PDTV", "DSR", "WORKPRINT", "VHSRIP", "HDCAM"]

    def filter(self, data):
        filtered_items = []
        excluded_qualities = {quality.upper() for quality in self.config['exclusion']}
        rips = "RIPS" in excluded_qualities
        cams = "CAM" in excluded_qualities

        for stream in data:
            parsed_data = getattr(stream.parsed_data, "data", stream.parsed_data)
            quality = (parsed_data.quality or "").upper()
            resolution = (parsed_data.resolution or "").upper()
            release_details = " ".join((
                quality,
                resolution,
                getattr(parsed_data, "raw_title", "") or ""
            )).upper()
            is_4k = re.search(r"(?<![A-Z0-9])(?:4K|2160P|UHD)(?![A-Z0-9])", release_details) is not None

            if "4K" in excluded_qualities and is_4k:
                continue
            if quality in excluded_qualities or resolution in excluded_qualities:
                continue
            if rips and quality in self.RIPS:
                continue
            if cams and quality in self.CAMS:
                continue
            if not quality and resolution in {"", "UNKNOWN"} and "UNKNOWN" in excluded_qualities:
                continue
            filtered_items.append(stream)
        return filtered_items

    def can_filter(self):
        return self.config['exclusion'] is not None and len(self.config['exclusion']) > 0
