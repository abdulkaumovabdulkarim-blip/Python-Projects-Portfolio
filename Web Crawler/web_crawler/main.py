# main.py
# PYTHON PROJECTS - "Web Crawler"

# Abdulqayumov Abdukarim

import json
import time
from collections import deque
from urllib.parse import urljoin, urldefrag, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "SimpleWebCrawler/1.0"}
DELAY = 1  # seconds between requests (politeness)
TIMEOUT = 10
OUTPUT_FILE = "crawled_data.json"


def normalize_url(base_url, href):
    # Turn a relative link into an absolute one and drop the #fragment.
    absolute = urljoin(base_url, href)
    absolute, _ = urldefrag(absolute)
    return absolute.rstrip("/") if urlparse(absolute).path in ("", "/") else absolute


def is_internal(url, domain):
    return urlparse(url).netloc == domain


def is_http(url):
    return urlparse(url).scheme in ("http", "https")


def fetch(url):
    # Return (status_text, html or None).
    try:
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    except requests.RequestException as error:
        return f"Error: {type(error).__name__}", None

    status = f"{response.status_code} {response.reason}"
    content_type = response.headers.get("Content-Type", "")
    if response.status_code == 200 and "text/html" in content_type:
        return status, response.text
    return status, None


def parse(html, base_url):
    # Return (title, list of absolute links) from an HTML page.
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else "(no title)"

    links = []
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if href.startswith(("mailto:", "tel:", "javascript:")):
            continue
        link = normalize_url(base_url, href)
        if is_http(link):
            links.append(link)
    return title, links


def load_robots(start_url):
    parsed = urlparse(start_url)
    robots = RobotFileParser()
    robots.set_url(f"{parsed.scheme}://{parsed.netloc}/robots.txt")
    try:
        robots.read()
    except Exception:
        return None
    return robots


def crawl(start_url, max_depth):
    domain = urlparse(start_url).netloc
    robots = load_robots(start_url)

    visited = set()
    all_links = set()
    pages = {}      # url -> title
    tree = {}       # parent url -> list of child urls
    queue = deque([(start_url, 0, None)])

    while queue:
        url, depth, parent = queue.popleft()
        if url in visited:
            continue
        if robots and not robots.can_fetch(HEADERS["User-Agent"], url):
            print(f"[Depth {depth}] Skipped (robots.txt): {url}")
            continue

        visited.add(url)
        if parent:
            tree.setdefault(parent, []).append(url)

        action = "Fetching" if depth == 0 else "Crawling"
        print(f"\n[Depth {depth}] {action}: {url} ...", end=" ")
        status, html = fetch(url)
        print(f"(Status: {status})")
        time.sleep(DELAY)

        if html is None:
            pages[url] = None
            continue

        title, links = parse(html, url)
        pages[url] = title
        all_links.update(links)
        print(f'  -> Found Title: "{title}"')

        internal = [link for link in dict.fromkeys(links) if is_internal(link, domain)]
        if depth == 0:
            print(f"  -> Extracted {len(internal)} internal links.")

        if depth < max_depth:
            for link in internal:
                if link not in visited:
                    queue.append((link, depth + 1, url))

    return pages, all_links, tree


def print_tree(url, tree, pages, indent=0):
    title = pages.get(url) or "(no title)"
    print(f"{'    ' * indent}{'└── ' if indent else ''}{url}  [{title}]")
    for child in tree.get(url, []):
        print_tree(child, tree, pages, indent + 1)


def save(pages, all_links, path=OUTPUT_FILE):
    data = {
        "pages": [{"url": u, "title": t} for u, t in pages.items()],
        "all_links": sorted(all_links),
    }
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def main():
    print("--- Web Crawler Initialised ---")
    start_url = input("Enter Target URL: ").strip()
    if not start_url.startswith(("http://", "https://")):
        start_url = "https://" + start_url
    start_url = normalize_url(start_url, start_url)

    try:
        max_depth = int(input("Enter Max Depth (1-3): "))
    except ValueError:
        max_depth = 1
    max_depth = max(1, min(3, max_depth))

    pages, all_links, tree = crawl(start_url, max_depth)

    print("\n--- Link Hierarchy ---")
    print_tree(start_url, tree, pages)

    save(pages, all_links)
    print("\n--- Crawl Summary ---")
    print(f"Total Pages Visited: {len(pages)}")
    print(f"Total Unique Links Discovered: {len(all_links)}")
    print(f"Results saved to `{OUTPUT_FILE}`!")


if __name__ == "__main__":
    main()
