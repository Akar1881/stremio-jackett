from models.media import Media


class Movie(Media):
    def __init__(self, id, titles, year, languages, is_anime=False):
        super().__init__(id, titles, languages, "movie", is_anime)
        self.year = year
