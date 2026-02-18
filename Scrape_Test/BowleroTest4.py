import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException

booking_url = "https://www.bowlero.com/location/bowlero-los-angeles/booking/event-booking"

def automate_bowlero_booking():
    # Step 1: Chrome User Data configuration
    user_data_dir = r"C:\Users\Admin\AppData\Local\Google\Chrome\User Data\Default"
    profile_dir = "Default"

    options = Options()
    options.add_argument(f"--user-data-dir={user_data_dir}")
    options.add_argument(f"--profile-directory={profile_dir}")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.headless = False

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 20)  # Increased wait time

    driver.maximize_window()

    try:
        # Step 2: Test VPN IP and clear cache
        print("Checking VPN and clearing cache...")
        driver.get("https://api.myip.com")
        time.sleep(2)

        # Clear cookies and cache
        driver.delete_all_cookies()
        driver.execute_cdp_cmd('Network.clearBrowserCache', {})
        driver.execute_cdp_cmd('Network.clearBrowserCookies', {})
        print("Cache and cookies cleared successfully")

        # Step 3: Navigate to booking page
        print("\nNavigating to booking page...")
        driver.get(booking_url)
        time.sleep(3)


        # --- Step 1: Select event type ---
        print("\nStep 1: Selecting event type...")
        event_xpath = "//li[.//span[text()='Kids Party']]"
        dropdown_button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".Select_button__zh7vD")))
        driver.execute_script("arguments[0].click();", dropdown_button)
        option_to_select = wait.until(EC.element_to_be_clickable((By.XPATH, event_xpath)))
        driver.execute_script("arguments[0].click();", option_to_select)
        time.sleep(2)  # Wait for calendar to update
        print("-> Successfully selected 'Kids Party'.")

        # 3. Select first enabled date in next month
        enabled_dates = wait.until(EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, ".react-datepicker__day:not(.react-datepicker__day--disabled):not(.react-datepicker__day--outside-month)")))

        if not enabled_dates:
            print("No enabled dates found.")
            return
        enabled_dates[0].click()
        print(f"Selected date: {enabled_dates[0].get_attribute('aria-label')}")
        time.sleep(2)

        # 4. Select first available timeslot
        timeslots = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".TimeSlotSelection_timeSlot__hxKpB")))
        available_timeslots = [ts for ts in timeslots if ts.is_enabled() and ts.text.strip()]

        if not available_timeslots:
            print("No available timeslots found.")
            return
        available_timeslots[0].click()
        print(f"Selected timeslot: {available_timeslots[0].text.strip()}")
        time.sleep(2)

        # 5. Enter email id
        email_input = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "input[type='email']")))
        email_input.clear()
        email_input.send_keys("ranga52@gmail.com")
        print("Entered email: ranga52@gmail.com")
        time.sleep(1)

        # 6. Click "Next: Packages"
        next_packages_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Next: Packages')]")))
        next_packages_btn.click()
        print("Clicked 'Next: Packages' button.")
        time.sleep(5)

        # 7. Select first party package with "Select Package"
        first_package_select_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".Button_primary__KcWsb")))
        first_package_select_btn.click()
        print("Selected first party package.")
        time.sleep(3)

        # 8. Click "Next: Food Selection"
        next_food_selection_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Next: Food Selection')]")))
        next_food_selection_btn.click()
        print("Clicked 'Next: Food Selection' button.")
        time.sleep(5)

        # 9. Verify navigation
        current_url = driver.current_url
        if "food-selection" in current_url.lower() or "food" in current_url.lower():
            print("Successfully navigated to Food Selection page.")
        else:
            print("Warning: Could not verify navigation to Food Selection page.")

    except TimeoutException as e:
        print(f"TimeoutException: {e}")
    except NoSuchElementException as e:
        print(f"NoSuchElementException: {e}")
    except Exception as e:
        print(f"Unexpected error: {e}")
    finally:
        print("Closing browser.")
        driver.quit()

if __name__ == "__main__":
    automate_bowlero_booking()
