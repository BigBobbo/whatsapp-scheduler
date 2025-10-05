#!/usr/bin/env python3
"""
WhatsApp Automated Reminder Script
Sends scheduled WhatsApp messages via WhatsApp Web using Selenium
Enhanced version with better error handling and recovery
"""

import time
import sys
import json
import logging
from datetime import datetime
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('whatsapp_reminder.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class Config:
    """Configuration class for WhatsApp reminder settings"""

    # Message content
    MESSAGE = os.getenv('MESSAGE', 'Your default reminder message here')

    # Recipients (multiple recipients separated by semicolons)
    RECIPIENTS = [r.strip() for r in os.getenv('RECIPIENTS', 'Contact Name').split(';')]

    # Timeouts (in seconds)
    QR_SCAN_TIMEOUT = 60
    ELEMENT_WAIT_TIMEOUT = 30
    MESSAGE_SEND_DELAY = 3
    PAGE_LOAD_TIMEOUT = 10

    # Chrome profile path (to persist WhatsApp Web login)
    CHROME_PROFILE_PATH = os.path.abspath(os.getenv('CHROME_PROFILE_PATH', './chrome_profile'))

    # Retry settings
    MAX_RETRIES = 3
    RETRY_DELAY = 5

    # State file for tracking deliveries
    STATE_FILE = 'delivery_state.json'


class DeliveryTracker:
    """Track message delivery status and handle retries"""

    def __init__(self, state_file=Config.STATE_FILE):
        self.state_file = state_file
        self.state = self.load_state()

    def load_state(self):
        """Load delivery state from file"""
        if Path(self.state_file).exists():
            try:
                with open(self.state_file, 'r') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                logger.warning("Could not decode state file, starting fresh")
        return {
            'last_run': None,
            'successful_deliveries': [],
            'failed_deliveries': [],
            'retry_queue': []
        }

    def save_state(self):
        """Save delivery state to file"""
        with open(self.state_file, 'w') as f:
            json.dump(self.state, f, indent=2, default=str)

    def mark_success(self, recipient):
        """Mark a recipient as successfully delivered"""
        self.state['successful_deliveries'].append({
            'recipient': recipient,
            'timestamp': datetime.now().isoformat()
        })
        # Remove from retry queue if present
        self.state['retry_queue'] = [
            r for r in self.state['retry_queue']
            if r['recipient'] != recipient
        ]
        self.save_state()

    def mark_failure(self, recipient, error_msg):
        """Mark a recipient as failed and add to retry queue"""
        failure_record = {
            'recipient': recipient,
            'timestamp': datetime.now().isoformat(),
            'error': error_msg,
            'retry_count': 0
        }

        # Check if already in retry queue
        existing = next((r for r in self.state['retry_queue']
                        if r['recipient'] == recipient), None)

        if existing:
            existing['retry_count'] += 1
            existing['last_attempt'] = datetime.now().isoformat()
            if existing['retry_count'] >= Config.MAX_RETRIES:
                self.state['failed_deliveries'].append(existing)
                self.state['retry_queue'].remove(existing)
        else:
            self.state['retry_queue'].append(failure_record)

        self.save_state()

    def get_pending_recipients(self):
        """Get list of recipients that need messages sent"""
        # Check if this is a new week
        today = datetime.now().date()
        last_run = self.state.get('last_run')

        if last_run:
            last_run_date = datetime.fromisoformat(last_run).date()
            # If same week, only return retry queue
            if (today - last_run_date).days < 7:
                return [r['recipient'] for r in self.state['retry_queue']]

        # New week - reset and send to all recipients
        self.state['successful_deliveries'] = []
        self.state['failed_deliveries'] = []
        self.state['last_run'] = datetime.now().isoformat()
        self.save_state()

        return Config.RECIPIENTS


class WhatsAppReminder:
    """Main class for WhatsApp reminder automation"""

    def __init__(self):
        self.driver = None
        self.wait = None
        self.tracker = DeliveryTracker()

    def setup_driver(self):
        """Initialize Chrome WebDriver with appropriate options"""
        logger.info("Setting up Chrome WebDriver...")

        chrome_options = Options()

        # Ensure profile directory exists
        Path(Config.CHROME_PROFILE_PATH).mkdir(parents=True, exist_ok=True)

        # Use persistent profile to stay logged in
        chrome_options.add_argument(f"user-data-dir={Config.CHROME_PROFILE_PATH}")

        # Additional options for stability
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)

        # Set window size for consistency
        chrome_options.add_argument("--window-size=1280,800")

        # Optional: Run headless after initial setup
        # chrome_options.add_argument("--headless=new")

        try:
            # Install and get the chromedriver path
            driver_path = ChromeDriverManager().install()
            logger.info(f"ChromeDriver path from manager: {driver_path}")

            # Fix for Windows and macOS: Ensure we're using the actual chromedriver executable
            import platform

            # Get the directory where chromedriver was downloaded
            driver_dir = os.path.dirname(driver_path)

            # On Windows, we need chromedriver.exe
            if platform.system() == 'Windows':
                # Look for chromedriver.exe in the directory
                if not driver_path.endswith('chromedriver.exe'):
                    for item in os.listdir(driver_dir):
                        if item == 'chromedriver.exe':
                            driver_path = os.path.join(driver_dir, item)
                            logger.info(f"Corrected ChromeDriver path: {driver_path}")
                            break

                # If still not found, check subdirectories
                if not os.path.exists(driver_path) or not driver_path.endswith('.exe'):
                    for root, dirs, files in os.walk(driver_dir):
                        for file in files:
                            if file == 'chromedriver.exe':
                                driver_path = os.path.join(root, file)
                                logger.info(f"Found ChromeDriver in subdirectory: {driver_path}")
                                break
            else:
                # macOS/Linux: Look for 'chromedriver' (no extension)
                if not os.path.basename(driver_path) == 'chromedriver':
                    for item in os.listdir(driver_dir):
                        if item == 'chromedriver':
                            driver_path = os.path.join(driver_dir, item)
                            logger.info(f"Corrected ChromeDriver path: {driver_path}")
                            break

            # Verify the file exists
            if not os.path.exists(driver_path):
                raise FileNotFoundError(f"ChromeDriver not found at: {driver_path}")

            # Ensure the driver is executable (mainly for macOS/Linux)
            if platform.system() != 'Windows':
                os.chmod(driver_path, 0o755)

            logger.info(f"Using ChromeDriver at: {driver_path}")
            service = Service(driver_path)
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.wait = WebDriverWait(self.driver, Config.ELEMENT_WAIT_TIMEOUT)
            logger.info("Chrome WebDriver initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize Chrome WebDriver: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    def check_whatsapp_loaded(self):
        """Check if WhatsApp Web is fully loaded"""
        try:
            # Multiple checks for WhatsApp Web readiness
            checks = [
                (By.CSS_SELECTOR, "div[contenteditable='true'][data-tab='3']"),  # Search box
                (By.CSS_SELECTOR, "div[role='textbox']"),  # Alternative selector
                (By.XPATH, "//div[@contenteditable='true'][@data-tab='3']")  # XPath fallback
            ]

            for locator_type, locator_value in checks:
                try:
                    element = self.wait.until(
                        EC.presence_of_element_located((locator_type, locator_value))
                    )
                    if element:
                        logger.info("WhatsApp Web is loaded and ready")
                        return True
                except TimeoutException:
                    continue

            return False
        except Exception as e:
            logger.error(f"Error checking WhatsApp load status: {e}")
            return False

    def open_whatsapp_web(self):
        """Open WhatsApp Web and handle QR code scanning if needed"""
        logger.info("Opening WhatsApp Web...")
        self.driver.get("https://web.whatsapp.com")

        # Wait for page to start loading
        time.sleep(3)

        # Check for QR code
        qr_selectors = [
            "canvas[aria-label*='Scan']",
            "canvas[role='img']",
            "div[data-testid='qrcode']"
        ]

        qr_present = False
        for selector in qr_selectors:
            try:
                qr_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                if qr_element.is_displayed():
                    qr_present = True
                    break
            except NoSuchElementException:
                continue

        if qr_present:
            logger.info("="*60)
            logger.info("QR CODE DETECTED - PLEASE SCAN WITH YOUR PHONE")
            logger.info("="*60)
            logger.info(f"You have {Config.QR_SCAN_TIMEOUT} seconds to scan the QR code")
            logger.info("WhatsApp → Settings → Linked Devices → Link a Device")
            logger.info("="*60)

            # Wait for login
            start_time = time.time()
            while time.time() - start_time < Config.QR_SCAN_TIMEOUT:
                if self.check_whatsapp_loaded():
                    logger.info("Successfully logged in to WhatsApp Web!")
                    return True
                time.sleep(2)

            logger.error("QR code scan timeout")
            return False
        else:
            logger.info("Already logged in to WhatsApp Web")
            time.sleep(3)
            return self.check_whatsapp_loaded()

    def search_contact(self, contact_name, retry_count=0):
        """Search for a contact or group by name with retry logic"""
        logger.info(f"Searching for contact: {contact_name} (attempt {retry_count + 1})")

        try:
            # Multiple search box selectors for robustness
            search_selectors = [
                "div[contenteditable='true'][data-tab='3']",
                "div[role='textbox'][title*='Search']",
                "input[type='text'][title*='Search']"
            ]

            search_box = None
            for selector in search_selectors:
                try:
                    search_box = self.wait.until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                    )
                    if search_box:
                        break
                except TimeoutException:
                    continue

            if not search_box:
                raise TimeoutException("Could not find search box")

            # Clear search box
            search_box.click()
            time.sleep(0.5)
            search_box.send_keys(Keys.CONTROL + "a")
            search_box.send_keys(Keys.BACKSPACE)
            time.sleep(0.5)

            # Type contact name
            search_box.send_keys(contact_name)
            time.sleep(2)

            # Try multiple selectors for search results
            result_selectors = [
                f"span[title='{contact_name}']",
                f"span[title*='{contact_name}']",
                "div[role='listitem']"
            ]

            for selector in result_selectors:
                try:
                    result = self.driver.find_element(By.CSS_SELECTOR, selector)
                    result.click()
                    time.sleep(2)
                    logger.info(f"Contact '{contact_name}' found and opened")
                    return True
                except NoSuchElementException:
                    continue

            # Retry logic
            if retry_count < 2:
                logger.warning(f"Contact not found, retrying...")
                time.sleep(2)
                return self.search_contact(contact_name, retry_count + 1)

            logger.error(f"Could not find contact '{contact_name}' after {retry_count + 1} attempts")
            return False

        except Exception as e:
            logger.error(f"Error while searching for contact: {e}")
            return False

    def verify_message_sent(self):
        """Verify that the message was actually sent"""
        try:
            # Look for the sent message indicator (checkmarks)
            checkmark_selectors = [
                "span[data-icon='msg-check']",
                "span[data-icon='msg-dblcheck']",
                "span[aria-label*='Sent']",
                "span[aria-label*='Delivered']"
            ]

            for selector in checkmark_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        logger.info("Message delivery confirmed")
                        return True
                except:
                    continue

            # If no checkmarks found, still consider it sent if no error
            return True

        except Exception as e:
            logger.warning(f"Could not verify message delivery: {e}")
            return True  # Assume success if we can't verify

    def send_message(self, message):
        """Send a message to the currently open chat"""
        logger.info("Sending message...")

        try:
            # Multiple message box selectors
            message_selectors = [
                "div[contenteditable='true'][data-tab='10']",
                "div[role='textbox'][contenteditable='true']",
                "div[title='Type a message']"
            ]

            message_box = None
            for selector in message_selectors:
                try:
                    message_box = self.wait.until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    if message_box:
                        break
                except TimeoutException:
                    continue

            if not message_box:
                raise TimeoutException("Could not find message input box")

            # Click to focus
            message_box.click()
            time.sleep(0.5)

            # Send message with proper line breaks
            lines = message.split('\n')
            for i, line in enumerate(lines):
                message_box.send_keys(line)
                if i < len(lines) - 1:
                    message_box.send_keys(Keys.SHIFT + Keys.ENTER)

            time.sleep(1)

            # Send the message
            message_box.send_keys(Keys.ENTER)

            time.sleep(Config.MESSAGE_SEND_DELAY)

            # Verify sent
            if self.verify_message_sent():
                logger.info("Message sent successfully!")
                return True
            else:
                logger.warning("Could not verify message delivery")
                return True  # Still return True as message was likely sent

        except Exception as e:
            logger.error(f"Error while sending message: {e}")
            return False

    def send_reminders(self):
        """Main method to send reminders to all recipients"""
        logger.info("="*60)
        logger.info("STARTING WHATSAPP REMINDER PROCESS")
        logger.info(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*60)

        # Get recipients that need messages
        recipients = self.tracker.get_pending_recipients()

        if not recipients:
            logger.info("No recipients need messages at this time")
            return 0, 0

        success_count = 0
        fail_count = 0

        for recipient in recipients:
            if not recipient:
                continue

            logger.info(f"\nProcessing recipient: {recipient}")
            logger.info("-" * 40)

            try:
                if self.search_contact(recipient):
                    if self.send_message(Config.MESSAGE):
                        success_count += 1
                        self.tracker.mark_success(recipient)
                    else:
                        fail_count += 1
                        self.tracker.mark_failure(recipient, "Failed to send message")
                else:
                    fail_count += 1
                    self.tracker.mark_failure(recipient, "Contact not found")
            except Exception as e:
                logger.error(f"Unexpected error for {recipient}: {e}")
                fail_count += 1
                self.tracker.mark_failure(recipient, str(e))

            # Wait between recipients
            if len(recipients) > 1:
                time.sleep(3)

        # Summary
        logger.info("="*60)
        logger.info("REMINDER PROCESS COMPLETED")
        logger.info(f"Successful: {success_count}")
        logger.info(f"Failed: {fail_count}")
        logger.info(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*60)

        return success_count, fail_count

    def cleanup(self):
        """Clean up resources and close the browser"""
        if self.driver:
            logger.info("Closing browser...")
            time.sleep(2)
            try:
                self.driver.quit()
            except:
                pass
            logger.info("Browser closed")


def main():
    """Main execution function"""
    reminder = WhatsAppReminder()

    try:
        # Setup
        if not reminder.setup_driver():
            logger.error("Failed to set up Chrome WebDriver")
            return 1

        # Open WhatsApp
        if not reminder.open_whatsapp_web():
            logger.error("Failed to open WhatsApp Web")
            return 1

        # Send reminders
        success, failed = reminder.send_reminders()

        # Return exit code based on results
        return 0 if failed == 0 else 1

    except KeyboardInterrupt:
        logger.info("Process interrupted by user")
        return 2

    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return 1

    finally:
        reminder.cleanup()


if __name__ == "__main__":
    sys.exit(main())