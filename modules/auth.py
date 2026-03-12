from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import config
import time

class AuthHandler:
    """Handle authentication-related operations"""
    
    def __init__(self, driver, logger):
        self.driver = driver
        self.logger = logger
        
    def navigate_to_login(self):
        """Navigate to the login page"""
        self.logger.info(f"Navigating to login page: {config.BLS_LOGIN_URL}")
        self.driver.get(config.BLS_LOGIN_URL)
        
    def login(self, username, password):
        """Login with provided credentials after CAPTCHA is solved"""
        try:
            # Wait for and enter email
            email_field = WebDriverWait(self.driver, config.ELEMENT_TIMEOUT).until(
                EC.element_to_be_clickable((By.ID, config.ELEMENT_IDS["bls_email"]))
            )
            email_field.send_keys(username)
            self.logger.debug("Email entered")
            
            # Wait for and enter password
            password_field = WebDriverWait(self.driver, config.ELEMENT_TIMEOUT).until(
                EC.element_to_be_clickable((By.ID, config.ELEMENT_IDS["bls_password"]))
            )
            password_field.send_keys(password)
            self.logger.debug("Password entered")
            
            # Click login button
            login_button = WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.element_to_be_clickable((By.ID, config.ELEMENT_IDS["bls_login_button"]))
            )
            login_button.click()
            self.logger.info("Login credentials submitted")
            
        except Exception as e:
            self.logger.error(f"Error during login: {e}")
            self.logger.save_page_source(self.driver, "login_error")
            raise
    
    def submit_otp(self, otp):
        """Submit the OTP received from email"""
        try:
            self.logger.info(f"Submitting OTP: {otp[:2]}****")
            
            # Find OTP field - you'll need to update this with the actual ID
            otp_field = WebDriverWait(self.driver, config.OTP_TIMEOUT).until(
                EC.presence_of_element_located((By.ID, "otp_field_id"))  # Update this ID
            )
            
            otp_field.send_keys(otp)
            self.logger.debug("OTP entered")
            
            # Submit OTP
            otp_submit_button = WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.element_to_be_clickable((By.XPATH, config.XPATHS["otp_submit"]))
            )
            otp_submit_button.click()
            self.logger.info("OTP submitted")
            
            # Wait for successful login
            time.sleep(5)  # Give time for OTP processing
            
            # Verify we're logged in (customize this based on the actual login success indicator)
            if "dashboard" in self.driver.current_url.lower():
                self.logger.info("OTP verification successful, logged in")
                return True
            else:
                self.logger.warning("OTP might not be accepted, URL doesn't contain expected pattern")
                return self._check_login_success()
                
        except Exception as e:
            self.logger.error(f"Error submitting OTP: {e}")
            self.logger.save_page_source(self.driver, "otp_error")
            raise
    
    def _check_login_success(self):
        """Additional checks to confirm successful login"""
        # Implement logic to check if login was successful
        # For example, check if logout button is present or username is displayed
        try:
            # Example: Check for logout link or username display
            WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_element_located((By.XPATH, "//a[contains(text(), 'Logout')]"))
            )
            self.logger.info("Login confirmed successful")
            return True
        except:
            self.logger.error("Failed to confirm login success")
            self.logger.save_page_source(self.driver, "login_check_failed")
            return False
