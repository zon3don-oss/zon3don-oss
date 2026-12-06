#!/usr/bin/env python3
"""Regenerate the 'Latest from The Global Plug' card for the GitHub profile.

Reads the channel's videos from YouTube's public RSS feed and writes
profile/cards/12-youtube-feed.svg (Handled violet/gold card system).

The channel ID is resolved at runtime from the @theglobalplug channel page,
so no ID is hardcoded. Fails loudly (non-zero exit, no file written) if any
step fails, so a broken fetch never ships a stale or empty card.

Run by .github/workflows/youtube-feed.yml daily and on demand.
"""
import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

HANDLE_URL = "https://www.youtube.com/@theglobalplug"
OUT = "profile/cards/12-youtube-feed.svg"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}

INK = "#F6F5FC"
MUTED = "#ABA9C2"
LILAC = "#A78BFA"
GOLD = "#C9A24B"
VIOLET = "#7C3AED"
FONT = "Arial, Helvetica, sans-serif"


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", "replace")


def esc(s):
    return html.escape(s, quote=False)


def trunc(s, n):
    return s if len(s) <= n else s[: n - 1].rstrip() + "\u2026"


def main():
    page = get(HANDLE_URL)
    m = re.search(r'"channelId":"(UC[0-9A-Za-z_-]{22})"', page)
    if not m:
        print("ERROR: could not resolve channel ID from", HANDLE_URL, file=sys.stderr)
        return 1
    channel_id = m.group(1)

    rss = get(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}")
    ns = {"a": "http://www.w3.org/2005/Atom"}
    root = ET.fromstring(rss)
    videos = []
    for entry in root.findall("a:entry", ns)[:3]:
        title = entry.findtext("a:title", "", ns)
        link = entry.find("a:link", ns)
        href = link.get("href") if link is not None else ""
        published = entry.findtext("a:published", "", ns)
        try:
            date = datetime.fromisoformat(published.replace("Z", "+00:00")).strftime("%b %-d, %Y")
        except ValueError:
            date = published[:10]
        if title and href:
            videos.append((title, href, date))
    if len(videos) < 1:
        print("ERROR: RSS feed returned no videos for", channel_id, file=sys.stderr)
        return 1

    rows = []
    y = 88
    for title, href, date in videos:
        rows.append(
            f'  <a href="{esc(href)}"><text x="28" y="{y}" font-family="{FONT}" font-size="15" fill="{GOLD}">&#9654;</text>'
            f'<text x="52" y="{y}" font-family="{FONT}" font-size="15" fill="{INK}">{esc(trunc(title, 64))}</text>'
            f'<text x="772" y="{y}" font-family="{FONT}" font-size="12.5" fill="{MUTED}" text-anchor="end">{esc(date)}</text></a>'
        )
        y += 34
    h = 74 + len(videos) * 34 + 28
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="{h}" viewBox="0 0 800 {h}">
  <defs><linearGradient id="bgY" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0C0C17"/><stop offset="1" stop-color="#040409"/></linearGradient></defs>
  <rect width="800" height="{h}" rx="16" fill="url(#bgY)"/>
  <rect width="800" height="{h}" rx="16" fill="none" stroke="{VIOLET}" stroke-opacity="0.45"/>
  <text x="28" y="40" font-family="{FONT}" font-size="13" font-weight="700" letter-spacing="3" fill="{LILAC}">LATEST FROM THE GLOBAL PLUG</text>
  <text x="772" y="40" font-family="{FONT}" font-size="12" fill="{MUTED}" text-anchor="end">YOUTUBE &#183; AUTO-UPDATED DAILY</text>
  <rect x="28" y="50" width="40" height="3" fill="{GOLD}"/>
{chr(10).join(rows)}
  <text x="28" y="{h - 14}" font-family="{FONT}" font-size="12" fill="{MUTED}">economics, explained in motion &#183; youtube.com/@theglobalplug</text>
</svg>
"""
    with open(OUT, "w") as f:
        f.write(svg)
    print(f"wrote {OUT} with {len(videos)} videos from {channel_id}")
    for title, _, date in videos:
        print(f"  - {date}: {title}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
