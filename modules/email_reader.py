from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import config
import time
import re

class EmailReader:
    """Handle email operations including OTP retrieval"""
    
    def __init__(self, driver, logger):
        self.driver = driver
        self.logger = logger
        self.main_window = None
    
    def get_otp(self):
        """Get OTP from email"""
        self.logger.info("Starting OTP retrieval process")
        
        # Store current window handle
        self.main_window = self.driver.current_window_handle
        
        # Open Gmail in a new tab
        self._open_gmail()
        
        # Login to Gmail
        self._login_to_gmail()
        
        # Get OTP from email
        otp = self._extract_otp_from_email()
        
        # Switch back to main application window
        self._switch_to_main_window()
        
        return otp
    
    def _open_gmail(self):
        """Open Gmail in a new tab"""
        self.logger.debug("Opening Gmail in a new tab")
        self.driver.execute_script(f"window.open('{config.GMAIL_URL}', '_blank');")
        
        # Switch to the new tab
        self.driver.switch_to.window(self.driver.window_handles[-1])
    
    def _login_to_gmail(self):
        """Log into Gmail account"""
        self.logger.debug("Logging into Gmail")
        
        try:
            # Enter email
            username_field = WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_element_located((By.ID, config.ELEMENT_IDS["gmail_username"]))
            )
            username_field.send_keys(config.GMAIL_EMAIL)
            
            # Click Next
            next_button = WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.element_to_be_clickable((By.ID, config.ELEMENT_IDS["gmail_next"]))
            )
            next_button.click()
            
            # Enter password
            password_field = WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_element_located((By.XPATH, config.XPATHS["gmail_password"]))
            )
            password_field.send_keys(config.GMAIL_APP_PASSWORD)
            
            # Click Next
            password_next = WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.element_to_be_clickable((By.ID, config.ELEMENT_IDS["gmail_password_next"]))
            )
            password_next.click()
            
            # Wait for Gmail to load
            WebDriverWait(self.driver, config.GMAIL_LOAD_TIMEOUT).until(
                EC.url_contains("mail.google.com/mail")
            )
            self.logger.info("Successfully logged into Gmail")
            
        except Exception as e:
            self.logger.error(f"Error logging into Gmail: {e}")
            self.logger.save_page_source(self.driver, "gmail_login_error")
            raise
    
    def _extract_otp_from_email(self):
        """Extract OTP from the latest email"""
        self.logger.debug("Searching for OTP email")
        
        try:
            # Wait for emails to load
            time.sleep(5)  # Brief pause to ensure emails load
            
            # Find and click the latest email (likely to contain OTP)
            email_list = WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_all_elements_located((By.XPATH, config.XPATHS["gmail_emails"]))
            )
            
            if not email_list:
                raise Exception("No emails found")
                
            # Click the first (most recent) email
            email_list[0].click()
            self.logger.debug("Opened most recent email")
            
            # Extract OTP text
            otp_element = WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_element_located((By.XPATH, config.XPATHS["otp_content"]))
            )
            
            otp_text = otp_element.text
            self.logger.debug(f"Found text containing OTP: {otp_text}")
            
            # Extract digits from the OTP text
            otp = self._parse_otp(otp_text)
            
            if not otp:
                raise Exception("Could not extract OTP from email")
                
            self.logger.info(f"Successfully extracted OTP: {otp[:2]}****")
            return otp
            
        except Exception as e:
            self.logger.error(f"Error extracting OTP from email: {e}")
            self.logger.save_page_source(self.driver, "otp_extraction_error")
            raise
    
    def _parse_otp(self, text):
        """Parse OTP from text content using regex patterns"""
        # Try different patterns to extract OTP
        patterns = [
            r'OTP.*?(\d{6})',  # OTP followed by 6 digits
            r'verification code.*?(\d{6})',  # "verification code" followed by 6 digits
            r'code.*?(\d{6})',  # "code" followed by 6 digits
            r'(\d{6})'  # Any 6 digit number
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        # If no pattern matched, extract all digits and take the first 6
        all_digits = ''.join(filter(str.isdigit, text))
        if len(all_digits) >= 6:
            return all_digits[:6]
            
        return None
    
    def _switch_to_main_window(self):
        """Switch back to the main application window"""
        if self.main_window:
            self.logger.debug("Switching back to main application window")
            self.driver.switch_to.window(self.main_window)
