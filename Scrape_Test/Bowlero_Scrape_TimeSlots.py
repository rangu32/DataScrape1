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

        # Set headers
        headers = ["Selecting event type", "Days", "Timeslots (comma separated values)"]
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num, value=header)
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')

        # Set column widths
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 40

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

        # Define event types to process
        event_types = [
            {"name": "Kids Party", "value": "kid"},
            {"name": "Teen Party", "value": "teen"},
            {"name": "Social Event", "value": "adult"},
            {"name": "Corporate Event", "value": "corporate"}
        ]

        current_row = 2  # Start from row 2 after headers

        for event in event_types:
            print(f"\nProcessing event type: {event['name']}")

            # Select event type from dropdown
            try:
                dropdown = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "/html/body/div[1]/div/form/div/div[1]/div[2]/div[2]/div[4]/div")))
                dropdown.click()
                time.sleep(5)
                option = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, f"option[value='{event['value']}']")))
                option.click()
                time.sleep(5)

                print(f"Selected '{event['name']}'")
            except Exception as e:
                print(f"Error selecting event type: {str(e)}")
                continue

            # Write event type in column A and merge cells
            ws.cell(row=current_row, column=1, value=event['name'])
            merge_end_row = current_row + 6  # For 7 days (Sun-Sat)
            ws.merge_cells(start_row=current_row, start_column=1,
                           end_row=merge_end_row, end_column=1)
            ws.cell(row=current_row, column=1).alignment = Alignment(
                horizontal='center', vertical='center')

            # Navigate calendar 3 months ahead
            print("Navigating calendar...")
            for _ in range(3):
                try:
                    next_btn = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR,
                                                    ".react-datepicker__navigation--next")))
                    next_btn.click()
                    time.sleep(1)
                except:
                    print("Could not navigate to next month")
                    break

            # Find available days
            print("Finding available week...")
            available_days = []
            try:
                available_days = driver.find_elements(By.CSS_SELECTOR,
                                                      ".react-datepicker__day:not(.react-datepicker__day--disabled):not(.react-datepicker__day--outside-month)")
            except:
                print("Could not find available days")
                continue

            # Find a full week starting from Monday
            selected_week = []
            for day in available_days:
                if "Monday" in day.get_attribute("aria-label"):
                    day_index = available_days.index(day)
                    selected_week = available_days[day_index:day_index + 7]
                    break

            if not selected_week or len(selected_week) < 7:
                print("No full week found for this event type")
                # Fill empty slots in Excel
                for i, day_name in enumerate(["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]):
                    ws.cell(row=current_row + i, column=2, value=day_name)
                    ws.cell(row=current_row + i, column=3, value="No availability")
                current_row += 8  # 7 days + empty row
                continue

            # Process each day of the week
            day_names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
            for i, day in enumerate(selected_week):
                day_label = day.get_attribute("aria-label")
                try:
                    # Click the day to load timeslots
                    driver.execute_script("arguments[0].click();", day)
                    time.sleep(1)  # Wait for timeslots to load

                    # Get all available timeslots
                    time_slots = WebDriverWait(driver, 5).until(
                        EC.presence_of_all_elements_located((By.CSS_SELECTOR,
                                                             ".TimeSlotSelection_timeSlot__hxKpB")))

                    # Write to Excel
                    ws.cell(row=current_row + i, column=2, value=day_names[i])
                    timeslot_text = ", ".join([slot.text for slot in time_slots])
                    ws.cell(row=current_row + i, column=3, value=timeslot_text)

                    print(f"{day_names[i]}: {len(time_slots)} timeslots available")
                except Exception as e:
                    print(f"{day_names[i]}: Error - {str(e)}")
                    ws.cell(row=current_row + i, column=2, value=day_names[i])
                    ws.cell(row=current_row + i, column=3, value="Error loading timeslots")

            current_row += 8  # 7 days + empty row

        # Save Excel file
        excel_filename = "bowlero_timeslots.xlsx"
        wb.save(excel_filename)
        print(f"\nTimeslots saved to {excel_filename}")

        # Select a day and timeslot for the last event type (optional)
        if selected_week:
            try:
                wednesday = None
                for day in selected_week:
                    if "Wednesday" in day.get_attribute("aria-label"):
                        wednesday = day
                        break

                if wednesday:
                    driver.execute_script("arguments[0].click();", wednesday)
                    time.sleep(1)
                    time_slots = driver.find_elements(By.CSS_SELECTOR,
                                                      ".TimeSlotSelection_timeSlot__hxKpB")
                    if time_slots:
                        time_slots[0].click()
                        print(f"\nSelected timeslot: {time_slots[0].text}")
            except:
                print("\nCould not complete final booking step")

        # Enter email (optional)
        try:
            email_field = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "input[name='email']")))
            email_field.send_keys("ranga52@gmail.com")
            print("Entered email address")
        except:
            print("Could not enter email address")

        print("\n✅ Automation completed successfully!")

    except Exception as e:
        print(f"\n❌ Main error occurred: {str(e)}")

    finally:
        driver.quit()


# Run the automation
automate_bowlero_booking()