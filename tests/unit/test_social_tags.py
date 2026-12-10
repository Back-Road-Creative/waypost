"""Per-platform hashtag picking, pinned against the Framegrade and Media Bridge baselines."""

import pytest

from seo_manager.generation.social_tags import (
    PLATFORM_LIMITS,
    normalise_tag,
    pick_hashtags,
    youtube_description_hashtags,
    youtube_tags,
    youtube_tags_length,
)

DONEGAL = dict(
    place="Gweebarra Bridge",
    area="Gweebarra",
    region="County Donegal",
    country="Ireland",
)


def test_limits():
    assert PLATFORM_LIMITS == {"instagram": 5, "youtube": 3, "facebook": 5, "site": 8}


@pytest.mark.parametrize(
    "text,want",
    [
        ("Sheep's Head", "SheepsHead"),
        ("Côte d'Ivoire", "CoteDIvoire"),
        ("united states", "UnitedStates"),
        ("2nd Street", "2ndStreet"),
        ("1990 road", "1990Road"),
        ("123", ""),
        ("", ""),
        (None, ""),
    ],
)
def test_normalise(text, want):
    assert normalise_tag(text) == want


def test_facebook_matches_framegrade_baseline():
    # regions.hashtags("Ireland", ["Cork", "Kerry"], "Sheep's Head")
    got = pick_hashtags(
        "facebook",
        country="Ireland",
        region=["County Cork", "County Kerry"],
        area="Sheep's Head",
    )
    assert got == ["#Ireland", "#CountyCork", "#CountyKerry", "#SheepsHead"]


def test_facebook_dedupes_case_insensitively():
    got = pick_hashtags("facebook", country="Ireland", area="ireland")
    assert got == ["#Ireland"]


def test_facebook_no_region_is_country_then_area():
    assert pick_hashtags("facebook", country="Ireland", area="Dingle") == [
        "#Ireland",
        "#Dingle",
    ]


def test_media_bridge_country_fallback():
    assert pick_hashtags("instagram", country="united states") == ["#UnitedStates"]
    assert pick_hashtags("instagram") == []


def test_instagram_keeps_most_specific_five():
    got = pick_hashtags(
        "instagram",
        **DONEGAL,
        topics=["Road Trip"],
    )
    assert got == [
        "#GweebarraBridge",
        "#Gweebarra",
        "#CountyDonegal",
        "#Ireland",
        "#RoadTrip",
    ]


def test_instagram_geo_beats_topics():
    got = pick_hashtags(
        "instagram",
        area="Gweebarra",
        region=["County Donegal", "County Mayo"],
        country="Ireland",
        topics=["#RoadTrip", "Hiking"],
    )
    assert got == [
        "#Gweebarra",
        "#CountyDonegal",
        "#CountyMayo",
        "#Ireland",
        "#RoadTrip",
    ]


def test_instagram_media_bridge_six_tags_keep_five_specific():
    # Six tags of a day, Media Bridge keeps area, region, country first.
    got = pick_hashtags(
        "instagram",
        area="Dingle",
        region="County Kerry",
        country="Ireland",
        topics=["A", "B", "C", "D"],
    )
    assert got[:3] == ["#Dingle", "#CountyKerry", "#Ireland"] and len(got) == 5


def test_site_limit_and_override():
    topics = [f"Topic{i}" for i in range(12)]
    assert len(pick_hashtags("site", country="Ireland", topics=topics)) == 8
    assert len(pick_hashtags("site", country="Ireland", topics=topics, limit=2)) == 2
    assert pick_hashtags("site", country="Ireland", limit=0) == []


def test_youtube_description_hashtags_at_most_three():
    got = youtube_description_hashtags(**DONEGAL, topics=["Road Trip"])
    assert got == ["#GweebarraBridge", "#Gweebarra", "#CountyDonegal"]


def test_youtube_tags_plain_specific_first():
    got = youtube_tags(**DONEGAL, topics=["#RoadTrip"])
    assert got == [
        "Gweebarra Bridge",
        "Gweebarra",
        "County Donegal",
        "Ireland",
        "RoadTrip",
    ]
    assert not any("#" in t for t in got)


def test_youtube_length_counting():
    assert youtube_tags_length([]) == 0
    assert youtube_tags_length(["ab"]) == 2
    assert youtube_tags_length(["ab", "c d"]) == 2 + (3 + 2) + 1


def test_youtube_tags_respect_450():
    topics = [f"Topic number {i:03d} extra words here" for i in range(60)]
    got = youtube_tags(**DONEGAL, topics=topics)
    assert youtube_tags_length(got) <= 450
    assert got[:4] == ["Gweebarra Bridge", "Gweebarra", "County Donegal", "Ireland"]
    assert len(got) > 10


def test_youtube_skips_overlong_tag_but_keeps_later_short_one():
    got = youtube_tags(country="Ireland", topics=["x" * 100, "Short"], limit=20)
    assert got == ["Ireland", "Short"]


def test_unknown_platform():
    with pytest.raises(ValueError):
        pick_hashtags("tiktok", country="Ireland")


def test_deterministic():
    assert pick_hashtags("instagram", **DONEGAL) == pick_hashtags(
        "instagram", **DONEGAL
    )


def test_all_digit_tag_is_dropped():
    assert pick_hashtags("instagram", area="1990", country="Ireland") == ["#Ireland"]
    assert youtube_tags(area="1990", country="Ireland") == ["Ireland"]
