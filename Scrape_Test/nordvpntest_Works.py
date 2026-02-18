from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
import time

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
#driver.get("https://www.bowlero.com/location/bowlero-white-plains")
driver.get("https://www.dominos.com/en/pages/order/#!/section/Food/category/Pizza/")
# Optional: wait to view result
time.sleep(20)

driver.quit()




#C:\Users\Admin\AppData\Local\Google\Chrome\User Data\Default
# {"ip":"2405:201:e062:301e:3cb4:c42b:4016:ed57","country":"India","cc":"IN"}
# {"ip":"49.47.219.80","country":"India","cc":"IN"}