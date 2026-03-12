from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
import config
import time
import os

class PaymentHandler:
    """Handle payment processing operations"""
    
    def __init__(self, driver, logger):
        self.driver = driver
        self.logger = logger
        
        # Payment details can be loaded from environment variables or config
        self.card_number = os.getenv("PAYMENT_CARD_NUMBER", "")
        self.card_expiry = os.getenv("PAYMENT_CARD_EXPIRY", "")
        self.card_cvv = os.getenv("PAYMENT_CARD_CVV", "")
        self.card_holder = os.getenv("PAYMENT_CARD_HOLDER", "")
        
    def complete_payment(self):
        """Complete the payment process"""
        self.logger.info("Starting payment process")
        
        try:
            # Wait for payment page to load
            self._wait_for_payment_page()
            
            # Fill payment details
            self._fill_payment_details()
            
            # Submit payment
            self._submit_payment()
            
            # Verify payment success
            payment_success = self._verify_payment_success()
            
            if payment_success:
                self.logger.info("Payment completed successfully")
                return True
            else:
                self.logger.error("Payment verification failed")
                return False
                
        except Exception as e:
            self.logger.error(f"Error in payment process: {e}")
            self.logger.save_page_source(self.driver, "payment_error")
            raise
    
    def _wait_for_payment_page(self):
        """Wait for payment page to load"""
        self.logger.debug("Waiting for payment page")
        
        try:
            # Wait for payment form or a specific element on payment page
            WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_element_located((By.ID, "payment_form"))  # Update with actual ID
            )
            self.logger.debug("Payment page loaded")
            return True
        except Exception as e:
            self.logger.error(f"Error waiting for payment page: {e}")
            self.logger.save_page_source(self.driver, "payment_page_error")
            raise
    
    def _fill_payment_details(self):
        """Fill in payment form details"""
        self.logger.debug("Filling payment details")
        
        try:
            # Fill card number
            card_number_field = WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.element_to_be_clickable((By.ID, "card_number"))  # Update with actual ID
            )
            card_number_field.clear()
            card_number_field.send_keys(self.card_number)
            
            # Fill card holder name
            card_holder_field = self.driver.find_element(By.ID, "card_holder")  # Update with actual ID
            card_holder_field.clear()
            card_holder_field.send_keys(self.card_holder)
            
            # Fill expiry date
            expiry_field = self.driver.find_element(By.ID, "card_expiry")  # Update with actual ID
            expiry_field.clear()
            expiry_field.send_keys(self.card_expiry)
            
            # Fill CVV
            cvv_field = self.driver.find_element(By.ID, "card_cvv")  # Update with actual ID
            cvv_field.clear()
            cvv_field.send_keys(self.card_cvv)
            
            # Handle any additional fields if required
            self._handle_additional_payment_fields()
            
            self.logger.debug("Payment details filled")
            return True
        except Exception as e:
            self.logger.error(f"Error filling payment details: {e}")
            self.logger.save_page_source(self.driver, "payment_details_error")
            raise
    
    def _handle_additional_payment_fields(self):
        """Handle any additional payment fields that may be present"""
        # This method can be customized based on specific payment form requirements
        try:
            # Example: Handle billing address fields if present
            if self._element_exists(By.ID, "billing_country"):
                country_select = Select(self.driver.find_element(By.ID, "billing_country"))
                country_select.select_by_visible_text("United States")  # Update as needed
                
            if self._element_exists(By.ID, "billing_address"):
                address_field = self.driver.find_element(By.ID, "billing_address")
                address_field.clear()
                address_field.send_keys(os.getenv("BILLING_ADDRESS", ""))
                
            # Handle any checkboxes for terms and conditions
            if self._element_exists(By.ID, "terms_checkbox") or self._element_exists(By.XPATH, "//input[@type='checkbox']"):
                checkboxes = self.driver.find_elements(By.XPATH, "//input[@type='checkbox']")
                for checkbox in checkboxes:
                    if not checkbox.is_selected():
                        checkbox.click()
                        
            return True
        except Exception as e:
            self.logger.warning(f"Non-critical error handling additional payment fields: {e}")
            return False
    
    def _element_exists(self, by, value):
        """Check if an element exists without waiting"""
        try:
            self.driver.find_element(by, value)
            return True
        except:
            return False
    
    def _submit_payment(self):
        """Submit payment form"""
        self.logger.debug("Submitting payment")
        
        try:
            # Find and click submit button
            submit_button = WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.element_to_be_clickable((By.ID, "submit_payment"))  # Update with actual ID
            )
            submit_button.click()
            
            # Wait for processing
            time.sleep(5)  # Allow time for payment processing
            
            self.logger.debug("Payment submitted")
            return True
        except Exception as e:
            self.logger.error(f"Error submitting payment: {e}")
            self.logger.save_page_source(self.driver, "payment_submit_error")
            raise
    
    def _verify_payment_success(self):
        """Verify payment was successful"""
        self.logger.debug("Verifying payment success")
        
        # Allow time for payment processing and redirection
        time.sleep(5)  # Adjust as needed
        
        try:
            # Look for success indicators - update selectors based on actual page
            success_indicators = [
                (By.XPATH, "//div[contains(text(), 'Payment Successful')]"),
                (By.XPATH, "//div[contains(text(), 'Thank you for your payment')]"),
                (By.XPATH, "//div[contains(@class, 'success')]"),
                (By.ID, "payment_success")
            ]
            
            for by, selector in success_indicators:
                try:
                    WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                        EC.presence_of_element_located((by, selector))
                    )
                    self.logger.info(f"Payment success confirmed: Found {selector}")
                    return True
                except:
                    continue
            
            # Look for error indicators
            error_indicators = [
                (By.XPATH, "//div[contains(text(), 'Payment Failed')]"),
                (By.XPATH, "//div[contains(text(), 'Error')]"),
                (By.XPATH, "//div[contains(@class, 'error')]"),
                (By.ID, "payment_error")
            ]
            
            for by, selector in error_indicators:
                try:
                    element = self.driver.find_element(by, selector)
                    error_text = element.text
                    self.logger.error(f"Payment error detected: {error_text}")
                    return False
                except:
                    continue
            
            # If no definitive indicators were found
            self.logger.warning("Could not definitively confirm payment success or failure")
            return True  # Assume success if no error indicators found
            
        except Exception as e:
            self.logger.error(f"Error verifying payment: {e}")
            self.logger.save_page_source(self.driver, "payment_verification_error")
            return False
