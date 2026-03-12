# filepath: f:\Hassan'sWork\NewStart\AppointmentBot\config.py
import os
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

# URLs
BLS_LOGIN_URL = "https://ita-pak.blsinternational.com/Global/account/login"
GMAIL_URL = "https://mail.google.com"

# Credentials - from environment variables for security
BLS_EMAIL = os.getenv("BLS_EMAIL", "malik.hassan5499@gmail.com")
BLS_PASSWORD = os.getenv("BLS_PASSWORD", "Radeon12")
GMAIL_EMAIL = os.getenv("GMAIL_EMAIL", "malik.hassan5499@gmail.com")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "pnrverkpixpejjrg")

# Element IDs and XPaths
ELEMENT_IDS = {
    "bls_email": "UserId8",
    "bls_password": "Password5",
    "bls_verify_button": "btnVerify",
    "bls_login_button": "btnSubmit",
    "gmail_username": "identifierId",
    "gmail_next": "identifierNext",
    "gmail_password_next": "passwordNext",
}

XPATHS = {
    "gmail_password": "//input[@name='Passwd']",
    "gmail_emails": "//div[@role='main']//tr",
    "otp_content": "//div[contains(text(), 'OTP')] | //div[contains(text(), 'code')]",
    "otp_submit": "//button[@type='submit']",
    "captcha_container": "//div[contains(@class, 'captcha-container') or contains(@class, 'captcha') or contains(@id, 'captcha')]",
    "captcha_images": "//div[contains(@class, 'captcha-container') or contains(@class, 'captcha')]//img",
    "captcha_submit": "//button[contains(@type, 'submit') or contains(text(), 'Submit') or contains(text(), 'Verify')]",
}

# CAPTCHA XPaths - Adding more selectors to better find elements
XPATHS.update({
    "captcha_instructions": "//div[contains(@class, 'captcha')]//*[contains(text(), 'select') or contains(text(), 'number')]",
    "captcha_container": "//div[contains(@class, 'captcha-container') or contains(@class, 'captcha') or contains(@id, 'captcha') or contains(@class, 'challenge')]",
    "captcha_images": "//div[contains(@class, 'captcha') or contains(@class, 'challenge')]//img",
    "captcha_submit": "//button[contains(@type, 'submit') or contains(text(), 'Submit') or contains(text(), 'Verify') or contains(@class, 'submit')]",
})

# CAPTCHA XPaths - Adding more specific selectors for the instruction format
XPATHS.update({
    "captcha_instructions": "//div[contains(text(), 'Please select all boxes with number')] | //p[contains(text(), 'Please select all boxes with number')]",
})

# Timeouts
CAPTCHA_TIMEOUT = 40
ELEMENT_TIMEOUT = 30
SHORT_TIMEOUT = 20
GMAIL_LOAD_TIMEOUT = 20
OTP_TIMEOUT = 20

# WebDriver options
HEADLESS_MODE = False
CHROME_OPTIONS = [
    '--no-sandbox',
    '--disable-dev-shm-usage',
    # Add '--headless' if HEADLESS_MODE is True
]

# Concurrency settings
MAX_CONCURRENT_USERS = 10

# CAPTCHA service
CAPTCHA_SERVICE = os.getenv("CAPTCHA_SERVICE", "ocr")
CAPTCHA_API_KEY = os.getenv("CAPTCHA_API_KEY", "")

# Debug settings
DEBUG_SAVE_IMAGES = True
DEBUG_DIR = "captcha_debug"