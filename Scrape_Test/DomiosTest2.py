from selenium import webdriver
from selenium.webdriver import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support import expected_conditions as EC

import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support import wait
from selenium.webdriver.support.select import Select
from selenium.webdriver.support.wait import WebDriverWait

# Step 1: Full path to Chrome User Data
user_data_dir = r"C:\Users\Admin\AppData\Local\Google\Chrome\User Data\Default"
profile_dir = "Default"  # or "Default", match what you saw in chrome://version

options = Options()
options.add_argument(f"--user-data-dir={user_data_dir}")
options.add_argument(f"--profile-directory={profile_dir}")
options.add_argument("--disable-blink-features=AutomationControlled")  # helps bypass detection
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option('useAutomationExtension', False)

# Optional: non-headless mode for testing
options.headless = False
driver = webdriver.Chrome(options=options)



# Step 2: Test if VPN IP is being used
driver.get("https://api.myip.com")
#driver.get("https://www.dominos.com/en/restaurants")
time.sleep(3)
driver.delete_all_cookies()

# ✅ Clear browser cache using DevTools Protocol
driver.execute_cdp_cmd('Network.clearBrowserCache', {})
driver.execute_cdp_cmd('Network.clearBrowserCookies', {})

time.sleep(3)
driver.get("https://www.dominos.com/en/restaurants")
time.sleep(10)  # Wait for full JS load

carryout_button = driver.find_element(By.ID, "tab-Carryout")
carryout_button.click()

# Step 2: Search for a city or ZIP
search_input = driver.find_element(By.ID, "PostalCode")
search_input.clear()
time.sleep(10)
search_input = driver.find_element(By.ID, "City")
search_input.clear()
search_input.send_keys("Boston")  # You can loop through many cities


dropdown = wait.until(EC.element_to_be_clickable((By.ID, "Region")))
dropdown.select_by_value("")
#dropdown.click()


#region_dropdown = Select(driver.find_element(By.ID, "Region"))
#dropdown.select_by_value("")
time.sleep(3)

# Select a state by value (e.g., "CA" for California)
dropdown.select_by_value("MA")
time.sleep(5)

driver.find_element(By.XPATH, "//button[contains(text(), 'Find a Store')]").click()
#search_input.send_keys(Keys.ENTER)
time.sleep(5)

edit_button = driver.find_element(By.XPATH, "//span[@data-quid='location-search-result-edit']")
# Click the "Edit" button
edit_button.click()
# Step 3: Wait and get results
time.sleep(5)
search_input = driver.find_element(By.ID, "PostalCode")
search_input.clear()

time.sleep(10)
driver.find_element(By.XPATH, "//button[contains(text(), 'Find a Store')]").click()
time.sleep(10)

currentURL=driver.current_url
print(currentURL)
# Step 4: Extract restaurant info
stores = driver.find_elements(By.CSS_SELECTOR, ".locations__card")

for store in stores:
    try:
        name = store.find_element(By.CSS_SELECTOR, ".locations__card__title").text.strip()
        address = store.find_element(By.CSS_SELECTOR, ".locations__card__address").text.strip()
        link = store.find_element(By.TAG_NAME, "a").get_attribute("href")
        print("Name:", name)
        print("Address:", address)
        print("URL:", link)
        print("-" * 40)
    except:
        continue

#driver.quit()




#C:\Users\Admin\AppData\Local\Google\Chrome\User Data\Default
# {"ip":"2405:201:e062:301e:3cb4:c42b:4016:ed57","country":"India","cc":"IN"}
# {"ip":"49.47.219.80","country":"India","cc":"IN"}