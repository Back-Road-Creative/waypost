"""Pick hashtags per platform for journal posts and reels.

Pure and deterministic: no I/O, no clock, no randomness. The same place and
topics always give the same tags in the same order, so a caller can pin them.

Geo tags come first, then topic tags (a landmark or an activity) while room
remains. Order is specificity: the first tag is the one to keep.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from typing import Final

TAG_MAX_CHARS: Final = 40  # the site's per-tag limit

# Facebook has no hard hashtag limit; its guidance and engagement data favour a
# few. 5 holds the country, a region or two, the area and one topic without
# looking like a wall of tags, and matches Instagram's cap so one list serves both.
PLATFORM_LIMITS: Final = {
    "instagram": 5,  # counted across the caption AND the first comment together
    "youtube": 3,  # hashtags in a description; YouTube ignores all if over 15
    "facebook": 5,  # soft cap, see above
    "site": 8,
}
YOUTUBE_TAGS_MAX_CHARS: Final = 450  # the tags field, YouTube's own counting
PLATFORMS: Final = tuple(PLATFORM_LIMITS)


def _plain(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)
    )


def normalise_tag(text: str | None) -> str:
    """CamelCase body of a tag, no ``#``: ``"Sheep's Head"`` -> ``"SheepsHead"``.

    Accents and punctuation go, words run together with their first letter
    raised, digits kept (``2ndStreet``), and it is cut to 40 characters. "" when
    nothing usable is left or the tag is all digits (it would not link).
    """
    if not text:
        return ""
    plain = _plain(str(text)).replace("'s", "s").replace("\u2019s", "s")
    words = re.findall(r"[A-Za-z0-9]+", plain.encode("ascii", "ignore").decode())
    core = "".join(w[0].upper() + w[1:] for w in words)
    core = core[:TAG_MAX_CHARS]
    return "" if core.isdigit() else core


def _regions(region: str | Iterable[str] | None) -> list[str]:
    if not region:
        return []
    return [region] if isinstance(region, str) else [r for r in region if r]


def _geo_texts(platform, place, area, region, country) -> list[str]:
    """Place names for ``platform``, in the order its tags are kept."""
    regions = _regions(region)
    if platform == "instagram":  # most specific first
        return [place, area, *regions, country]
    # facebook, site: the country first, one per region, then the area
    return [country, *regions, area, place]


def _unique(texts: Iterable[str | None]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for text in texts:
        body = normalise_tag(text)
        if body and body.lower() not in seen:
            seen.add(body.lower())
            out.append(body)
    return out


def pick_hashtags(
    platform: str,
    *,
    place: str | None = None,
    area: str | None = None,
    region: str | Iterable[str] | None = None,
    country: str | None = None,
    topics: Iterable[str] = (),
    limit: int | None = None,
) -> list[str]:
    """Up to ``limit`` (default ``PLATFORM_LIMITS[platform]``) ``#Tag`` strings.

    Instagram: place, area, region(s), country (the most specific five), then
    topics. Facebook and site: ``#Country``, one tag per region, the area, the
    place, then topics. ``youtube`` gives the description hashtags. Duplicates
    drop case-insensitively; ``region`` is one name or several.
    """
    if platform not in PLATFORM_LIMITS:
        raise ValueError(
            f"unknown platform {platform!r}; one of {', '.join(PLATFORMS)}"
        )
    cap = PLATFORM_LIMITS[platform] if limit is None else max(0, limit)
    geo_order = "instagram" if platform in ("instagram", "youtube") else "facebook"
    geo = _geo_texts(geo_order, place, area, region, country)
    bodies = _unique([*geo, *topics])
    return [f"#{b}" for b in bodies[:cap]]


def youtube_description_hashtags(**kwargs) -> list[str]:
    """At most 3 ``#Tag`` strings for a YouTube description, most specific first."""
    return pick_hashtags("youtube", **kwargs)


def _tag_cost(tag: str) -> int:
    return len(tag) + (2 if " " in tag else 0)  # quotes around a tag with a space


def youtube_tags_length(tags: Iterable[str]) -> int:
    """YouTube's count: tags joined by commas, +2 for each tag containing a space."""
    tags = list(tags)
    return sum(_tag_cost(t) for t in tags) + max(0, len(tags) - 1)


def _plain_tag(text: str | None) -> str:
    return re.sub(r"\s+", " ", _plain(str(text or "")).replace("#", " ")).strip(" ,")


def youtube_tags(
    *,
    place: str | None = None,
    area: str | None = None,
    region: str | Iterable[str] | None = None,
    country: str | None = None,
    topics: Iterable[str] = (),
    limit: int | None = None,
) -> list[str]:
    """Plain tags (no ``#``) for the tags field, most specific first.

    Place names keep their spaces (``County Donegal``). Adds tags while the
    YouTube count stays within ``limit`` characters (default 450); a tag that
    does not fit is skipped and a shorter later one may still go in.
    """
    cap = YOUTUBE_TAGS_MAX_CHARS if limit is None else max(0, limit)
    texts = _geo_texts("instagram", place, area, region, country) + list(topics)
    out: list[str] = []
    seen: set[str] = set()
    for text in texts:
        tag = _plain_tag(text)
        key = normalise_tag(tag).lower()
        if not tag or not key or key in seen:
            continue
        if youtube_tags_length([*out, tag]) > cap:
            continue
        seen.add(key)
        out.append(tag)
    return out
