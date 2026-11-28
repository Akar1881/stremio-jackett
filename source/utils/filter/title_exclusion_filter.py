import re

from utils.filter.base_filter import BaseFilter
from utils.logger import setup_logger

logger = setup_logger(__name__)


class TitleExclusionFilter(BaseFilter):
    def __init__(self, config):
        super().__init__(config)

    def filter(self, data):
        filtered_items = []
        excluded_keywords = [
            re.compile(rf'(?<!\w){re.escape(keyword.strip())}', re.IGNORECASE)
            for keyword in self.config['exclusionKeywords']
            if keyword and keyword.strip()
        ]
        for stream in data:
            for keyword in excluded_keywords:
                if keyword.search(stream.raw_title or ""):
                    break
            else:
                filtered_items.append(stream)
        return filtered_items

    def can_filter(self):
        return self.config['exclusionKeywords'] is not None and len(self.config['exclusionKeywords']) > 0
