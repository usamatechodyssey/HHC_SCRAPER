# import os
# import time # For testing purposes only
# from selenium import webdriver
# from selenium.webdriver.chrome.service import Service
# from selenium.webdriver.chrome.options import Options
# from selenium.webdriver.common.by import By # <--- Naya import yahan add kiya gaya hai
# from webdriver_manager.chrome import ChromeDriverManager 

# class WebDriverManager:
#     def __init__(self, headless=False):
#         """
#         WebDriver ko manage karne ke liye initializer.
#         Args:
#             headless (bool): Agar True ho to browser background mein run hoga.
#         """
#         self.headless = headless
#         self.driver = None
#         print("WebDriverManager initialized. ChromeDriver will be managed dynamically.")

#     def _get_chrome_options(self):
#         """
#         Chrome browser ke liye options configure karta hai.
#         Returns:
#             Options: Configured ChromeOptions object.
#         """
#         chrome_options = Options()
#         chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36')
#         chrome_options.add_argument("--window-size=1920,1080")
#         chrome_options.add_argument("--disable-blink-features=AutomationControlled") # Anti-detection
#         chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"]) # Anti-detection
#         chrome_options.add_experimental_option('useAutomationExtension', False) # Anti-detection
#         chrome_options.add_argument('--log-level=3') # Console output clean rakhega

#         if self.headless:
#             chrome_options.add_argument("--headless")
#             chrome_options.add_argument("--disable-gpu") # Headless ke liye aksar zaruri
#             # Headless mode mein kuch websites ko render karne ke liye mazeed options
#             chrome_options.add_argument("--no-sandbox")
#             chrome_options.add_argument("--disable-dev-shm-usage")


#         return chrome_options

#     def get_driver(self):
#         """
#         Configured Chrome WebDriver instance return karta hai.
#         Returns:
#             webdriver.Chrome: Configured and ready-to-use Chrome WebDriver.
#         """
#         if self.driver is None:
#             print("Attempting to get ChromeDriver...")
#             # ChromeDriverManager automatically correct version download karega
#             driver_path = ChromeDriverManager().install() 
#             service = Service(executable_path=driver_path)
#             chrome_options = self._get_chrome_options()
#             self.driver = webdriver.Chrome(service=service, options=chrome_options)
            
#             # Navigate to a blank page and execute script to hide navigator.webdriver
#             self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
#             print("WebDriver initialized successfully with dynamically managed ChromeDriver.")
#         return self.driver

#     def quit_driver(self):
#         """
#         WebDriver ko gracefully close karta hai.
#         """
#         if self.driver:
#             self.driver.quit()
#             self.driver = None
#             print("WebDriver closed.")

# # --- Example Usage (Optional, for testing) ---
# if __name__ == "__main__":
#     print("Testing WebDriverManager (Dynamic ChromeDriver)...")
#     try:
#         # NOTE: First time running, it will download chromedriver, might take a moment.
#         # Default headless=False, set to True if you don't want browser window
#         driver_manager = WebDriverManager(headless=False)
#         driver = driver_manager.get_driver()

#         driver.get("https://www.whatismybrowser.com/detect/what-is-my-user-agent")
#         # Ab By.ID sahi tareeqe se import ho chuka hai
#         print(f"Browser User Agent: {driver.find_element(By.ID, 'detected_user_agent').text}") 
        
#         # Test anti-detection (if working, it should not show 'webdriver' property)
#         webdriver_status = driver.execute_script("return navigator.webdriver")
#         print(f"Navigator.webdriver status: {webdriver_status}") # Should be undefined/false

#         time.sleep(5) # Thori der ke liye browser ko open rakhega

#     except Exception as e:
#         print(f"An error occurred during WebDriver testing: {e}")
#     finally:
#         if 'driver_manager' in locals():
#             driver_manager.quit_driver()
#     print("WebDriverManager test finished.")
# 📂 chrome_driver_handler.py
# Dynamic WebDriver Lifecycle & Anti-Detection Manager — HHC_SCRAPER Enterprise Edition
# Features: Centralized Logging, Chrome DevTools Protocol (CDP) Anti-Detection,
#           Modern Headless Engine (--headless=new), and Fail-Safe Driver Teardown.

from typing import Optional

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# Centralized Logger Integration
from logger_config import get_logger

logger = get_logger(__name__)


class WebDriverManager:
    """
    Manages the lifecycle, anti-detection flags, and configuration
    for dynamic Selenium Chrome instances.
    """

    def __init__(self, headless: bool = False):
        self.headless = headless
        self.driver: Optional[webdriver.Chrome] = None
        logger.info(
            "🌐 [WebDriverManager] Initialized (Headless Mode: %s).",
            self.headless,
        )

    def _get_chrome_options(self) -> Options:
        """Configures production-grade Chrome arguments and stealth options."""
        options = Options()

        # Realistic User-Agent string
        options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--start-maximized")

        # Anti-Detection Flags
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

         # 🔒 Anti-Freeze & Low-Memory Flags (PC ko freeze hone se rokte hain)
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-software-rasterizer")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-infobars")
        options.add_argument("--disable-notifications")
        options.add_argument("--log-level=3")

        # Modern Chrome Headless Engine
        if self.headless:
            options.add_argument("--headless=new")
            options.add_argument("--disable-gpu")

        return options

    def get_driver(self) -> webdriver.Chrome:
        """
        Instantiates or returns the configured Chrome WebDriver with active CDP stealth.
        """
        if self.driver is not None:
            return self.driver

        logger.info("🔧 Attempting to initialize dynamic ChromeDriver binary...")
        try:
            driver_path = ChromeDriverManager().install()
            service = Service(executable_path=driver_path)
            options = self._get_chrome_options()

            self.driver = webdriver.Chrome(service=service, options=options)

            # CDP Script Injection: Ensures navigator.webdriver is masked on ALL pages & popups
            self.driver.execute_cdp_cmd(
                "Page.addScriptToEvaluateOnNewDocument",
                {
                    "source": """
                        Object.defineProperty(navigator, 'webdriver', {
                            get: () => undefined
                        });
                    """
                },
            )

            logger.info("✅ WebDriver successfully initialized with active anti-bot masking.")
            return self.driver

        except WebDriverException as e:
            logger.exception("❌ Failed to initialize Chrome WebDriver: %s", e)
            raise
        except Exception as e:
            logger.exception("❌ Unexpected error during WebDriver initialization: %s", e)
            raise

    def quit_driver(self) -> None:
        """Gracefully terminates the browser process and releases system handles."""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("🛑 ChromeDriver session terminated successfully.")
            except Exception as e:
                logger.warning("⚠️ Exception during WebDriver teardown: %s", e)
            finally:
                self.driver = None


# ================================================================
# 🧪 LOCAL CLI TESTING
# ================================================================
if __name__ == "__main__":
    from logger_config import setup_logging

    setup_logging()
    test_manager = WebDriverManager(headless=False)
    try:
        drv = test_manager.get_driver()
        drv.get("https://httpbin.org/headers")
    finally:
        test_manager.quit_driver()