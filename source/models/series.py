from models.media import Media


class Series(Media):
    def __init__(self, id, titles, season, episode, languages, seasonless_episode=None, is_anime=False):
        super().__init__(id, titles, languages, "series", is_anime)
        self.season = season
        self.episode = episode
        self.seasonless_episode = seasonless_episode
        self.seasonfile = None
