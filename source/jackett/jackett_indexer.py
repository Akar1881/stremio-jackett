class JackettIndexer:
    def __init__(self):
        self.title = None
        self.id = None
        self.link = None
        self.type = None
        self.language = None
        self.tv_search_capatabilities = None
        self.movie_search_capatabilities = None
        self.category_ids = set()
        self.is_anime_indexer = False
