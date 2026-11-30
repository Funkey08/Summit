# Website logos (Rules page)

One SVG per blocked site, named by its domain (`<domain>.svg`), for every
domain in `Blocklist.siteGroups` (Packages/SummitKit/Sources/SummitCore/Blocklist.swift).
Regenerate with `python3 tools/assets/logos.py` (needs network).

## Format

- `viewBox="0 0 24 24"`.
- **Simple Icons marks** (`data-source="simple-icons"`): one monochrome `<path>`
  with no fill, exactly as published. Draw it in the brand colour from
  `data-color`, or in a single neutral ink to match the notebook (Simple Icons
  marks are designed to be one colour). `data-slug` is the Simple Icons slug.
- **Monograms** (`data-source="monogram"`): the brand has no mark in Simple
  Icons (removed at the brand owner's request, or never added). A neutral
  rounded tile (`class="tile"`, fill `#6B6F76`) with a stroked white letter
  (`class="glyph"`). These are not the brands' logos, only a placeholder
  initial; the UI should show the site's name next to them.

## Licence

Simple Icons (https://github.com/simple-icons/simple-icons) releases its SVGs
under CC0 1.0 (public domain dedication). The marks themselves remain
trademarks of their owners; Simple Icons' legal disclaimer applies (use them
to refer to the brand, not to imply endorsement). Monograms are drawn for
Summit.

| Domain | Site | Simple Icons slug | Colour | Source |
|---|---|---|---|---|
| `instagram.com` | Instagram | `instagram` | `#FF0069` | Simple Icons, CC0 1.0 |
| `tiktok.com` | TikTok | `tiktok` | `#000000` | Simple Icons, CC0 1.0 |
| `x.com` | X (Twitter) | `x` | `#000000` | Simple Icons, CC0 1.0 |
| `facebook.com` | Facebook | `facebook` | `#0866FF` | Simple Icons, CC0 1.0 |
| `reddit.com` | Reddit | `reddit` | `#FF4500` | Simple Icons, CC0 1.0 |
| `youtube.com` | YouTube | `youtube` | `#FF0000` | Simple Icons, CC0 1.0 |
| `snapchat.com` | Snapchat | `snapchat` | `#FFFC00` | Simple Icons, CC0 1.0 |
| `threads.net` | Threads | `threads` | `#000000` | Simple Icons, CC0 1.0 |
| `pinterest.com` | Pinterest | `pinterest` | `#BD081C` | Simple Icons, CC0 1.0 |
| `linkedin.com` | LinkedIn | none: monogram "in" | `#6B6F76` (neutral) | drawn for Summit |
| `tumblr.com` | Tumblr | `tumblr` | `#36465D` | Simple Icons, CC0 1.0 |
| `bsky.app` | Bluesky | `bluesky` | `#1185FE` | Simple Icons, CC0 1.0 |
| `mastodon.social` | Mastodon | `mastodon` | `#6364FF` | Simple Icons, CC0 1.0 |
| `discord.com` | Discord | `discord` | `#5865F2` | Simple Icons, CC0 1.0 |
| `netflix.com` | Netflix | `netflix` | `#E50914` | Simple Icons, CC0 1.0 |
| `twitch.tv` | Twitch | `twitch` | `#9146FF` | Simple Icons, CC0 1.0 |
| `primevideo.com` | Prime Video | none: monogram "P" | `#6B6F76` (neutral) | drawn for Summit |
| `disneyplus.com` | Disney+ | none: monogram "D+" | `#6B6F76` (neutral) | drawn for Summit |
| `max.com` | Max | `max` | `#525252` | Simple Icons, CC0 1.0 |
| `hulu.com` | Hulu | none: monogram "h" | `#6B6F76` (neutral) | drawn for Summit |
| `news.ycombinator.com` | Hacker News | `ycombinator` | `#F0652F` | Simple Icons, CC0 1.0 |
| `nytimes.com` | New York Times | `newyorktimes` | `#000000` | Simple Icons, CC0 1.0 |
| `cnn.com` | CNN | `cnn` | `#CC0000` | Simple Icons, CC0 1.0 |
| `bbc.com` | BBC | none: monogram "B" | `#6B6F76` (neutral) | drawn for Summit |
| `theguardian.com` | The Guardian | `theguardian` | `#052962` | Simple Icons, CC0 1.0 |
| `cbc.ca` | CBC | `cbc` | `#E60505` | Simple Icons, CC0 1.0 |
| `amazon.com` | Amazon | none: monogram "a" | `#6B6F76` (neutral) | drawn for Summit |
| `ebay.com` | eBay | `ebay` | `#E53238` | Simple Icons, CC0 1.0 |
| `etsy.com` | Etsy | `etsy` | `#F16521` | Simple Icons, CC0 1.0 |
| `temu.com` | Temu | none: monogram "T" | `#6B6F76` (neutral) | drawn for Summit |
| `shein.com` | Shein | none: monogram "S" | `#6B6F76` (neutral) | drawn for Summit |
| `aliexpress.com` | AliExpress | `aliexpress` | `#FF4747` | Simple Icons, CC0 1.0 |
