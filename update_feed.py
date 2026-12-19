import html
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime
import requests

SHOW_JSON_URL = "https://www.raiplaysound.it/programmi/ilruggitodelconiglio.json"
SHOW_PAGE_URL = "https://www.raiplaysound.it/programmi/ilruggitodelconiglio"
FEED_URL = "https://monsterkingu.github.io/ilruggito-feed/feed_ilruggitodelconiglio.xml"
OUTPUT_FILE = "feed_ilruggitodelconiglio.xml"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; PodcastFeedGenerator/1.0)"
}


def parse_date(date_str: str) -> str:
    for fmt in ("%d-%m-%Y", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(date_str.strip(), fmt).replace(tzinfo=timezone.utc)
            return format_datetime(dt)
        except ValueError:
            continue
    return format_datetime(datetime.now(timezone.utc))


def build_feed():
    resp = requests.get(SHOW_JSON_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    title = data.get("title", "Il Ruggito del Coniglio")
    podcast_info = data.get("podcast_info", {})
    description = podcast_info.get("description") or data.get("description", "")
    image_url = ""
    images = podcast_info.get("images") or data.get("images") or {}
    if isinstance(images, dict):
        rel = images.get("square") or images.get("landscape") or ""
        if rel:
            image_url = rel if rel.startswith("http") else f"https://www.raiplaysound.it{rel}"

    items = []
    block = data.get("block", {})
    cards = block.get("cards", [])
    if not cards and isinstance(data.get("cards"), list):
        cards = data["cards"]

    for card in cards:
        audio = card.get("audio") or {}
        audio_url = audio.get("url") or card.get("track_info", {}).get("media_url")
        if not audio_url:
            continue

        ep_title = card.get("episode_title") or card.get("name") or "Puntata"
        ep_desc = card.get("description") or ep_title
        ep_date = card.get("create_date") or card.get("date_published") or ""
        ep_duration = audio.get("duration") or ""
        ep_id = card.get("uniquename") or card.get("id") or audio_url
        ep_link = card.get("weblink") or ""
        if ep_link and not ep_link.startswith("http"):
            ep_link = f"https://www.raiplaysound.it{ep_link}"

        items.append({
            "title": ep_title,
            "guid": f"ruggito-{ep_id}",
            "pubDate": parse_date(ep_date) if ep_date else format_datetime(datetime.now(timezone.utc)),
            "link": ep_link or SHOW_PAGE_URL,
            "description": ep_desc,
            "audio_url": audio_url,
            "duration": ep_duration,
        })

    ET.register_namespace("itunes", "http://www.itunes.com/dtds/podcast-1.0.dtd")
    ET.register_namespace("atom", "http://www.w3.org/2005/Atom")

    rss = ET.Element(
        "rss",
        {
            "version": "2.0",
            "xmlns:itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd",
            "xmlns:atom": "http://www.w3.org/2005/Atom",
        },
    )
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = title
    ET.SubElement(channel, "description").text = html.unescape(description)
    ET.SubElement(channel, "link").text = SHOW_PAGE_URL
    ET.SubElement(
        channel,
        "{http://www.w3.org/2005/Atom}link",
        {
            "href": FEED_URL,
            "rel": "self",
            "type": "application/rss+xml",
        },
    )
    ET.SubElement(channel, "language").text = "it-it"
    ET.SubElement(channel, "lastBuildDate").text = format_datetime(datetime.now(timezone.utc))
    ET.SubElement(channel, "{http://www.itunes.com/dtds/podcast-1.0.dtd}author").text = "RaiPlaySound"
    ET.SubElement(channel, "{http://www.itunes.com/dtds/podcast-1.0.dtd}explicit").text = "false"
    ET.SubElement(
        channel,
        "{http://www.itunes.com/dtds/podcast-1.0.dtd}category",
        {"text": "Comedy"},
    )

    if image_url:
        img = ET.SubElement(channel, "image")
        ET.SubElement(img, "url").text = image_url
        ET.SubElement(img, "title").text = title
        ET.SubElement(img, "link").text = SHOW_PAGE_URL
        ET.SubElement(
            channel,
            "{http://www.itunes.com/dtds/podcast-1.0.dtd}image",
            {"href": image_url},
        )

    for item in items:
        el = ET.SubElement(channel, "item")
        ET.SubElement(el, "title").text = item["title"]
        ET.SubElement(el, "guid", {"isPermaLink": "false"}).text = item["guid"]
        ET.SubElement(el, "pubDate").text = item["pubDate"]
        ET.SubElement(el, "link").text = item["link"]
        ET.SubElement(el, "description").text = html.unescape(item["description"])
        ET.SubElement(el, "enclosure", {"url": item["audio_url"], "type": "audio/mpeg"})
        ET.SubElement(el, "{http://www.itunes.com/dtds/podcast-1.0.dtd}title").text = item["title"]
        ET.SubElement(el, "{http://www.itunes.com/dtds/podcast-1.0.dtd}summary").text = html.unescape(item["description"])
        ET.SubElement(el, "{http://www.itunes.com/dtds/podcast-1.0.dtd}explicit").text = "false"
        if item["duration"]:
            ET.SubElement(el, "{http://www.itunes.com/dtds/podcast-1.0.dtd}duration").text = item["duration"]
        if image_url:
            ET.SubElement(
                el,
                "{http://www.itunes.com/dtds/podcast-1.0.dtd}image",
                {"href": image_url},
            )

    tree = ET.ElementTree(rss)
    ET.indent(tree, space="  ")
    tree.write(OUTPUT_FILE, encoding="utf-8", xml_declaration=True)
    print(f"Salvati {len(items)} episodi in {OUTPUT_FILE}")


if __name__ == "__main__":
    build_feed()
