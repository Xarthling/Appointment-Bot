from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import config
import time
import os
import base64
import requests
import json
import cv2
import numpy as np
import tempfile
import io
from PIL import Image

# Try to import pytesseract if available
try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False

class CaptchaSolver:
    """Handle CAPTCHA solving operations"""
    
    def __init__(self, driver, logger, api_key=None, captcha_service=None):
        self.driver = driver
        self.logger = logger
        self.api_key = api_key or os.getenv("CAPTCHA_API_KEY")
        
        # Use explicitly provided captcha_service, or get from environment/config
        if captcha_service:
            self.captcha_service = captcha_service
        else:
            self.captcha_service = os.getenv("CAPTCHA_SERVICE") or config.CAPTCHA_SERVICE
        
        # Force ocr service if specified in config but not overridden
        if not captcha_service and self.captcha_service != "manual":
            self.captcha_service = "ocr"
        
        # Log the chosen captcha service
        self.logger.info(f"Initialized CaptchaSolver with service: {self.captcha_service}")
        
        if self.captcha_service == "image_recognition":
            # Rename to avoid confusion with TensorFlow-related errors
            self.captcha_service = "ocr"
            
        # Check for pytesseract availability
        if self.captcha_service == "ocr" and not TESSERACT_AVAILABLE:
            self.logger.warning("Pytesseract not available, will use OpenCV-based detection")
    
    def solve_captcha(self):
        """Handle CAPTCHA challenge based on configured method"""
        self.logger.info(f"Solving CAPTCHA using {self.captcha_service} method")
        
        try:
            # Trigger CAPTCHA verification first
            verify_button = WebDriverWait(self.driver, config.SHORT_TIMEOUT).until(
                EC.element_to_be_clickable((By.ID, config.ELEMENT_IDS["bls_verify_button"]))
            )
            verify_button.click()
            self.logger.debug("CAPTCHA verification triggered")
            
            # Add a delay to ensure the CAPTCHA loads
            time.sleep(3)
            
            # Take a screenshot for debugging
            screenshot_path = f"captcha_screenshot_{int(time.time())}.png"
            self.driver.save_screenshot(screenshot_path)
            self.logger.info(f"Saved CAPTCHA screenshot to {screenshot_path}")
            
            # Solve CAPTCHA using the configured method
            if self.captcha_service == "manual":
                return self._manual_solve()
            elif self.captcha_service == "ocr":
                return self._solve_with_ocr()
            elif self.captcha_service == "2captcha":
                return self._solve_with_2captcha()
            elif self.captcha_service == "anticaptcha":
                return self._solve_with_anticaptcha()
            else:
                self.logger.warning(f"Unknown CAPTCHA service: {self.captcha_service}, defaulting to manual")
                return self._manual_solve()
                
        except Exception as e:
            self.logger.error(f"Error solving CAPTCHA: {e}")
            self.logger.save_page_source(self.driver, "captcha_error")
            raise
    
    def _solve_with_ocr(self):
        """Solve CAPTCHA using OCR (without TensorFlow dependencies)"""
        self.logger.info("Solving CAPTCHA with OCR")
        
        try:
            time.sleep(2)  # Wait for the CAPTCHA to fully load
            
            # Get page source for debugging
            page_source_path = f"captcha_page_source_{int(time.time())}.html"
            with open(page_source_path, "w", encoding="utf-8") as f:
                f.write(self.driver.page_source)
            self.logger.info(f"Saved page source to {page_source_path}")
            
            # Take a screenshot of the entire page
            screenshot_path = f"captcha_full_page_{int(time.time())}.png"
            self.driver.save_screenshot(screenshot_path)
            self.logger.info(f"Saved full page screenshot to {screenshot_path}")
            
            # First, find the target number from the CAPTCHA text instruction
            captcha_text = self._get_captcha_instruction_text()
            target_number = self._extract_target_number_from_text(captcha_text)
            
            if not target_number:
                self.logger.warning("Could not extract target number from instructions")
                # Try to get it from page text as fallback
                page_text = self.driver.find_element(By.TAG_NAME, "body").text
                target_number = self._extract_target_number_from_text(page_text)
                
            if not target_number:
                self.logger.warning("Could not determine target number, falling back to manual solving")
                return self._manual_solve()
                
            self.logger.info(f"Target number identified: {target_number}")
            
            # Find the CAPTCHA images
            captcha_images = self._locate_captcha_images()
            
            if not captcha_images:
                self.logger.warning("No CAPTCHA images found")
                return self._manual_solve()
            
            self.logger.info(f"Found {len(captcha_images)} CAPTCHA images")
            
            # Create debug directory
            debug_dir = config.DEBUG_DIR
            os.makedirs(debug_dir, exist_ok=True)
            
            # Process each image looking for the target number
            for i, img_element in enumerate(captcha_images):
                try:
                    # Create unique filename with timestamp
                    timestamp = int(time.time() * 1000)
                    img_path = f"{debug_dir}/captcha_img_{i}_{timestamp}.png"
                    
                    # Take screenshot of the image
                    img_element.screenshot(img_path)
                    self.logger.debug(f"Saved CAPTCHA image {i} to {img_path}")
                    
                    # Determine if this image contains the target number
                    should_click = self._image_contains_number(img_path, target_number, i)
                    
                    if should_click:
                        self.logger.info(f"Image {i} appears to contain number {target_number}, clicking")
                        img_element.click()
                        time.sleep(0.5)
                    else:
                        self.logger.debug(f"Image {i} does not appear to contain number {target_number}")
                    
                    # Don't delete debug images in case we need to review them later
                    
                except Exception as e:
                    self.logger.error(f"Error processing image {i}: {e}")
            
            # Submit the CAPTCHA solution
            submit_button = self._find_submit_button()
            if submit_button:
                self.logger.info("Found submit button, clicking...")
                submit_button.click()
                time.sleep(2)
            else:
                self.logger.warning("Could not find submit button")
            
            # Verify submission was successful
            try:
                WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.ID, config.ELEMENT_IDS["bls_email"]))
                )
                self.logger.info("CAPTCHA solved successfully")
                return True
            except:
                self.logger.warning("OCR CAPTCHA solving might have failed, falling back to manual")
                return self._manual_solve()
            
        except Exception as e:
            self.logger.error(f"Error solving CAPTCHA with OCR: {e}")
            return self._manual_solve()

    def _get_captcha_instruction_text(self):
        """Extract the CAPTCHA instruction text"""
        instruction_text = ""
        
        try:
            # Try various selectors to find the instruction text
            selectors = [
                # Prioritize selectors that might contain the complete instruction
                "//div[contains(text(), 'Please select all boxes with number')]",
                "//p[contains(text(), 'Please select all boxes with number')]",
                "//span[contains(text(), 'Please select all boxes with number')]",
                "//label[contains(text(), 'Please select all boxes with number')]",
                
                # Original selectors
                "//div[contains(@class, 'captcha-container')]//p",
                "//div[contains(@class, 'captcha-container')]//div[contains(text(), 'select')]",
                "//div[contains(text(), 'select all boxes with number')]",
                "//div[contains(text(), 'select') and contains(text(), 'number')]",
                "//p[contains(text(), 'select') and contains(text(), 'number')]",
                "//label[contains(text(), 'select') and contains(text(), 'number')]",
            ]
            
            for selector in selectors:
                try:
                    elements = self.driver.find_elements(By.XPATH, selector)
                    for element in elements:
                        text = element.text.strip()
                        if text and ('number' in text.lower() or 'select' in text.lower()):
                            self.logger.debug(f"Found CAPTCHA instruction text: '{text}'")
                            return text
                except:
                    continue
            
            # Try getting text directly from the captcha container
            try:
                container = self.driver.find_element(By.XPATH, config.XPATHS["captcha_container"])
                text = container.text.strip()
                if text:
                    self.logger.debug(f"Found text in captcha container: '{text}'")
                    return text
            except:
                pass
                
            self.logger.warning("Could not find CAPTCHA instruction text")
            return ""
            
        except Exception as e:
            self.logger.error(f"Error getting CAPTCHA instruction text: {e}")
            return ""

    def _extract_target_number_from_text(self, text):
        """Extract target number from instruction text"""
        import re
        
        if not text:
            return None
            
        self.logger.debug(f"Extracting target number from text: '{text}'")
        
        # Common patterns in CAPTCHA instructions
        patterns = [
            # Exact match for the format provided
            r"Please select all boxes with number (\d+)",
            r"please select all boxes with number (\d+)",
            r"select all boxes with number (\d+)",
            
            # Original patterns
            r"select.*?(\d+)",
            r"number (\d+)",
            r"with (\d+)",
            r"digit (\d+)",
            r"number[^\d]*(\d+)",
            r"select[^\d]*(\d+)",
            r"'(\d+)'",
            r"\"(\d+)\"",
            r"[^\d](\d{1,3})[^\d]"  # Find isolated numbers with 1-3 digits
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                number = match.group(1)
                self.logger.info(f"Extracted target number: {number} from instruction: '{text}' using pattern: {pattern}")
                return number
        
        # Last resort: extract all numbers and use the most likely one (1-3 digits)
        all_numbers = re.findall(r'\d+', text)
        if all_numbers:
            # Filter to numbers with 1-3 digits
            valid_numbers = [n for n in all_numbers if 1 <= len(n) <= 3]
            if valid_numbers:
                number = valid_numbers[0]
                self.logger.info(f"Extracted target number (last resort): {number} from: '{text}'")
                return number
        
        self.logger.warning(f"Could not extract any number from: '{text}'")
        return None

    def _image_contains_number(self, img_path, target_number, img_index):
        """Determine if the image contains the target number using multiple methods"""
        # Use multiple detection methods and combine their results
        methods_tried = 0
        methods_positive = 0
        
        # Method 1: OCR with Tesseract if available
        if TESSERACT_AVAILABLE:
            try:
                methods_tried += 1
                detected_text = pytesseract.image_to_string(
                    img_path, 
                    config='--psm 10 --oem 3 -c tessedit_char_whitelist=0123456789'
                ).strip()
                
                self.logger.debug(f"Image {img_index}: Tesseract detected: '{detected_text}'")
                
                if detected_text and target_number in detected_text:
                    self.logger.info(f"Tesseract found target number {target_number} in image {img_index}")
                    methods_positive += 1
            except Exception as e:
                self.logger.error(f"Error with Tesseract OCR: {e}")
        
        # Method 2: Check for digit presence using contours
        try:
            methods_tried += 1
            has_digit = SimpleDigitDetector.contains_digit(img_path)
            if has_digit:
                self.logger.debug(f"SimpleDigitDetector found potential digit in image {img_index}")
                methods_positive += 1
        except Exception as e:
            self.logger.error(f"Error with SimpleDigitDetector: {e}")
        
        # Method 3: Basic image analysis for text presence
        try:
            methods_tried += 1
            basic_has_text = self._basic_text_detection(img_path)
            if basic_has_text:
                self.logger.debug(f"Basic analysis suggests image {img_index} contains text")
                methods_positive += 1
        except Exception as e:
            self.logger.error(f"Error with basic text detection: {e}")
        
        # Decision logic: if any method gives a positive result, select the image
        # This is more aggressive but better than missing the correct image
        return methods_positive > 0

    def _process_image_without_ocr(self, img_path, img_element):
        """Process image using basic CV techniques without OCR"""
        try:
            # Read the image
            img = cv2.imread(img_path)
            if img is None:
                self.logger.error(f"Could not read image: {img_path}")
                return
            
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Threshold to get binary image
            _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)
            
            # Count white pixels (text pixels)
            white_pixel_count = cv2.countNonZero(thresh)
            
            # If there are enough white pixels, likely contains text
            if white_pixel_count > 50:  # Adjust threshold as needed
                self.logger.debug(f"Image has {white_pixel_count} text pixels, might contain number")
                img_element.click()
                time.sleep(0.5)
            else:
                self.logger.debug(f"Image has only {white_pixel_count} text pixels, probably no number")
                
        except Exception as e:
            self.logger.error(f"Error in basic image processing: {e}")
    
    def _solve_with_2captcha(self):
        """Solve CAPTCHA using 2Captcha service"""
        if not self.api_key:
            self.logger.error("No 2Captcha API key provided")
            raise ValueError("2Captcha API key is required")
            
        self.logger.info("Solving CAPTCHA with 2Captcha")
        
        try:
            # Detect the type of CAPTCHA being displayed
            captcha_type = self._detect_captcha_type()
            
            if (captcha_type == "image"):
                return self._solve_image_captcha()
            elif (captcha_type == "recaptcha"):
                return self._solve_recaptcha()
            else:
                self.logger.warning(f"Unrecognized CAPTCHA type: {captcha_type}, falling back to manual")
                return self._manual_solve()
                
        except Exception as e:
            self.logger.error(f"Error with 2Captcha solving: {e}")
            return self._manual_solve()
    
    def _solve_with_anticaptcha(self):
        """Solve CAPTCHA using Anti-Captcha service"""
        # Implementation similar to _solve_with_2captcha but for Anti-Captcha service
        self.logger.info("Anti-Captcha service not fully implemented yet")
        return self._manual_solve()
    
    def _detect_captcha_type(self):
        """Detect the type of CAPTCHA present on the page"""
        # Check for image selection CAPTCHA
        try:
            if self.driver.find_elements(By.XPATH, config.XPATHS["captcha_images"]):
                return "image_selection"
        except:
            pass
            
        # Check for image CAPTCHA
        try:
            if self.driver.find_element(By.XPATH, "//img[contains(@src, 'captcha')]"):
                return "image"
        except:
            pass
            
        # Check for reCAPTCHA
        try:
            if self.driver.find_element(By.XPATH, "//div[contains(@class, 'g-recaptcha')]"):
                return "recaptcha"
        except:
            pass
            
        return "unknown"
    
    def _solve_image_captcha(self):
        """Solve image-based CAPTCHA"""
        self.logger.debug("Attempting to solve image CAPTCHA")
        
        try:
            # Find the CAPTCHA image
            img_element = self.driver.find_element(By.XPATH, "//img[contains(@src, 'captcha')]")
            
            # Get the image source
            if 'data:image' in img_element.get_attribute('src'):
                # Handle base64 encoded image
                img_base64 = img_element.get_attribute('src').split(',')[1]
                
                # Save image temporarily
                img_path = "temp_captcha.png"
                with open(img_path, "wb") as img_file:
                    img_file.write(base64.b64decode(img_base64))
            else:
                # Handle regular image URL
                img_url = img_element.get_attribute('src')
                response = requests.get(img_url)
                
                # Save image temporarily
                img_path = "temp_captcha.png"
                with open(img_path, "wb") as img_file:
                    img_file.write(response.content)
            
            # Send to 2Captcha
            captcha_id = self._send_captcha_to_2captcha(img_path)
            
            # Get solution
            solution = self._get_2captcha_solution(captcha_id)
            
            # Clean up temp file
            os.remove(img_path)
            
            # Enter the solution
            solution_field = self.driver.find_element(By.ID, "captcha_input")  # Update with actual ID
            solution_field.send_keys(solution)
            
            # Submit the solution
            submit_btn = self.driver.find_element(By.XPATH, "//button[contains(@type, 'submit')]")
            submit_btn.click()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error solving image CAPTCHA: {e}")
            return False
    
    def _solve_recaptcha(self):
        """Solve reCAPTCHA"""
        self.logger.debug("Attempting to solve reCAPTCHA")
        
        try:
            # Find the site key
            site_key = self.driver.find_element(By.XPATH, "//div[contains(@class, 'g-recaptcha')]").get_attribute("data-sitekey")
            
            # Get the page URL
            page_url = self.driver.current_url
            
            # Send to 2Captcha
            captcha_id = self._send_recaptcha_to_2captcha(site_key, page_url)
            
            # Get solution
            g_response = self._get_2captcha_solution(captcha_id)
            
            # Set the response in the hidden input
            self.driver.execute_script(f'document.getElementById("g-recaptcha-response").innerHTML="{g_response}";')
            
            # Trigger form submission or callback
            self.driver.execute_script("___grecaptcha_cfg.clients[0].aa.l.callback(arguments[0]);", g_response)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error solving reCAPTCHA: {e}")
            return False
    
    def _send_captcha_to_2captcha(self, img_path):
        """Send image CAPTCHA to 2Captcha and get ID"""
        url = f"https://2captcha.com/in.php"
        
        with open(img_path, "rb") as img_file:
            files = {"file": img_file}
            data = {"key": self.api_key}
            
            response = requests.post(url, files=files, data=data)
            
            if "OK|" in response.text:
                captcha_id = response.text.split("|")[1]
                self.logger.debug(f"CAPTCHA sent to 2Captcha, ID: {captcha_id}")
                return captcha_id
            else:
                raise Exception(f"Error sending CAPTCHA to 2Captcha: {response.text}")
    
    def _send_recaptcha_to_2captcha(self, site_key, page_url):
        """Send reCAPTCHA to 2Captcha and get ID"""
        url = "https://2captcha.com/in.php"
        data = {
            "key": self.api_key,
            "method": "userrecaptcha",
            "googlekey": site_key,
            "pageurl": page_url,
            "json": 1
        }
        
        response = requests.post(url, data=data)
        result = json.loads(response.text)
        
        if result["status"] == 1:
            self.logger.debug(f"reCAPTCHA sent to 2Captcha, ID: {result['request']}")
            return result["request"]
        else:
            raise Exception(f"Error sending reCAPTCHA to 2Captcha: {result['request']}")
    
    def _get_2captcha_solution(self, captcha_id):
        """Get solution from 2Captcha"""
        url = f"https://2captcha.com/res.php?key={self.api_key}&action=get&id={captcha_id}&json=1"
        
        max_attempts = 30
        for attempt in range(max_attempts):
            time.sleep(5)  # Wait 5 seconds between attempts
            
            response = requests.get(url)
            result = json.loads(response.text)
            
            if result["status"] == 1:
                self.logger.info("Received CAPTCHA solution from 2Captcha")
                return result["request"]
                
            self.logger.debug(f"CAPTCHA not ready yet, waiting... ({attempt+1}/{max_attempts})")
            
        raise Exception("Timed out waiting for CAPTCHA solution")
    
    def _manual_solve(self):
        """Manual CAPTCHA solving with timeout"""
        self.logger.info(f"Waiting {config.CAPTCHA_TIMEOUT} seconds for manual CAPTCHA solving")
        print(f"CAPTCHA triggered. Please solve it manually within {config.CAPTCHA_TIMEOUT} seconds...")
        
        # Wait for the specified timeout
        time.sleep(config.CAPTCHA_TIMEOUT)
        
        # Check if the login form is now accessible as a simple verification
        try:
            WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable((By.ID, config.ELEMENT_IDS["bls_email"]))
            )
            self.logger.info("CAPTCHA appears to be solved successfully")
            return True
        except:
            self.logger.warning("CAPTCHA might not be solved yet, proceeding anyway")
            return False

    def _locate_captcha_images(self):
        """Find CAPTCHA images using multiple methods"""
        captcha_images = []
        
        # Method 1: Try the specific XPath for the captcha container
        try:
            container = self.driver.find_element(By.XPATH, config.XPATHS["captcha_container"])
            images = container.find_elements(By.TAG_NAME, "img")
            if images:
                self.logger.debug(f"Found {len(images)} images in captcha container")
                captcha_images.extend(images)
        except Exception as e:
            self.logger.debug(f"Could not find captcha container: {e}")
        
        # Method 2: Look for images with specific classes or attributes
        if not captcha_images:
            try:
                images = self.driver.find_elements(By.CSS_SELECTOR, "img.captcha-image, img[alt*='captcha'], img[src*='captcha']")
                if images:
                    self.logger.debug(f"Found {len(images)} images with captcha class/attributes")
                    captcha_images.extend(images)
            except Exception as e:
                self.logger.debug(f"Error finding captcha images by class/attributes: {e}")
        
        # Method 3: Look for images within divs with relevant classes/ids
        if not captcha_images:
            try:
                divs = self.driver.find_elements(By.CSS_SELECTOR, "div.captcha, div#captcha, div[class*='captcha'], div[id*='captcha']")
                for div in divs:
                    imgs = div.find_elements(By.TAG_NAME, "img")
                    if imgs:
                        self.logger.debug(f"Found {len(imgs)} images in captcha div")
                        captcha_images.extend(imgs)
            except Exception as e:
                self.logger.debug(f"Error finding captcha images in divs: {e}")
        
        # Method 4: Last resort - get all images of reasonable size
        if not captcha_images:
            try:
                all_images = self.driver.find_elements(By.TAG_NAME, "img")
                for img in all_images:
                    try:
                        # Only include reasonable sized images (not tiny icons or huge banners)
                        if img.is_displayed():
                            width = img.size['width']
                            height = img.size['height']
                            if 30 <= width <= 300 and 30 <= height <= 300:
                                captcha_images.append(img)
                    except:
                        continue
                self.logger.debug(f"Found {len(captcha_images)} reasonably sized images")
            except Exception as e:
                self.logger.debug(f"Error finding all images: {e}")
        
        # Return unique images
        return list(set(captcha_images))

    def _basic_text_detection(self, img_path):
        """Basic text detection in an image"""
        try:
            # Read the image
            img = cv2.imread(img_path)
            if img is None:
                return False
            
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Apply different thresholds and check
            methods = [
                # Regular binary threshold
                lambda: cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)[1],
                # Adaptive threshold
                lambda: cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                            cv2.THRESH_BINARY_INV, 11, 2),
                # Otsu's threshold
                lambda: cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
            ]
            
            for method in methods:
                thresh = method()
                
                # Count white pixels (text pixels)
                white_pixels = cv2.countNonZero(thresh)
                total_pixels = thresh.shape[0] * thresh.shape[1]
                white_ratio = white_pixels / total_pixels
                
                # Check if the ratio is in a reasonable range for text
                if 0.05 < white_ratio < 0.5:
                    return True
            
            return False
                
        except Exception as e:
            self.logger.error(f"Error in basic image processing: {e}")
            return False

    def _find_submit_button(self):
        """Find the submit button for the CAPTCHA form"""
        selectors = [
            (By.XPATH, config.XPATHS["captcha_submit"]),
            (By.XPATH, "//button[contains(@type,'submit')]"),
            (By.XPATH, "//input[contains(@type,'submit')]"),
            (By.XPATH, "//button[contains(text(),'Submit')]"),
            (By.XPATH, "//button[contains(text(),'Verify')]"),
            (By.XPATH, "//button[contains(@class,'submit')]"),
            (By.XPATH, "//button[contains(@class,'verify')]"),
            (By.XPATH, "//button")
        ]
        
        for by, selector in selectors:
            try:
                buttons = self.driver.find_elements(by, selector)
                for button in buttons:
                    if button.is_displayed():
                        return button
            except:
                continue
        
        return None
