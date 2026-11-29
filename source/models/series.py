from models.media import Media


class Series(Media):
    def __init__(self, id, titles, season, episode, languages, absolute_episode=None):
        super().__init__(id, titles, languages, "series")
        self.season = season
        self.episode = episode
        self.absolute_episode = absolute_episode
        self.seasonfile = None
