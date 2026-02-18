import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
from urllib.parse import urljoin

BASE_URL = "https://www.perfectpartiesusa.com/inventory/inflatables/"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def get_product_links():
    """
    Fetch the main listing page and extract each product page URL
    using the WooCommerce product grid structure.
    """
    resp = requests.get(BASE_URL, headers=HEADERS)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    links = set()
    # WooCommerce loop product links
    for a in soup.select("ul.products li.product a.woocommerce-LoopProduct-link"):
        href = a.get("href")
        if href and "/inventory/inflatables/" in href:
            links.add(href)
    return sorted(links)

def parse_product_page(url):
    """
    Visit an individual product page and extract:
    - Name
    - Description
    - Price
    - Image URL
    - Specs: PeoplePer Hour, Dedicated20amp Circuits, Set-upTime, SpaceRequired
    """
    resp = requests.get(url, headers=HEADERS)
    if resp.status_code != 200:
        print(f"Warning: {url} returned {resp.status_code}")
        return None
    soup = BeautifulSoup(resp.text, "html.parser")

    name = soup.select_one("h1.product_title, h1.entry-title")
    description = ""
    desc_el = soup.select_one(".woocommerce-product-details__short-description, .product-description, .entry-content")
    if desc_el:
        description = desc_el.get_text(" ", strip=True)

    price = ""
    price_el = soup.select_one(".price .woocommerce-Price-amount, .price")
    if price_el:
        price = price_el.get_text(strip=True).replace("from", "").strip()

    specs = {}
    # specs are in table rows within .product_meta or .woocommerce-product-details__meta
    for row in soup.select(".product_meta tr, .woocommerce-product-details__meta tr"):
        cells = row.find_all(["th", "td"])
        if len(cells) == 2:
            key = cells[0].get_text(strip=True).rstrip(":")
            val = cells[1].get_text(" ", strip=True)
            specs[key] = val

    image_el = soup.select_one(".woocommerce-product-gallery__image img, img.wp-post-image")
    image_url = image_el["src"] if image_el else ""

    return {
        "Name": name.get_text(strip=True) if name else "",
        "Description": description,
        "Price": price,
        "Unit": "Each",
        "Item_Image URL": image_url,
        "Capacity": specs.get("PeoplePer Hour", ""),
        "PowerReq": specs.get("Dedicated20amp Circuits", specs.get("Dedicated", "")),
        "SetupTime": specs.get("Set-upTime", specs.get("Set-upTime", "")),
        "SpaceRequired": specs.get("SpaceRequired", "")
    }

def categorize(name):
    n = name.lower()
    if any(x in n for x in ["obstacle", "course", "challenge"]):
        return "Obstacle Course"
    if any(x in n for x in ["sports", "arena", "basketball", "football", "soccer"]):
        return "Sports Games"
    if any(x in n for x in ["slide", "climb"]):
        return "Slides & Climbs"
    if any(x in n for x in ["bounce", "bouncer", "jump", "moonwalk"]):
        return "Bounce Houses"
    if any(x in n for x in ["water", "slip"]):
        return "Water Games"
    if any(x in n for x in ["maze", "house", "playland"]):
        return "Interactive Games"
    if any(x in n for x in ["casino", "carnival"]):
        return "Casino & Carnival"
    if any(x in n for x in ["halloween", "christmas", "pumpkin", "snow"]):
        return "Seasonal"
    if any(x in n for x in ["cotton candy", "popcorn", "bar"]):
        return "Food Service"
    if any(x in n for x in ["laser", "zombie", "alien"]):
        return "Themed Adventures"
    return "Entertainment"

def build_dataframe(items):
    """
    Map the extracted items into the RentalItem template (43 columns).
    """
    rows = []
    for idx, item in enumerate(items, start=1):
        if not item or not item["Name"]:
            continue
        ext_id = f"US-PP-INF-{idx:03d}"
        space = item["SpaceRequired"].split("x") if item["SpaceRequired"] else ["", "", ""]
        rows.append({
            "Action": "New",
            "ExtId": ext_id,
            "Section": "Inflatables",
            "Category": categorize(item["Name"]),
            "RentalSectionCategoryDropDowns": "Fun-Games",
            "ResourceItemRentalExtid": f"{ext_id}-RENT",
            "Name": item["Name"],
            "Description": item["Description"],
            "Theme_dropdown": "Entertainment",
            "Duration": "",
            "UnitType_dropdowns": "Each",
            "Installation Requirements": f"Level ground, access for setup crew, {item['PowerReq']} circuits",
            "Delivery Requirements": "Accessible location for delivery truck",
            "Delivery Fee": "",
            "Installation Fee": "",
            "minServes": "",
            "maxServes": item["Capacity"],
            "Price": item["Price"],
            "Unit": item["Unit"],
            "Item_Image URL": item["Item_Image URL"],
            "Variation Name": "",
            "Variation Description": "",
            "Variation Price": "",
            "Unit.1": "",
            "VariationTheme": "",
            "VariationThemename_dropdowns": "",
            "minServes.1": "",
            "maxServes.1": "",
            "Variation_Item_Image URL": "",
            "brand": "Perfect Parties USA",
            "material": "Commercial Grade Vinyl",
            "powerReq": item["PowerReq"],
            "capacity": item["Capacity"],
            "capacityUnit": "Persons",
            "diameter": "",
            "length": space[0].strip(),
            "width": space[1].strip(),
            "height": space[2].strip(),
            "depth": "",
            "dimensionUnit": "Feet" if item["SpaceRequired"] else "",
            "weight": "",
            "weightUnit": "",
            "description": item["Description"]
        })
    cols = [
        "Action", "ExtId", "Section", "Category", "RentalSectionCategoryDropDowns",
        "ResourceItemRentalExtid", "Name", "Description", "Theme_dropdown",
        "Duration", "UnitType_dropdowns", "Installation Requirements", "Delivery Requirements",
        "Delivery Fee", "Installation Fee", "minServes", "maxServes",
        "Price", "Unit", "Item_Image URL", "Variation Name", "Variation Description",
        "Variation Price", "Unit.1", "VariationTheme", "VariationThemename_dropdowns",
        "minServes.1", "maxServes.1", "Variation_Item_Image URL", "brand", "material",
        "powerReq", "capacity", "capacityUnit", "diameter", "length", "width", "height",
        "depth", "dimensionUnit", "weight", "weightUnit", "description"
    ]
    return pd.DataFrame(rows, columns=cols)

def main():
    print("Fetching product links...")
    links = get_product_links()
    print(f"Found {len(links)} products.")

    items = []
    for url in links:
        time.sleep(0.3)
        print(f"Parsing {url}")
        item = parse_product_page(url)
        items.append(item)

    df = build_dataframe(items)
    df.to_csv("inflatable_inventory_extracted.csv", index=False)
    print("Saved data to inflatable_inventory_extracted.csv")

if __name__ == "__main__":
    main()
