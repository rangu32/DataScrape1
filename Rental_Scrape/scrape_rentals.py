
"""
Rental/Product Website Scraper
--------------------------------
- Stays within the target domain and URL path.
- Crawls sections and subsections (e.g., /inventory/*).
- Extracts: Group Name (Category), Product Item Name, Variation, Description, Price, Image URL, Product Page URL.
- Splits variations into separate rows.
- Outputs CSV and Excel.

USAGE:
  python scrape_rentals.py --start-url https://www.perfectpartiesusa.com/inventory/ --out out/perfectpartiesusa

REQUIREMENTS:
  pip install requests beautifulsoup4 lxml pandas

NOTES:
- The scraper uses robust heuristics to adapt to many rental/product sites (WordPress, ERS, WooCommerce-like).
- It never leaves the domain of the start URL.
- You can adjust include/exclude URL patterns via CLI flags.
"""

import argparse
import csv
import re
import time
from collections import deque, defaultdict
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Set, Tuple, Dict, Optional
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup, Tag
import pandas as pd


HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RentalScraper/1.0; +local)"
}
REQUEST_TIMEOUT = 20
RETRY = 2
SLEEP_BETWEEN = 0.8  # be polite


@dataclass
class ProductRow:
    group_name: str
    product_item_name: str
    variation: str
    product_description: str
    product_price: str
    product_image_url: str
    product_page_url: str


def get_soup(url: str) -> Optional[BeautifulSoup]:
    for attempt in range(RETRY):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
            if resp.status_code == 200 and resp.content:
                return BeautifulSoup(resp.content, "lxml")
        except requests.RequestException:
            pass
        time.sleep(1.0 + attempt)
    return None


def is_same_domain(url: str, base_netloc: str) -> bool:
    try:
        return urlparse(url).netloc == "" or urlparse(url).netloc == base_netloc
    except Exception:
        return False


def normalize_url(href: str, base: str) -> str:
    return urljoin(base, href.split("#")[0].strip())


def text_of(el: Optional[Tag]) -> str:
    if not el:
        return ""
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip()


def extract_price(text: str) -> str:
    if not text:
        return ""
    # Match currency formats: $123.45, 123 USD, ₹, etc.
    m = re.search(r"([€£₹$]\s?\d{1,3}(?:[,\d]{0,})?(?:\.\d{1,2})?|\d{1,3}(?:[,\d]{0,})?\s?(USD|EUR|INR))", text, re.I)
    return m.group(0).strip() if m else ""


def guess_category_from_breadcrumbs(soup: BeautifulSoup) -> str:
    # Common breadcrumb selectors
    candidates = [
        ("nav", {"aria-label": re.compile("breadcrumb", re.I)}),
        ("ul", {"class": re.compile("breadcrumb|breadcrumbs", re.I)}),
        ("div", {"class": re.compile("breadcrumb|breadcrumbs", re.I)}),
    ]
    for name, attrs in candidates:
        bc = soup.find(name, attrs=attrs)
        if bc:
            items = [text_of(x) for x in bc.find_all(["a", "li", "span"]) if text_of(x)]
            if items:
                # Use last or second last as category
                return items[-2] if len(items) > 1 else items[-1]
    # Fallback: page title
    h = soup.find(["h1", "h2"], class_=re.compile("title|page-title|entry-title", re.I))
    return text_of(h)


def find_all_links(soup: BeautifulSoup, base_url: str, base_netloc: str,
                   include_patterns: List[re.Pattern], exclude_patterns: List[re.Pattern]) -> Set[str]:
    links: Set[str] = set()
    for a in soup.find_all("a", href=True):
        href = normalize_url(a["href"], base_url)
        if not is_same_domain(href, base_netloc):
            continue
        if any(p.search(href) for p in exclude_patterns):
            continue
        if include_patterns and not any(p.search(href) for p in include_patterns):
            continue
        links.add(href)
    return links


def is_list_page(soup: BeautifulSoup) -> bool:
    # Heuristics: multiple product cards/tiles
    # Look for grids with many links/images, or schema.org ItemList
    if soup.find(attrs={"itemtype": re.compile("ItemList", re.I)}):
        return True
    # Many product cards with images and titles
    cards = soup.select("article, .product, .product-item, .grid-item, .card, .item, .inventory-item")
    return len(cards) >= 6


def parse_list_page(soup: BeautifulSoup, list_url: str) -> List[Tuple[str, str, str]]:
    """
    Returns list of (product_name, product_url, image_url) from a listing page.
    """
    items: List[Tuple[str, str, str]] = []

    # Common card patterns
    selectors = [
        ("a.product, a.woocommerce-LoopProduct-link, .product a, article a"),
        (".item a, .grid-item a, .card a, .inventory-item a, .catalog-item a"),
        ("a[href]"),
    ]
    seen = set()
    for sel in selectors:
        for a in soup.select(sel):
            if not a.get("href"):
                continue
            href = normalize_url(a["href"], list_url)
            title = text_of(a)
            # Prefer inner title elements
            title_el = a.find(["h2", "h3", "h4", "span"], class_=re.compile("title|name|product", re.I))
            if text_of(title_el):
                title = text_of(title_el)
            # image
            img = a.find("img")
            img_url = ""
            if isinstance(img, Tag):
                img_url = img.get("data-src") or img.get("src") or ""
                if img_url:
                    img_url = normalize_url(img_url, list_url)
            key = (href, title)
            if title and href and key not in seen:
                seen.add(key)
                items.append((title, href, img_url))

        if items:
            break

    # De-duplicate by URL
    dedup: Dict[str, Tuple[str, str, str]] = {}
    for name, url, img in items:
        dedup[url] = (name, url, img)
    return list(dedup.values())


def extract_images(soup: BeautifulSoup, page_url: str) -> List[str]:
    images = set()
    # og:image
    og = soup.find("meta", property="og:image")
    if og and og.get("content"):
        images.add(normalize_url(og["content"], page_url))
    # product gallery and main image
    for img in soup.find_all("img"):
        src = img.get("data-src") or img.get("src")
        if not src:
            continue
        src = normalize_url(src, page_url)
        # skip tiny icons
        if re.search(r"\.(svg)$", src, re.I):
            continue
        images.add(src)
    return list(images)


def parse_variations(soup: BeautifulSoup) -> List[str]:
    """
    Try to find variation names (sizes/options). Returns list; if none, return empty list.
    """
    labels = ["variation", "variations", "options", "sizes", "styles", "packages", "themes"]
    # Look for headings that hint at options
    for heading in soup.find_all(["h2", "h3", "h4", "strong"]):
        if any(lb in text_of(heading).lower() for lb in labels):
            # Collect following list items or sibling spans
            bucket = []
            ul = heading.find_next(["ul", "ol"])
            if ul:
                for li in ul.find_all("li"):
                    t = text_of(li)
                    if t:
                        bucket.append(t)
            # Look for select dropdowns
            selects = soup.find_all("select")
            for sel in selects:
                for opt in sel.find_all("option"):
                    t = text_of(opt)
                    if t and t.lower() not in ("choose an option", "select"):
                        bucket.append(t)
            # Dedup / clean
            clean = []
            for x in bucket:
                x = re.sub(r"\s+", " ", x).strip(" -:")
                if x and x not in clean:
                    clean.append(x)
            if clean:
                return clean
    # WooCommerce-like variations
    selects = soup.select("form.variations_form select")
    if selects:
        opts = []
        for sel in selects:
            for opt in sel.find_all("option"):
                t = text_of(opt)
                if t and t.lower() not in ("choose an option", "select"):
                    opts.append(t)
        return list(dict.fromkeys(opts))
    return []


def parse_product_page(soup: BeautifulSoup, page_url: str, fallback_name: str, fallback_group: str) -> List[ProductRow]:
    # Name
    name = text_of(soup.find("h1")) or text_of(soup.find("h2")) or fallback_name
    # Group name via breadcrumbs or fallback
    group = guess_category_from_breadcrumbs(soup) or fallback_group

    # Description - prefer product description containers
    desc_candidates = [
        ({"class": re.compile("product[-_ ]?description|entry[-_ ]?content|woocommerce[-_ ]?product[-_ ]?details", re.I)}),
        ({"id": re.compile("description|tab-description|content", re.I)}),
        ({},),  # fallback: whole article/body text
    ]
    description = ""
    for attrs in desc_candidates:
        if attrs:
            el = soup.find(["div", "section", "article"], attrs=attrs)
        else:
            el = soup.find("article") or soup.find("main") or soup.find("body")
        if el:
            description = text_of(el)
            # Clip very long pages to avoid grabbing entire navigation text
            if len(description) > 4000:
                description = description[:4000]
            if description:
                break

    # Price: from common price containers or any text
    price_el = soup.find(class_=re.compile("price|amount|woocommerce-Price-amount", re.I)) or soup.find(
        id=re.compile("price", re.I))
    price = extract_price(text_of(price_el)) if price_el else ""

    if not price:
        # try in entire text
        price = extract_price(text_of(soup))

    # Images
    images = extract_images(soup, page_url)
    image_url = images[0] if images else ""

    # Variations
    variations = parse_variations(soup)

    rows: List[ProductRow] = []
    if variations:
        for var in variations:
            rows.append(ProductRow(
                group_name=group,
                product_item_name=name,
                variation=var,
                product_description=description,
                product_price=price,
                product_image_url=image_url,
                product_page_url=page_url
            ))
    else:
        rows.append(ProductRow(
            group_name=group,
            product_item_name=name,
            variation="",
            product_description=description,
            product_price=price,
            product_image_url=image_url,
            product_page_url=page_url
        ))
    return rows


def crawl(start_url: str,
          include_regex: List[str],
          exclude_regex: List[str],
          max_pages: int = 2000) -> Tuple[List[ProductRow], Set[str], Set[str]]:

    parsed = urlparse(start_url)
    base_domain = f"{parsed.scheme}://{parsed.netloc}"
    base_netloc = parsed.netloc

    include_patterns = [re.compile(p, re.I) for p in include_regex] if include_regex else []
    exclude_patterns = [re.compile(p, re.I) for p in exclude_regex] if exclude_regex else []

    visited: Set[str] = set()
    product_pages: Set[str] = set()
    list_pages: Set[str] = set()
    queue = deque([start_url])

    results: List[ProductRow] = []

    while queue and len(visited) < max_pages:
        url = queue.popleft()
        if url in visited:
            continue
        visited.add(url)

        soup = get_soup(url)
        if not soup:
            continue
        time.sleep(SLEEP_BETWEEN)

        # Identify list pages and product links
        if is_list_page(soup) or any(p.search(url) for p in include_patterns):
            list_pages.add(url)
            # collect product links from this list page
            for name, prod_url, img in parse_list_page(soup, url):
                if prod_url not in product_pages:
                    product_pages.add(prod_url)

        # Discover more list/section pages within include patterns
        links = find_all_links(soup, url, base_netloc, include_patterns, exclude_patterns)
        for link in links:
            if link not in visited and link not in queue:
                queue.append(link)

    # Now visit product pages
    for i, purl in enumerate(sorted(product_pages)):
        psoup = get_soup(purl)
        if not psoup:
            continue
        time.sleep(SLEEP_BETWEEN)

        # Guess fallback group from parent list page if possible
        fallback_group = ""
        # try to infer group from URL path segments
        path_segs = [seg for seg in urlparse(purl).path.split("/") if seg]
        if len(path_segs) >= 2:
            fallback_group = path_segs[-2].replace("-", " ").title()

        rows = parse_product_page(psoup, purl, fallback_name="", fallback_group=fallback_group)
        results.extend(rows)

    return results, list_pages, product_pages


def save_outputs(rows: List[ProductRow], outbase: str):
    outdir = Path(outbase).parent
    outdir.mkdir(parents=True, exist_ok=True)

    csv_path = f"{outbase}.csv"
    xlsx_path = f"{outbase}.xlsx"

    # Write CSV
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Group Name", "Product Item Name", "Variation", "Product Description", "Product Price", "Product Image URL", "Product Page URL"])
        for r in rows:
            writer.writerow([
                r.group_name, r.product_item_name, r.variation, r.product_description, r.product_price, r.product_image_url, r.product_page_url
            ])

    # Write Excel
    df = pd.DataFrame([asdict(r) for r in rows])
    # Reorder columns for consistency
    df = df[["group_name", "product_item_name", "variation", "product_description", "product_price", "product_image_url", "product_page_url"]]
    df.columns = ["Group Name", "Product Item Name", "Variation", "Product Description", "Product Price", "Product Image URL", "Product Page URL"]
    df.to_excel(xlsx_path, index=False)

    return csv_path, xlsx_path


def main():
    parser = argparse.ArgumentParser(description="Scrape rental/product items from a website (staying within domain).")
    parser.add_argument("--start-url", required=True, help="Starting URL (e.g., https://www.perfectpartiesusa.com/inventory/)")
    parser.add_argument("--out", default="out/rentals", help="Output path base without extension (CSV/XLSX will be created)")
    parser.add_argument("--include", nargs="*", default=[r"/inventory/", r"/rental", r"/category/", r"/catalog"],
                        help="Regex patterns (URL) to INCLUDE during crawl (logical OR).")
    parser.add_argument("--exclude", nargs="*", default=[r"\.(pdf|jpg|jpeg|png|gif|webp|svg)$", r"/cart", r"/checkout", r"/account"],
                        help="Regex patterns (URL) to EXCLUDE during crawl.")
    parser.add_argument("--max-pages", type=int, default=2000, help="Max pages to visit during discovery.")
    args = parser.parse_args()

    rows, list_pages, product_pages = crawl(args.start_url, args.include, args.exclude, max_pages=args.max_pages)

    csv_path, xlsx_path = save_outputs(rows, args.out)

    print(f"Discovered list/section pages: {len(list_pages)}")
    print(f"Discovered product pages: {len(product_pages)}")
    print(f"Wrote: {csv_path}")
    print(f"Wrote: {xlsx_path}")


if __name__ == "__main__":
    main()
