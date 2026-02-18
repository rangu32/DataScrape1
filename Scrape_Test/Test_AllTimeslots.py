import time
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
        # Initialize Excel workbook
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Timeslots"

        # Set headers and formatting
        headers = ["Event Type", "Day", "Date", "Available Timeslots"]
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num, value=header)
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')

        # Set column widths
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

        # Define event types to process with their selectors
        event_types = [
            {"name": "Kids Party", "xpath": "//li[.//span[text()='Kids Party']]"},
            {"name": "Teen Party", "xpath": "//li[.//span[text()='Teen Party']]"},
            {"name": "Social Event", "xpath": "//li[.//span[text()='Social Event']]"},
            {"name": "Corporate Event", "xpath": "//li[.//span[text()='Corporate Event']]"},
        ]

        current_row = 2  # Start from row 2 after headers

        for event in event_types:
            print(f"\nProcessing event type: {event['name']}")
            try:
                # Click to open dropdown
                dropdown = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, ".Select_button__zh7vD"))
                )
                driver.execute_script("arguments[0].click();", dropdown)
                time.sleep(1)

                # Click the corresponding option using XPath
                option = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, event["xpath"]))
                )
                driver.execute_script("arguments[0].click();", option)
                time.sleep(2)
                print(f"Successfully selected: {event['name']}")
            except Exception as e:
                print(f"Failed to select {event['name']}: {str(e)}")
                continue

            # Navigate calendar 3 months ahead
            print("Navigating calendar 3 months ahead...")
            for _ in range(3):
                try:
                    next_btn = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR,
                                                    ".react-datepicker__navigation--next")))
                    next_btn.click()
                    time.sleep(1.5)  # Increased wait for calendar update
                except Exception as e:
                    print(f"Calendar navigation failed: {str(e)}")
                    break

            # Find available days
            print("Finding available days...")
            try:
                available_days = WebDriverWait(driver, 15).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR,
                                                         ".react-datepicker__day:not(.react-datepicker__day--disabled):not(.react-datepicker__day--outside-month)")))
            except Exception as e:
                print(f"Could not find available days: {str(e)}")
                continue

            # Find a full week starting from Monday
            selected_week = []
            for day in available_days:
                if "Monday" in day.get_attribute("aria-label"):
                    day_index = available_days.index(day)
                    selected_week = available_days[day_index:day_index + 7]
                    break

            if not selected_week or len(selected_week) < 7:
                print("No complete week found for this event type")
                continue

            # Process each day of the week
            day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday" , "Sunday"]
            for i, day in enumerate(selected_week):
                day_label = day.get_attribute("aria-label")
                date_text = day_label.split(",")[1].strip()  # Extract date portion

                try:
                    print(f"\nProcessing {day_names[i]} - {date_text}")

                    # Click the day to load timeslots
                    driver.execute_script("arguments[0].click();", day)
                    time.sleep(2)  # Increased wait for timeslots to load

                    # Wait for timeslots container to be visible
                    WebDriverWait(driver, 10).until(
                        EC.visibility_of_element_located((By.CSS_SELECTOR,
                                                          ".TimeSlotSelection_timeSlotContainer__ErJFw")))

                    # Get all available timeslots
                    time_slots = driver.find_elements(By.CSS_SELECTOR,
                                                      ".TimeSlotSelection_timeSlot__hxKpB")

                    # Extract and verify timeslots
                    timeslot_texts = []
                    for slot in time_slots:
                        slot_text = slot.text.strip()
                        if slot_text:  # Only include non-empty timeslots
                            timeslot_texts.append(slot_text)

                    print(f"Found {len(timeslot_texts)} timeslots:")
                    for t in timeslot_texts[:5]:  # Print first 5 for verification
                        print(f"  - {t}")
                    if len(timeslot_texts) > 5:
                        print(f"  - ...and {len(timeslot_texts) - 5} more")

                    # Write to Excel
                    ws.cell(row=current_row, column=1, value=event['name'])
                    ws.cell(row=current_row, column=2, value=day_names[i])
                    ws.cell(row=current_row, column=3, value=date_text)
                    ws.cell(row=current_row, column=4, value=", ".join(timeslot_texts))

                except Exception as e:
                    print(f"Error processing {day_names[i]}: {str(e)}")
                    ws.cell(row=current_row, column=1, value=event['name'])
                    ws.cell(row=current_row, column=2, value=day_names[i])
                    ws.cell(row=current_row, column=3, value=date_text)
                    ws.cell(row=current_row, column=4, value="Error loading timeslots")

                current_row += 1

            # Add empty row between event types
            current_row += 1

        # Save Excel file
        excel_filename = "bowlero_timeslots_accurate.xlsx"
        wb.save(excel_filename)
        print(f"\nAll timeslots saved to {excel_filename}")

        print("\n✅ Automation completed successfully!")

    except Exception as e:
        print(f"\n❌ Fatal error occurred: {str(e)}")

    finally:
        driver.quit()


# Run the automation
automate_bowlero_booking()