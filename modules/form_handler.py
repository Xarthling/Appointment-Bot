from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
import time
import config

class FormHandler:
    """Handle form navigation and submission operations"""
    
    def __init__(self, driver, logger):
        self.driver = driver
        self.logger = logger
        
        # Define the form sections
        self.form_sections = [
            "personal_details",
            "passport_details",
            "travel_details",
            "appointment_selection",
            "document_upload",
            "review"
        ]
    
    def complete_all_sections(self):
        """Complete all form sections sequentially"""
        self.logger.info("Starting form completion process")
        
        for section in self.form_sections:
            self.logger.info(f"Processing form section: {section}")
            
            # Process the specific section
            if section == "personal_details":
                self._fill_personal_details()
            elif section == "passport_details":
                self._fill_passport_details()
            elif section == "travel_details":
                self._fill_travel_details()
            elif section == "appointment_selection":
                self._select_appointment()
            elif section == "document_upload":
                self._upload_documents()
            elif section == "review":
                self._review_and_confirm()
                
            # Navigate to next section (if not the last one)
            if section != self.form_sections[-1]:
                self._goto_next_section()
                
        self.logger.info("Form completion process finished")
        return True
    
    def _fill_personal_details(self):
        """Fill in personal details section"""
        try:
            # Wait for the form to load
            WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_element_located((By.ID, "personal_details_form"))
            )
            
            # Here you would add code to fill specific fields
            # This is a placeholder for actual implementation
            
            self.logger.debug("Filled personal details section")
            return True
        except Exception as e:
            self.logger.error(f"Error filling personal details: {e}")
            self.logger.save_page_source(self.driver, "personal_details_error")
            raise
    
    def _fill_passport_details(self):
        """Fill in passport details section"""
        try:
            # Wait for the form to load
            WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_element_located((By.ID, "passport_details_form"))
            )
            
            # Here you would add code to fill specific fields
            # This is a placeholder for actual implementation
            
            self.logger.debug("Filled passport details section")
            return True
        except Exception as e:
            self.logger.error(f"Error filling passport details: {e}")
            self.logger.save_page_source(self.driver, "passport_details_error")
            raise
    
    def _fill_travel_details(self):
        """Fill in travel details section"""
        try:
            # Wait for the form to load
            WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_element_located((By.ID, "travel_details_form"))
            )
            
            # Here you would add code to fill specific fields
            # This is a placeholder for actual implementation
            
            self.logger.debug("Filled travel details section")
            return True
        except Exception as e:
            self.logger.error(f"Error filling travel details: {e}")
            self.logger.save_page_source(self.driver, "travel_details_error")
            raise
    
    def _select_appointment(self):
        """Select appointment date and time"""
        try:
            # Wait for the appointment selection to load
            WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_element_located((By.ID, "appointment_selection"))
            )
            
            # Here you would add code to:
            # 1. Select the appointment date
            # 2. Select the appointment time
            # 3. Confirm the selection
            
            self.logger.debug("Selected appointment date and time")
            return True
        except Exception as e:
            self.logger.error(f"Error selecting appointment: {e}")
            self.logger.save_page_source(self.driver, "appointment_selection_error")
            raise
    
    def _upload_documents(self):
        """Upload required documents"""
        try:
            # Wait for the document upload section to load
            WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_element_located((By.ID, "document_upload"))
            )
            
            # Here you would add code to:
            # 1. Locate each upload field
            # 2. Upload the corresponding document
            # 3. Wait for upload confirmation
            
            self.logger.debug("Uploaded all required documents")
            return True
        except Exception as e:
            self.logger.error(f"Error uploading documents: {e}")
            self.logger.save_page_source(self.driver, "document_upload_error")
            raise
    
    def _review_and_confirm(self):
        """Review application and confirm submission"""
        try:
            # Wait for the review page to load
            WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_element_located((By.ID, "application_review"))
            )
            
            # Check agreement checkbox if present
            try:
                agreement_checkbox = self.driver.find_element(By.ID, "agreement_checkbox")
                if not agreement_checkbox.is_selected():
                    agreement_checkbox.click()
            except:
                self.logger.debug("Agreement checkbox not found or already checked")
            
            # Submit the application
            submit_button = WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.element_to_be_clickable((By.ID, "submit_application"))
            )
            submit_button.click()
            
            # Wait for confirmation page
            WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_element_located((By.XPATH, "//div[contains(text(), 'Application Submitted')]"))
            )
            
            self.logger.info("Application successfully reviewed and submitted")
            return True
        except Exception as e:
            self.logger.error(f"Error reviewing and confirming application: {e}")
            self.logger.save_page_source(self.driver, "review_confirm_error")
            raise
    
    def _goto_next_section(self):
        """Navigate to the next form section"""
        try:
            next_button = WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.element_to_be_clickable((By.ID, "next_button"))
            )
            next_button.click()
            
            # Wait for page to load
            time.sleep(2)
            
            self.logger.debug("Navigated to next section")
            return True
        except Exception as e:
            self.logger.error(f"Error navigating to next section: {e}")
            self.logger.save_page_source(self.driver, "navigation_error")
            raise
    
    def fill_field(self, field_id, value):
        """Helper method to fill a form field"""
        try:
            field = WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_element_located((By.ID, field_id))
            )
            
            field.clear()
            field.send_keys(value)
            return True
        except Exception as e:
            self.logger.error(f"Error filling field {field_id}: {e}")
            return False
    
    def select_dropdown(self, dropdown_id, value):
        """Helper method to select from a dropdown"""
        try:
            dropdown = Select(WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.presence_of_element_located((By.ID, dropdown_id))
            ))
            
            dropdown.select_by_visible_text(value)
            return True
        except Exception as e:
            self.logger.error(f"Error selecting from dropdown {dropdown_id}: {e}")
            return False
