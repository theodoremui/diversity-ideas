"""Collection code for the campus opinion and news archive."""

__all__ = ["Scraper"]


def __getattr__(name):
    if name == "Scraper":
        from .scraper import Scraper

        return Scraper
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
