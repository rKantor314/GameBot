import cv2
import numpy as np
import pyautogui
import time
import sys
import json
import mss
from PIL import Image

def take_screenshot():
    """
    Takes a screenshot, downscales it if configured, and converts it to OpenCV format (BGR).
    """
    with mss.mss() as sct:
        monitor = sct.monitors[1]  # Primary monitor
        screenshot = sct.grab(monitor)
        img = Image.frombytes("RGB", (screenshot.width, screenshot.height), screenshot.rgb)
        screenshot_np = np.array(img)
        # Downscale if configured
        factor = config.get('downscale_factor', 1.0)
        if factor != 1.0:
            screenshot_np = cv2.resize(screenshot_np, None, fx=factor, fy=factor, interpolation=cv2.INTER_CUBIC)
        # Save screenshot for debugging (downscaled version)
        # cv2.imwrite('debug_screenshot.png', cv2.cvtColor(screenshot_np, cv2.COLOR_RGB2BGR))
        return cv2.cvtColor(screenshot_np, cv2.COLOR_RGB2BGR)

def find_image_on_screen(template_path, screenshot, threshold=0.9, use_mask=True):
    """
    Finds the template image on the screenshot using template matching.
    Supports PNG templates with alpha channel masks for non-square shapes.
    Ignores background (transparent areas) when matching.
    Returns the location and size if found, else None.
    """
    template = template_cache.get(template_path)
    if template is None:
        print(f"Error: Template {template_path} not in cache")
        return None

    mask = mask_cache.get(template_path) if use_mask else None
    if mask is not None:
        # Use RGB for color matching with mask
        template_color = template[:, :, :3] if len(template.shape) == 3 and template.shape[2] == 4 else template
    else:
        # No mask, use standard template matching
        template_color = template[:, :, :3] if len(template.shape) == 3 and template.shape[2] == 4 else template

    # Template matching with mask if available (color-based)
    if mask is not None:
        result = cv2.matchTemplate(screenshot, template_color, cv2.TM_CCOEFF_NORMED, mask=mask)
        print(f"Using alpha mask for color template matching")
    else:
        result = cv2.matchTemplate(screenshot, template_color, cv2.TM_CCOEFF_NORMED)
        print(f"Using standard color template matching (no mask)")

    _, max_val, _, max_loc = cv2.minMaxLoc(result)
    print(f"Match confidence for {template_path}: {max_val}")

    # If confidence is NaN, negative, or borderline with mask, retry with CCORR (keep mask)
    if mask is not None and (np.isnan(max_val) or max_val < 0 or (max_val >= 0.1 and max_val < 0.5)):
        reason = 'NaN' if np.isnan(max_val) else 'Negative' if max_val < 0 else 'Low'
        print(f"Warning: {reason} confidence with mask, retrying with CCORR")
        result = cv2.matchTemplate(screenshot, template_color, cv2.TM_CCORR_NORMED, mask=mask)
        print(f"Retrying with alpha mask for color template matching (CCORR)")
        _, max_val, _, max_loc = cv2.minMaxLoc(result)
        print(f"Match confidence after CCORR fallback for {template_path}: {max_val}")

    # Save match result heatmap for debugging
    # cv2.imwrite('debug_match_result.png', (result * 255).astype(np.uint8))

    if max_val >= threshold:
        print(f"Match found at {max_loc}")
        # Return the size of the template (ignoring any transparent padding)
        if mask is not None:
            # Find bounding box of non-transparent area
            coords = cv2.findNonZero(mask)
            if coords is not None:
                x, y, w, h = cv2.boundingRect(coords)
                return max_loc, (h, w)  # (height, width) of actual shape
        return max_loc, template.shape[:2]  # (top-left), (height, width)
    return None

def click_at(location, size):
    """
    Clicks at the center of the found location, scaling back to full resolution if downscaled.
    """
    x, y = location
    # Scale back to full resolution if downscaled
    factor = config.get('downscale_factor', 1.0)
    if factor != 1.0:
        x = int(x / factor)
        y = int(y / factor)
        size = (int(size[0] / factor), int(size[1] / factor))
    center_x = x + size[1] // 2  # size[1] is width
    center_y = y + size[0] // 2  # size[0] is height
    pyautogui.click(center_x, center_y)
    print(f"Clicked at ({center_x}, {center_y})")

# Load configuration
try:
    with open('config.json', 'r') as f:
        config = json.load(f)
except FileNotFoundError:
    print("config.json not found. Using default config.")
    config = {"states": {}}

states = config.get('states', {})
max_iterations = config.get('max_iterations', 50)

template_cache = {}
mask_cache = {}

def preload_templates(states):
    factor = config.get('downscale_factor', 1.0)

    unique_templates = set()
    for state_info in states.values():
        if "template" in state_info:
            unique_templates.add(state_info["template"])

    for template_path in unique_templates:
        template = cv2.imread(template_path, cv2.IMREAD_UNCHANGED)
        print(f"Template {template_path} shape: {template.shape}")
        if len(template.shape) == 3 and template.shape[2] == 4:
            alpha = template[:, :, 3]
            print(f"Alpha min: {alpha.min()}, max: {alpha.max()}")

        if template is not None:
            # Create mask if template has alpha with transparency
            if len(template.shape) == 3 and template.shape[2] == 4:
                template_alpha = template[:, :, 3]
                if template_alpha.min() < 255:
                    mask = cv2.threshold(template_alpha, 0, 255, cv2.THRESH_BINARY)[1].astype(np.uint8)
                    if np.any(mask):
                        if factor != 1.0:
                            mask = cv2.resize(mask, None, fx=factor, fy=factor, interpolation=cv2.INTER_NEAREST)
                        mask_cache[template_path] = mask
                        # cv2.imwrite('debug_mask.png', mask)
            # Downscale template if factor != 1.0
            if factor != 1.0:
                template = cv2.resize(template, None, fx=factor, fy=factor, interpolation=cv2.INTER_CUBIC)
            template_cache[template_path] = template
        else:
            print(f"Error preloading template {template_path}")

preload_templates(states)

def run_bot(initial_state="wait_start", max_iterations=50):
    """
    Runs the bot in a state machine loop.
    """
    current_state = initial_state
    iteration = 0

    print("Starting bot. Press Ctrl+C to stop.")
    while iteration < max_iterations:
        try:
            iteration += 1
            print(f"Current state: {current_state}, iteration: {iteration}")
            state_info = states.get(current_state)
            if not state_info:
                print(f"No configuration for state: {current_state}")
                break

            if "template" in state_info:
                screenshot = take_screenshot()
                threshold = state_info.get("threshold", 0.9)
                use_mask = state_info.get("use_mask", True)
                result = find_image_on_screen(state_info["template"], screenshot, threshold, use_mask)
                if result:
                    location, size = result
                    if state_info.get("action") == "click":
                        click_at(location, size)
                    time.sleep(state_info.get("delay_after_action", 0.05))
                    current_state = state_info["next"]
                else:
                    time.sleep(0.1)  # Wait before trying again
            elif "delay" in state_info:
                time.sleep(state_info["delay"])
                current_state = state_info.get("next", initial_state)
            else:
                print(f"No action for state: {current_state}")
                break

        except KeyboardInterrupt:
            print("Bot stopped by user.")
            break
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(1.0)

    print("Bot stopped.")

if __name__ == "__main__":
    run_bot(max_iterations=max_iterations)
