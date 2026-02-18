import time

from selenium.webdriver.common.by import By
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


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
driver.get("https://www.bowlero.com/location/bowlero-white-plains/parties")
time.sleep(3) # Wait for full JS load
driver.delete_all_cookies()

# ✅ Clear browser cache using DevTools Protocol
driver.execute_cdp_cmd('Network.clearBrowserCache', {})
driver.execute_cdp_cmd('Network.clearBrowserCookies', {})


driver.find_element(By.XPATH, "//a[@aria-label='Book an Event']").click()

time.sleep(10)





