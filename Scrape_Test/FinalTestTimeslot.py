import re
import time
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import openpyxl
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter


def automate_bowlero_booking():
    # Configure Chrome options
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
    driver.maximize_window()

    try:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Timeslots"

        headers = ["Event Type", "Day", "Date", "Available Timeslots"]
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num, value=header)
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')

        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 15
        ws.column_dimensions['D'].width = 60

        print("Checking VPN and clearing cache...")
        driver.get("https://api.myip.com")
        time.sleep(2)

        # Clear cookies and cache
        driver.delete_all_cookies()
        driver.execute_cdp_cmd('Network.clearBrowserCache', {})
        driver.execute_cdp_cmd('Network.clearBrowserCookies', {})
        print("Cache and cookies cleared successfully")

        # Navigate to booking page
        print("Navigating to booking page...")

        driver.get("https://www.bowlero.com/location/bowlero-white-plains/booking")
        time.sleep(3)

        event_types = [
            {"name": "Kids Party", "xpath": "//li[.//span[text()='Kids Party']]"},
            {"name": "Teen Party", "xpath": "//li[.//span[text()='Teen Party']]"},
            {"name": "Social Event", "xpath": "//li[.//span[text()='Social Event']]"},
            {"name": "Corporate Event", "xpath": "//li[.//span[text()='Corporate Event']]"}
        ]

        current_row = 2

        for event in event_types:
            print(f"\nProcessing event type: {event['name']}")
            try:
                dropdown = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, ".Select_button__zh7vD"))
                )
                driver.execute_script("arguments[0].click();", dropdown)
                time.sleep(1)

                option = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, event["xpath"]))
                )
                driver.execute_script("arguments[0].click();", option)
                time.sleep(2)
                print(f"Successfully selected: {event['name']}")
            except Exception as e:
                print(f"Failed to select {event['name']}: {str(e)}")
                continue

            for _ in range(3):
                try:
                    next_btn = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, ".react-datepicker__navigation--next"))
                    )
                    next_btn.click()
                    time.sleep(1.5)
                except Exception as e:
                    print(f"Calendar navigation failed: {str(e)}")
                    break

            try:
                available_days = WebDriverWait(driver, 15).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR,
                        ".react-datepicker__day:not(.react-datepicker__day--disabled):not(.react-datepicker__day--outside-month)"))
                )
            except Exception as e:
                print(f"Could not find available days: {str(e)}")
                continue

            selected_week = []
            for day in available_days:
                if "Sunday" in day.get_attribute("aria-label"):
                    day_index = available_days.index(day)
                    selected_week = available_days[day_index:day_index + 7]
                    break

            if not selected_week or len(selected_week) < 7:
                print("No complete week found for this event type")
                continue

            for day in selected_week:
                try:
                    day_label = day.get_attribute("aria-label")
                    match = re.search(r"([A-Za-z]+),\\s([A-Za-z]+\\s\\d{1,2})(?:st|nd|rd|th)?,\\s(\\d{4})", day_label)
                    if match:
                        full_date_str = f"{match.group(1)}, {match.group(2)} {match.group(3)}"
                        date_obj = datetime.strptime(full_date_str, "%A, %B %d %Y")
                        corrected_day_name = date_obj.strftime("%A")
                        corrected_date_text = date_obj.strftime("%Y-%m-%d")
                    else:
                        corrected_day_name = "Error"
                        corrected_date_text = "Not Matched"

                    print(f"\nProcessing {corrected_day_name} - {corrected_date_text}")

                    driver.execute_script("arguments[0].click();", day)
                    time.sleep(2)

                    WebDriverWait(driver, 10).until(
                        EC.visibility_of_element_located((By.CSS_SELECTOR, ".TimeSlotSelection_timeSlotContainer__ErJFw"))
                    )

                    time_slots = driver.find_elements(By.CSS_SELECTOR, ".TimeSlotSelection_timeSlot__hxKpB")
                    timeslot_texts = [slot.text.strip() for slot in time_slots if slot.text.strip()]

                    print(f"Found {len(timeslot_texts)} timeslots:")
                    for t in timeslot_texts[:5]:
                        print(f"  - {t}")
                    if len(timeslot_texts) > 5:
                        print(f"  - ...and {len(timeslot_texts) - 5} more")

                    ws.cell(row=current_row, column=1, value=event['name'])
                    ws.cell(row=current_row, column=2, value=corrected_day_name)
                    ws.cell(row=current_row, column=3, value=corrected_date_text)
                    ws.cell(row=current_row, column=4, value=", ".join(timeslot_texts))

                except Exception as e:
                    print(f"Error processing date: {str(e)}")
                    ws.cell(row=current_row, column=1, value=event['name'])
                    ws.cell(row=current_row, column=2, value="Error")
                    ws.cell(row=current_row, column=3, value="Invalid Date")
                    ws.cell(row=current_row, column=4, value="Error loading timeslots")

                current_row += 1
            current_row += 1

        wb.save("bowlero_timeslots_accurate.xlsx")
        print("\n✅ Automation completed successfully and data saved.")

    except Exception as e:
        print(f"\n❌ Fatal error occurred: {str(e)}")

    finally:
        driver.quit()

automate_bowlero_booking()
