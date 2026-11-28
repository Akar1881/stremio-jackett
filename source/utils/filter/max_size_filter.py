from utils.filter.base_filter import BaseFilter
from utils.logger import setup_logger

logger = setup_logger(__name__)


class MaxSizeFilter(BaseFilter):
    def __init__(self, config, additional_config=None):
        super().__init__(config, additional_config)

    def filter(self, data):
        max_size_bytes = float(self.config['maxSize']) * 1024 ** 3
        filtered_data = []
        for torrent in data:
            video_file_size = getattr(torrent, "video_file_size", None)
            if video_file_size is not None and int(video_file_size) <= max_size_bytes:
                filtered_data.append(torrent)
        return filtered_data

    def can_filter(self):
        return float(self.config['maxSize']) > 0 and self.item_type == 'movie'
