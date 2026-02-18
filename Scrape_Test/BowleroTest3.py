import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
import openpyxl
from openpyxl.styles import Font, Alignment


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
        driver.get("https://www.bowlero.com/location/bowlero-white-plains/booking")
        time.sleep(3)

        # Step 4: Select Event Type (e.g., Kids Party)
        print("Selecting event type...")
        event_dropdown_button = WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable((By.CLASS_NAME, "Select_button__zh7vD"))
        )
        event_dropdown_button.click()
        kids_option = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//span[text()='Kids Party']"))
        )
        kids_option.click()
        print("Selected 'Kids Party'.")

        # Step 5: Click next month 3 times
        print("Navigating 3 months ahead...")
        for _ in range(3):
            next_month_btn = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CLASS_NAME, "react-datepicker__navigation--next"))
            )
            next_month_btn.click()
            time.sleep(1)

        # Step 6: Find full week starting from Monday
        print("Looking for a full week with available dates...")
        available_days = driver.find_elements(By.CSS_SELECTOR,
                                              ".react-datepicker__day:not(.react-datepicker__day--disabled):not(.react-datepicker__day--outside-month)")

        selected_week = []
        for day in available_days:
            if "Monday" in day.get_attribute("aria-label"):
                day_index = available_days.index(day)
                selected_week = available_days[day_index:day_index + 7]
                break

        if not selected_week or len(selected_week) < 7:
            print("No full week found.")
            return

        # Create Excel workbook
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Timeslots"

        # Set headers
        ws['A1'] = "Days"
        ws['B1'] = "Timeslots (comma separated values)"

        # Format headers
        header_font = Font(bold=True)
        for cell in ws["1:1"]:
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center')

        # Set column widths
        ws.column_dimensions['A'].width = 15
        ws.column_dimensions['B'].width = 40

        # Step 7: Collect timeslots and write to Excel
        print("\nAvailable days and timeslots:")
        day_names = ["Mo", "Tu", "We", "Th", "Fr", "Sa" , "Su"]

        for i, day in enumerate(selected_week):
            day_label = day.get_attribute("aria-label")
            try:
                driver.execute_script("arguments[0].click();", day)
                time.sleep(1)
                time_slots = WebDriverWait(driver, 10).until(
                    EC.presence_of_all_elements_located((By.CLASS_NAME, "TimeSlotSelection_timeSlot__hxKpB"))
                )

                # Write to Excel
                ws.cell(row=i + 2, column=1, value=day_names[i])
                timeslot_text = ", ".join([slot.text for slot in time_slots])
                ws.cell(row=i + 2, column=2, value=timeslot_text)

                print(f"\n{day_label}:")
                for j, slot in enumerate(time_slots[:5]):
                    print(f"  Slot {j + 1}: {slot.text}")
            except Exception as e:
                print(f"{day_label}: Error - {str(e)}")
                ws.cell(row=i + 2, column=1, value=day_names[i])
                ws.cell(row=i + 2, column=2, value="No slots available")

        # Save Excel file
        excel_filename = "bowlero_timeslots.xlsx"
        wb.save(excel_filename)
        print(f"\nTimeslots saved to {excel_filename}")

        # Step 8: Select Wednesday and a timeslot
        selected_day = None
        for day in selected_week:
            if "Wednesday" in day.get_attribute("aria-label"):
                selected_day = day
                break

        if selected_day:
            driver.execute_script("arguments[0].click();", selected_day)
            time.sleep(1)
            print(f"\nSelected day: {selected_day.get_attribute('aria-label')}")

            time_slots = WebDriverWait(driver, 10).until(
                EC.presence_of_all_elements_located((By.CLASS_NAME, "TimeSlotSelection_timeSlot__hxKpB"))
            )

            if time_slots:
                time_slots[0].click()
                print(f"Selected timeslot: {time_slots[0].text}")
            else:
                print("No timeslot available on Wednesday.")
        else:
            print("No Wednesday available in selected week.")

        # Step 9: Enter email address
        print("Entering email address...")
        email_field = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "input[name='email']"))
        )
        email_field.clear()
        email_field.send_keys("ranga52@gmail.com")
        print("Entered email.")

        print("\n✅ Automation completed successfully!")

    except Exception as e:
        print(f"\n❌ An error occurred: {str(e)}")

    finally:
        input("\nPress Enter to close the browser...")
        driver.quit()


# Execute the automation
automate_bowlero_booking()
