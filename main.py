from utils.driver_manager import DriverManager
from utils.logger import Logger
from modules.auth import AuthHandler
from modules.email_reader import EmailReader
from modules.form_handler import FormHandler
from modules.payment import PaymentHandler
from modules.captcha_solver import CaptchaSolver
import config
import concurrent.futures
import time
import os
import argparse

class AppointmentBot:
    """Main controller class for the appointment booking process"""
    
    def __init__(self, user_id=None, captcha_service=None):
        """Initialize the appointment bot for a specific user"""
        self.user_id = user_id
        self.logger = Logger(f"bot_{user_id}" if user_id else "bot_main")
        self.driver_manager = DriverManager(user_id)
        # Override captcha service if specified
        self.captcha_service = captcha_service
        
    def process_appointment(self):
        """Process a complete appointment process"""
        self.logger.info(f"Starting appointment process for user {self.user_id}")
        
        with self.driver_manager as driver:
            try:
                # Initialize modules
                auth = AuthHandler(driver, self.logger)
                email_reader = EmailReader(driver, self.logger)
                # Pass the captcha_service directly if specified
                captcha_solver = CaptchaSolver(driver, self.logger, 
                                              captcha_service=self.captcha_service)
                form_handler = FormHandler(driver, self.logger)
                payment = PaymentHandler(driver, self.logger)
                
                # Execute the appointment booking flow
                auth.navigate_to_login()
                
                # Debug the captcha service being used
                self.logger.info(f"Using captcha service: {captcha_solver.captcha_service}")
                
                # Handle CAPTCHA
                captcha_solver.solve_captcha()
                
                # Log in
                auth.login(config.BLS_EMAIL, config.BLS_PASSWORD)
                
                # Handle OTP verification
                otp = email_reader.get_otp()
                auth.submit_otp(otp)
                
                # Fill and submit form sections
                form_handler.complete_all_sections()
                
                # Process payment
                payment.complete_payment()
                
                self.logger.info(f"Appointment booking completed for user {self.user_id}")
                return True
                
            except Exception as e:
                self.logger.error(f"Error in appointment process: {e}", exc_info=True)
                return False
                
def run_concurrent_bots(num_users=config.MAX_CONCURRENT_USERS):
    """Run multiple bot instances concurrently"""
    logger = Logger("main_controller")
    logger.info(f"Starting {num_users} concurrent appointment bots")
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=num_users) as executor:
        # Create a bot for each user
        futures = {executor.submit(AppointmentBot(i).process_appointment): i 
                  for i in range(num_users)}
        
        # Process results as they complete
        for future in concurrent.futures.as_completed(futures):
            user_id = futures[future]
            try:
                success = future.result()
                if success:
                    logger.info(f"Bot {user_id} completed successfully")
                else:
                    logger.warning(f"Bot {user_id} failed to complete")
            except Exception as e:
                logger.error(f"Bot {user_id} encountered an error: {e}")

def setup():
    """Perform initial setup tasks"""
    # Create needed directories
    os.makedirs("logs", exist_ok=True)
    os.makedirs("temp", exist_ok=True)
    
    # Load environment variables
    if not os.path.exists('.env'):
        logger = Logger("setup")
        logger.info("Creating default .env file")
        with open('.env', 'w') as f:
            f.write("""# BLS Credentials
BLS_EMAIL=malik.hassan5499@gmail.com
BLS_PASSWORD=Radeon12

# Gmail Credentials
GMAIL_EMAIL=malik.hassan5499@gmail.com
GMAIL_APP_PASSWORD=pnrverkpixpejjrg

# CAPTCHA Service
CAPTCHA_SERVICE=manual
CAPTCHA_API_KEY=

# Payment Information (optional)
PAYMENT_CARD_NUMBER=
PAYMENT_CARD_EXPIRY=
PAYMENT_CARD_CVV=
PAYMENT_CARD_HOLDER=
""")
        logger.info(".env file created with default settings")
  
if __name__ == "__main__":
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='BLS Appointment Booking Bot')
    parser.add_argument('--users', type=int, default=1, help='Number of concurrent users')
    parser.add_argument('--headless', action='store_true', help='Run in headless mode')
    parser.add_argument('--setup', action='store_true', help='Run setup only')
    parser.add_argument('--captcha', type=str, choices=['manual', 'ocr', '2captcha', 'anticaptcha'], 
                       help='CAPTCHA solving method')
    # Removed target-number argument as it's now extracted dynamically
    parser.add_argument('--debug', action='store_true', help='Enable additional debugging')
    args = parser.parse_args()
    
    # Update config based on arguments
    if args.headless:
        config.HEADLESS_MODE = True
        config.CHROME_OPTIONS.append('--headless')
    
    if args.debug:
        # Create debug directory
        os.makedirs(config.DEBUG_DIR, exist_ok=True)
        
    # Run setup
    setup()
    
    if args.setup:
        print("Setup completed. Please check and update the .env file with your credentials.")
        exit(0)
    
    if args.users > 1:
        run_concurrent_bots(args.users)
    else:
        # Run single bot with specified captcha service
        bot = AppointmentBot(captcha_service=args.captcha)
        bot.process_appointment()