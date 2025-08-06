import re
import json
import textstat
import requests
from bs4 import BeautifulSoup
from collections import Counter
from urllib.parse import urljoin, urlparse
import language_tool_python

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

tool = language_tool_python.LanguageTool('en-US')


def keyword_density(text):
    words = re.findall(r'\b\w+\b', text.lower())
    freq = Counter(w for w in words if len(w) > 3)
    total = sum(freq.values())
    return sorted([(k, round(v / total * 100, 2)) for k, v in freq.items() if v > 1], key=lambda x: -x[1])[:10]


def get_image_size_kb(src_url, base_url):
    try:
        full_url = urljoin(base_url, src_url)
        res = requests.get(full_url, headers=HEADERS, timeout=5)
        size_kb = len(res.content) / 1024
        return round(size_kb, 1)
    except:
        return 0.0


def analyze_page(url, html):
    soup = BeautifulSoup(html, "html.parser")

    title_tag = soup.title
    meta_desc_tag = soup.find("meta", attrs={"name": "description"})
    canonical_tag = soup.find("link", rel="canonical")
    robots_tag = soup.find("meta", attrs={"name": "robots"})
    viewport_tag = soup.find("meta", attrs={"name": "viewport"})

    text = soup.get_text(separator=" ", strip=True)
    html_str = str(soup)

    domain = urlparse(url).netloc
    anchors = soup.find_all("a", href=True)
    internal = external = 0
    for a in anchors:
        href = urljoin(url, a['href'])
        if domain in href:
            internal += 1
        else:
            external += 1

    imgs = soup.find_all("img")
    missing_alt = 0
    large_images = small_images = ideal_images = 0

    for img in imgs:
        if not img.get("alt"):
            missing_alt += 1
        src = img.get("src")
        if not src:
            continue
        size_kb = get_image_size_kb(src, url)
        if size_kb < 5:
            small_images += 1
        elif size_kb > 250:
            large_images += 1
        else:
            ideal_images += 1

    heading_tags = soup.find_all(re.compile('^h[1-6]$'))
    heading_order = [h.name for h in heading_tags]
    h1_count = len(soup.find_all("h1"))

    schema_types = []
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string)
            if isinstance(data, dict) and "@type" in data:
                schema_types.append(data["@type"])
            elif isinstance(data, list):
                for d in data:
                    if isinstance(d, dict) and "@type" in d:
                        schema_types.append(d["@type"])
        except:
            continue

    readability_score = textstat.flesch_reading_ease(text)
    word_count = len(text.split())

    matches = tool.check(text[:1000])
    grammar_errors = len(matches)

    return {
        "url": url,
        "title": title_tag.text.strip() if title_tag else "",
        "meta_description": meta_desc_tag.get("content", "").strip() if meta_desc_tag else "",
        "h1_count": h1_count,
        "heading_order": ", ".join(heading_order),
        "missing_alt_tags": missing_alt,
        "total_images": len(imgs),
        "small_images": small_images,
        "large_images": large_images,
        "ideal_images": ideal_images,
        "internal_links": internal,
        "external_links": external,
        "canonical_tag": bool(canonical_tag),
        "robots_meta": robots_tag.get("content", "") if robots_tag else "",
        "viewport_present": "width=device-width" in viewport_tag.get("content", "") if viewport_tag else False,
        "schema_types": ", ".join(schema_types),
        "opengraph_tags": len(soup.find_all("meta", property=re.compile("^og:"))),
        "twitter_tags": len(soup.find_all("meta", attrs={"name": re.compile("^twitter:")})),
        "word_count": word_count,
        "readability_score": readability_score,
        "grammar_errors": grammar_errors,
        "text_to_html_ratio": round(len(text) / len(html_str), 3) if html_str else 0,
        "top_keywords": keyword_density(text)
    }
