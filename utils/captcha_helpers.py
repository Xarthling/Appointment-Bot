import cv2
import numpy as np
import os
from PIL import Image
import tempfile

class SimpleDigitDetector:
    """Simple digit detector using OpenCV without TensorFlow dependencies"""
    
    @staticmethod
    def preprocess_image(image_path):
        """Preprocess image for digit detection"""
        # Read image
        img = cv2.imread(image_path)
        if img is None:
            return None
            
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply thresholding
        _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)
        
        # Apply dilation to make digits more prominent
        kernel = np.ones((2, 2), np.uint8)
        dilated = cv2.dilate(thresh, kernel, iterations=1)
        
        return dilated
    
    @staticmethod
    def contains_digit(image_path, min_area=50):
        """Check if image contains a digit based on contour area"""
        try:
            processed = SimpleDigitDetector.preprocess_image(image_path)
            if processed is None:
                return False
                
            # Find contours
            contours, _ = cv2.findContours(processed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Check if any contour has significant area
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > min_area:
                    return True
                    
            return False
        except Exception as e:
            print(f"Error checking for digits: {e}")
            return False
    
    @staticmethod
    def match_digit_template(image_path, digit):
        """Try to match a specific digit using template matching"""
        processed = SimpleDigitDetector.preprocess_image(image_path)
        if processed is None:
            return 0
        
        # Create a temporary directory for template images if needed
        templates_dir = os.path.join(os.path.dirname(__file__), "templates")
        if not os.path.exists(templates_dir):
            os.makedirs(templates_dir)
        
        # Check if we have a template for this digit
        template_path = os.path.join(templates_dir, f"{digit}.png")
        if not os.path.exists(template_path):
            # No template available
            return 0
        
        # Load template
        template = cv2.imread(template_path, cv2.IMREAD_GRAYSCALE)
        
        # Apply template matching
        result = cv2.matchTemplate(processed, template, cv2.TM_CCOEFF_NORMED)
        
        # Get the max match value
        _, max_val, _, _ = cv2.minMaxLoc(result)
        
        return max_val  # Return the match confidence

    @staticmethod
    def capture_digit_examples(browser, digit, save_dir):
        """Helper to capture examples of digits from the page for training"""
        # Create directory if it doesn't exist
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)
            
        # Find all images
        images = browser.find_elements_by_tag_name("img")
        
        # Save each image
        for i, img in enumerate(images):
            try:
                # Get image location and size
                location = img.location
                size = img.size
                
                # Take screenshot of the page
                with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmpfile:
                    browser.save_screenshot(tmpfile.name)
                    
                    # Crop the image
                    img = Image.open(tmpfile.name)
                    left = location['x']
                    top = location['y']
                    right = location['x'] + size['width']
                    bottom = location['y'] + size['height']
                    
                    img = img.crop((left, top, right, bottom))
                    img.save(os.path.join(save_dir, f"digit_{digit}_{i}.png"))
                    
                os.unlink(tmpfile.name)
            
            except Exception as e:
                print(f"Error capturing digit example: {e}")
                continue
    
    @staticmethod
    def detect_digits_in_image(image_path):
        """Detect all digits in an image and return them as text"""
        try:
            # Read image
            img = cv2.imread(image_path)
            if img is None:
                return ""
                
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Apply adaptive thresholding for better digit extraction
            thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                          cv2.THRESH_BINARY_INV, 11, 2)
            
            # Find contours - each contour might be a digit or part of a digit
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Filter contours by size (small contours are likely noise)
            valid_contours = []
            for contour in contours:
                x, y, w, h = cv2.boundingRect(contour)
                if w > 5 and h > 10 and cv2.contourArea(contour) > 30:
                    valid_contours.append(contour)
            
            # If no valid contours, return empty string
            if not valid_contours:
                return ""
            
            # Sort contours left to right (based on x-coordinate)
            sorted_contours = sorted(valid_contours, key=lambda c: cv2.boundingRect(c)[0])
            
            # Extract and process each digit
            digits = []
            for contour in sorted_contours:
                x, y, w, h = cv2.boundingRect(contour)
                # Extract digit ROI
                digit_roi = thresh[y:y+h, x:x+w]
                
                # Resize for consistency
                digit_roi = cv2.resize(digit_roi, (20, 30))
                
                # Save to temporary file for debugging if needed
                # temp_path = f"digit_temp_{len(digits)}.png"
                # cv2.imwrite(temp_path, digit_roi)
                
                # Here we would typically use a classifier to recognize the digit
                # As a simple approach, we can use template matching or a more robust OCR
                # For this example, we'll just track that we found a digit
                digits.append('X')
            
            # Return non-empty string if digits were found
            return "".join(digits)
        
        except Exception as e:
            print(f"Error detecting digits: {e}")
            return ""
    
    @staticmethod
    def find_target_number(image_path, target_number):
        """Check if image contains a specific target number"""
        try:
            # For multi-digit numbers, match the whole number
            if len(target_number) > 1:
                detected_text = SimpleDigitDetector.detect_digits_in_image(image_path)
                if len(detected_text) == len(target_number):
                    return True
            
            # Basic approach using pixel density for single digits
            img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
            if img is None:
                return False
                
            # Image pre-processing
            _, thresh = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            
            # Count white pixels (foreground)
            white_pixels = cv2.countNonZero(thresh)
            total_pixels = thresh.size
            
            # Calculate density
            density = white_pixels / total_pixels
            
            # Digit density recognition (rough estimation)
            # Different digits have different pixel densities
            # This is a very simple heuristic and would need tuning
            if target_number == '1' and 0.1 <= density <= 0.25:
                return True
            elif target_number == '4' and 0.25 <= density <= 0.4:
                return True  # Adjusted specifically for '4'
            elif target_number == '7' and 0.15 <= density <= 0.3:
                return True
            elif target_number in ['3', '5'] and 0.3 <= density <= 0.45:
                return True
            elif target_number in ['0', '2', '6', '8', '9'] and 0.4 <= density <= 0.6:
                return True
            
            return False
            
        except Exception as e:
            print(f"Error finding target number: {e}")
            return False
