# Social hashtags per platform

`seo_manager.generation.social_tags` picks hashtags for journal posts and
reels. It is pure and deterministic (no I/O), so callers such as Framegrade and
Media Bridge can use it instead of keeping their own tag logic.

## Limits

| Platform | Limit |
| --- | --- |
| `instagram` | 5, counted across the caption and the first comment together |
| `youtube` | description: 3 hashtags; tags field: 450 characters |
| `facebook` | 5 (soft cap; no hard limit, a few read better) |
| `site` | 8 |

YouTube's tag count joins tags with commas and adds 2 for a tag that contains a
space (it is quoted). `youtube_tags_length` applies that rule.

## Order

- Instagram: place, area, region(s), country (most specific first), then topics.
- Facebook and site: `#Country`, one tag per region, the area, the place, then topics.
- YouTube description hashtags use the Instagram order, cut to 3.
- `youtube_tags` returns plain tags (no `#`) in the Instagram order, keeping
  spaces in place names, topics last; a tag that no longer fits is skipped.

Tags are CamelCase: accents and punctuation dropped, no spaces, digits
kept (`#2ndStreet`) but an all-digit tag dropped (it does not link), at most 40 characters; duplicates drop case-insensitively. Pass the
region as the viewer reads it (`County Donegal`); `region` may be a list.

```python
pick_hashtags("instagram", place="Gweebarra Bridge", area="Gweebarra",
              region="County Donegal", country="Ireland", topics=["Road Trip"])
# ['#GweebarraBridge', '#Gweebarra', '#CountyDonegal', '#Ireland', '#RoadTrip']
```
