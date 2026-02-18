import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, StaleElementReferenceException
import openpyxl
from openpyxl.styles import Font, Alignment
import os
import shutil

# --- CONFIGURATION ---
booking_url = "https://www.bowlero.com/location/bowlero-los-angeles/booking/event-booking"
try:
    location_name = booking_url.split('/location/')[1].split('/')[0]
except IndexError:
    location_name = "bowlero-output"
    print(f"Warning: Could not parse location from URL. Using default name: {location_name}")

excel_filename = f"{location_name}-Timeslot.xlsx"


# --- END CONFIGURATION ---

def automate_bowlero_booking():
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
        ws.title = "Weekly Timeslots"

        headers = ["Event Type", "Day", "Date", "Available Timeslots"]
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num, value=header)
            cell.font = Font(bold=True, name='Calibri', size=11)
            cell.alignment = Alignment(horizontal='center')

        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 15
        ws.column_dimensions['D'].width = 80

        print("Checking VPN and clearing cache...")
        driver.get("https://api.myip.com")
        time.sleep(2)
        driver.delete_all_cookies()
        driver.execute_cdp_cmd('Network.clearBrowserCache', {})
        driver.execute_cdp_cmd('Network.clearBrowserCookies', {})
        print("Cache and cookies cleared successfully")

        print(f"Navigating to booking page: {booking_url}")
        driver.get(booking_url)
        time.sleep(3)

        event_types = [
            {"name": "Kids Party", "xpath": "//li[.//span[text()='Kids Party']]"},
            {"name": "Teen Party", "xpath": "//li[.//span[text()='Teen Party']]"},
            {"name": "Social Event", "xpath": "//li[.//span[text()='Social Event']]"},
            {"name": "Corporate Event", "xpath": "//li[.//span[text()='Corporate Event']]"},
        ]

        current_row = 2
        wait = WebDriverWait(driver, 20)

        for event in event_types:
            print("-" * 60)
            print(f"STARTING PROCESS FOR EVENT TYPE: {event['name']}")

            try:
                print("Reloading page to ensure a clean state...")
                driver.get(booking_url)

                # 1. Select event type
                dropdown_button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".Select_button__zh7vD")))
                driver.execute_script("arguments[0].click();", dropdown_button)
                option_to_select = wait.until(EC.element_to_be_clickable((By.XPATH, event["xpath"])))
                driver.execute_script("arguments[0].click();", option_to_select)
                time.sleep(2)
                print(f"Successfully selected '{event['name']}'.")

                # 2. Navigate calendar
                print("Navigating calendar...")
                for _ in range(3):
                    next_btn = wait.until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, ".react-datepicker__navigation--next")))
                    next_btn.click()
                    time.sleep(0.5)

                # 3. Find the first full week
                available_days = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR,
                                                                                 ".react-datepicker__day:not(.react-datepicker__day--disabled):not(.react-datepicker__day--outside-month)")))

                monday_start_index = -1
                for i, day_el in enumerate(available_days):
                    if "Monday" in day_el.get_attribute("aria-label") and len(available_days) >= i + 7:
                        monday_start_index = i
                        print(f"Found a full week starting at index {i}.")
                        break

                if monday_start_index == -1:
                    print(f"Could not find a full Mon-Sun week for '{event['name']}'. Skipping.")
                    ws.cell(row=current_row, column=1, value=event['name'])
                    ws.cell(row=current_row, column=2, value="No full week found in the next 3 months.")
                    ws.merge_cells(start_row=current_row, start_column=2, end_row=current_row, end_column=4)
                    current_row += 2
                    continue

                # 4. Process the week
                start_row_for_merge = current_row
                for i in range(7):
                    day_index_to_process = monday_start_index + i
                    all_days = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR,
                                                                               ".react-datepicker__day:not(.react-datepicker__day--disabled):not(.react-datepicker__day--outside-month)")))
                    if day_index_to_process >= len(all_days): break
                    day = all_days[day_index_to_process]
                    day_label, day_name, date_text = day.get_attribute("aria-label"), \
                    day.get_attribute("aria-label").split(",")[0].strip(), day.get_attribute("aria-label").split(",")[
                        1].strip()
                    print(f"  -> Processing {day_name}, {date_text}")
                    try:
                        driver.execute_script("arguments[0].click();", day)
                        wait.until(EC.visibility_of_element_located(
                            (By.CSS_SELECTOR, ".TimeSlotSelection_timeSlotContainer__ErJFw")))
                        time.sleep(1)

                        # --- **MODIFICATION HERE** ---
                        # Find all potential timeslot elements first
                        all_time_slots = driver.find_elements(By.CSS_SELECTOR, ".TimeSlotSelection_timeSlot__hxKpB")

                        # Now, filter them: include only if the element is enabled (clickable) and has text
                        clickable_timeslots = [
                            slot.text.strip() for slot in all_time_slots if slot.is_enabled() and slot.text.strip()
                        ]

                        timeslot_texts_str = ", ".join(
                            clickable_timeslots) if clickable_timeslots else "No Timeslots Available"
                        # --- **END OF MODIFICATION** ---

                        ws.cell(row=current_row, column=2, value=day_name)
                        ws.cell(row=current_row, column=3, value=date_text)
                        ws.cell(row=current_row, column=4, value=timeslot_texts_str)

                    except (TimeoutException, StaleElementReferenceException):
                        print(f"    Error processing {day_name}. Marking as error.")
                        ws.cell(row=current_row, column=2, value=day_name);
                        ws.cell(row=current_row, column=3, value=date_text);
                        ws.cell(row=current_row, column=4, value="Error loading timeslots")
                    current_row += 1

                # 5. Merge cells
                end_row_for_merge = current_row - 1
                if start_row_for_merge <= end_row_for_merge:
                    event_cell = ws.cell(row=start_row_for_merge, column=1, value=event['name'])
                    event_cell.alignment = Alignment(horizontal='center', vertical='center')
                    ws.merge_cells(start_row=start_row_for_merge, start_column=1, end_row=end_row_for_merge,
                                   end_column=1)
                    print(f"Merged cells A{start_row_for_merge}:A{end_row_for_merge} for '{event['name']}'.")
                current_row += 1
            except Exception as e:
                print(f"FATAL ERROR processing '{event['name']}'. Skipping. Error: {e}")
                current_row += 2
                continue

        print("-" * 60)
        print(f"Saving workbook as '{excel_filename}'...")
        wb.save(excel_filename)

        target_folder = "Bowlero_Output_TimeSlots"
        os.makedirs(target_folder, exist_ok=True)

        source_path = excel_filename
        destination_path = os.path.join(target_folder, excel_filename)

        shutil.move(source_path, destination_path)
        print(f"\n✅ Automation complete! File successfully moved to '{destination_path}'")

    except Exception as e:
        print(f"\n❌ A critical error occurred and the script had to stop: {str(e)}")

    finally:
        print("Closing WebDriver.")
        driver.quit()


if __name__ == "__main__":
    automate_bowlero_booking()