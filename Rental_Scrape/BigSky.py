# bigsky_scraper_fixed.py
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time
import csv
import re

BASE_URL = "https://bigskytent.com/"
OUTPUT_FILE = "bigsky_rentals.csv"

# Set up headless browser
chrome_options = Options()
# chrome_options.add_argument("--headless")  # Uncomment to run in background
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)

# Prepare CSV
fieldnames = [
    "Group Name", "Product Item Name", "Variation", "Product Description",
    "Product Price", "Product Unit", "Product Image URL",
    "Product Dimensions", "Product Page URL"
]

with open(OUTPUT_FILE, mode='w', newline='', encoding='utf-8') as file:
    writer = csv.DictWriter(file, fieldnames=fieldnames)
    writer.writeheader()

all_products = []

# Navigate to site
driver.get(BASE_URL)
wait = WebDriverWait(driver, 10)
time.sleep(5)

# Try to close cookie banner
try:
    close_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button[aria-label='Close']")))
    close_btn.click()
    time.sleep(1)
except Exception:
    pass

# === MANUALLY DEFINE KNOWN CATEGORIES ===
category_urls = [
    "https://bigskytent.com/tents",
    "https://bigskytent.com/flooring",
    "https://bigskytent.com/lighting",

]

print(f"Scraping from {len(category_urls)} known categories...")

for category_url in category_urls:
    driver.get(category_url)
    time.sleep(3)

    # Extract group name from URL or page title
    try:
        group_name_elem = driver.find_element(By.CSS_SELECTOR, "h1.page-title")
        group_name = group_name_elem.text.strip()
    except:
        group_name = re.split(r'[/?#]', category_url)[-2].replace('-', ' ').replace('_', ' ').title()

    print(f"\n📌 Scraping category: {group_name}")

    # Find all product links on the page
    try:
        product_anchors = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "a.woocommerce-LoopProduct-link")))
        product_urls = [a.get_attribute("href") for a in product_anchors if '/product/' in a.get_attribute("href")]
        product_urls = list(set(product_urls))  # Remove duplicates
    except Exception as e:
        print(f"⚠️ No products found in {group_name}: {e}")
        continue

    print(f"Found {len(product_urls)} products in {group_name}")

    for product_url in product_urls:
        try:
            driver.get(product_url)
            time.sleep(3)

            # Product Name
            try:
                name = driver.find_element(By.CSS_SELECTOR, "h1.product_title").text.strip()
            except:
                print(f"Skipping product (no name): {product_url}")
                continue

            # Description (short description)
            try:
                desc_elem = driver.find_element(By.CSS_SELECTOR, "div.woocommerce-product-details__short-description")
                description = desc_elem.get_attribute("innerText").strip()
            except:
                description = ""

            # Price
            try:
                price_container = driver.find_element(By.CSS_SELECTOR, "p.price")
                price_text = price_container.text.strip()
                # Extract first number (numeric price only)
                price_match = re.search(r'[\d,]+\.?\d*', price_text)
                price = price_match.group() if price_match else ""
            except:
                price = ""

            # Unit
            unit = "Each"
            if "/ Day" in price_text or "/day" in price_text:
                unit = "per Day"
            elif "/ Week" in price_text or "/week" in price_text:
                unit = "per Week"

            # Image URL
            try:
                image_url = driver.find_element(By.CSS_SELECTOR, "figure.woocommerce-product-gallery__wrapper img").get_attribute("src")
            except:
                image_url = ""

            # Dimensions (look in product meta)
            try:
                dimensions = ""
                tables = driver.find_elements(By.CSS_SELECTOR, "table.woocommerce-product-attributes")
                for table in tables:
                    rows = table.find_elements(By.TAG_NAME, "tr")
                    for row in rows:
                        try:
                            label = row.find_element(By.CSS_SELECTOR, "th").text
                            value = row.find_element(By.CSS_SELECTOR, "td").text
                            if "Size" in label or "Dimension" in label or "Dimensions" in label:
                                dimensions = value
                                break
                        except:
                            continue
                    if dimensions:
                        break
            except:
                dimensions = ""

            # Check for Variations (e.g., dropdowns for size/theme)
            try:
                select_elements = driver.find_elements(By.CSS_SELECTOR, "select[id^='pa_'], select[name^='attribute']")
                if select_elements:
                    # Get variation name from dropdown options
                    for sel in select_elements:
                        options = sel.find_elements(By.TAG_NAME, "option")[1:]  # Skip empty
                        for opt in options:
                            variation_name = opt.get_attribute("value").strip().title()
                            if variation_name:
                                all_products.append({
                                    "Group Name": group_name,
                                    "Product Item Name": name,
                                    "Variation": variation_name,
                                    "Product Description": description,
                                    "Product Price": price,
                                    "Product Unit": unit,
                                    "Product Image URL": image_url,
                                    "Product Dimensions": dimensions,
                                    "Product Page URL": product_url
                                })
                else:
                    # No variations
                    all_products.append({
                        "Group Name": group_name,
                        "Product Item Name": name,
                        "Variation": "",
                        "Product Description": description,
                        "Product Price": price,
                        "Product Unit": unit,
                        "Product Image URL": image_url,
                        "Product Dimensions": dimensions,
                        "Product Page URL": product_url
                    })
            except Exception as e:
                print(f"Error handling variations: {e}")
                all_products.append({
                    "Group Name": group_name,
                    "Product Item Name": name,
                    "Variation": "",
                    "Product Description": description,
                    "Product Price": price,
                    "Product Unit": unit,
                    "Product Image URL": image_url,
                    "Product Dimensions": dimensions,
                    "Product Page URL": product_url
                })

        except Exception as e:
            print(f"❌ Error scraping {product_url}: {e}")
            continue

# Save all products to CSV
with open(OUTPUT_FILE, mode='a', newline='', encoding='utf-8') as file:
    writer = csv.DictWriter(file, fieldnames=fieldnames)
    for product in all_products:
        writer.writerow(product)

print(f"\n✅ Scraping completed! {len(all_products)} products saved to '{OUTPUT_FILE}'")
driver.quit()