import re


def title_prefix_matches(title, parsed_title):
    normalized_title = re.sub(r"[\W_]+", " ", title.casefold()).strip()
    normalized_parsed_title = re.sub(r"[\W_]+", " ", parsed_title.casefold()).strip()
    return bool(normalized_title and normalized_parsed_title) and (
        normalized_parsed_title == normalized_title
        or normalized_parsed_title.startswith(normalized_title + " ")
    )
