from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import config
from utils.logger import Logger
import os

class DriverManager:
    def __init__(self, user_id=None, headless=None):
        """Initialize Chrome WebDriver with proper configuration"""
        self.logger = Logger(f"driver_{user_id if user_id else 'main'}")
        self.user_id = user_id
        self.headless = config.HEADLESS_MODE if headless is None else headless
        self.driver = None
        
    def create_driver(self):
        """Create and configure a Chrome WebDriver instance"""
        options = Options()
        
        # Apply options from config
        for option in config.CHROME_OPTIONS:
            options.add_argument(option)
            
        # Add headless mode if enabled
        if self.headless:
            options.add_argument('--headless')
            
        # Set user data directory if user_id is provided
        if self.user_id:
            user_data_dir = os.path.join(os.getcwd(), f"chrome_data_{self.user_id}")
            os.makedirs(user_data_dir, exist_ok=True)
            options.add_argument(f"--user-data-dir={user_data_dir}")
            
        # Create the driver
        try:
            self.driver = webdriver.Chrome(options=options)
            self.logger.info("WebDriver created successfully")
            return self.driver
        except Exception as e:
            self.logger.critical(f"Failed to create WebDriver: {e}")
            raise
    
    def quit(self):
        """Safely quit the WebDriver instance"""
        if self.driver:
            try:
                self.driver.quit()
                self.logger.info("WebDriver quit successfully")
            except Exception as e:
                self.logger.error(f"Error quitting WebDriver: {e}")
        self.driver = None

    def __enter__(self):
        """Context manager entry point"""
        return self.create_driver()
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit point"""
        self.quit()
        if exc_type:
            self.logger.error(f"An error occurred: {exc_val}")
            return False  # re-raise the exception
        return True
