from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

SITE = "https://www.nightsoundsradio.org/"


def parse_broadcasts(html: str, base_url: str = SITE) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    results = []
    today = soup.select_one("div.todayclip h1")
    date = soup.select_one("div.todayclip h3")
    first_source = soup.select_one("audio.todayclip source[src]")
    if today and date and first_source:
        results.append(_broadcast(today.get_text(" ", strip=True), date.get_text(strip=True),
                                  first_source["src"], base_url, "%m/%d/%Y"))

    previous = soup.find("h2", string=re.compile(r"Previous Broadcasts", re.I))
    if previous:
        for audio in previous.find_all_next("audio"):
            # Only the list in the same column is part of Previous Broadcasts.
            if previous.parent not in audio.parents:
                break
            source = audio.select_one("source[src]")
            label = audio.parent.find_previous_sibling("div") if audio.parent else None
            match = re.match(r"^\s*(\d{1,2}/\d{1,2}/\d{2})\s*-\s*(.+?)\s*$",
                             label.get_text(" ", strip=True) if label else "")
            if source and match:
                results.append(_broadcast(match.group(2), match.group(1), source["src"],
                                          base_url, "%m/%d/%y"))
    if not results:
        raise ValueError("No broadcasts found. The Nightsounds website may have changed.")
    return results


def _broadcast(title: str, date: str, source: str, base_url: str, fmt: str) -> dict:
    url = urljoin(base_url, source)
    if urlparse(url).scheme != "https" or urlparse(url).hostname != urlparse(base_url).hostname:
        raise ValueError(f"Unexpected audio URL: {url}")
    return {
        "title": title,
        "broadcast_date": datetime.strptime(date, fmt).date().isoformat(),
        "audio_url": url,
    }


def fetch_broadcasts() -> list[dict]:
    request = Request(SITE, headers={"User-Agent": "NightsoundsArchiver/0.1"})
    with urlopen(request, timeout=30) as response:
        return parse_broadcasts(response.read().decode("utf-8"), response.geturl())
