
import os
import sys
import json
from hhc_scraper import HHCScraper # Ensure this path is correct based on file structure

# --- GLOBAL CONFIGURATION (آپ یہاں تبدیلیاں کریں گے) ---
# Apni asal categories yahan define karein.
# 'name': Ye category ka display name hai (jaise aapki website par dikhega).
# 'parent': Ye main category hai (aapki CSV ke 'categories' field ka pehla part).
# 'hhc_main_category_slug': HHC ki main category ka URL slug.
# 'hhc_sub_category_slug': HHC ki sub-category ka URL slug. Agar main category hai to None.
YOUR_REAL_CATEGORIES = [
    # Verify these slugs manually on HHC website after login
    # Example:
    # HHC URL: https://member.hhcdropshipping.com/en/collections?category=electronics-appliances&&subcategory=mobile-accessories
    # So, hhc_main_category_slug = 'electronics-appliances'
    # And hhc_sub_category_slug = 'mobile-accessories'
      {'name': 'groceries', 'parent': 'groceries', 'hhc_main_category_slug': 'groceries', 'hhc_sub_category_slug': 'baking-and-cooking'}# Simple product ka example
]

# Scraper ke run-time settings
SCRAPE_HEADLESS = False # True to run browser in background, False to see browser window
OUTPUT_CSV_FILENAME = "pocketvalue_hhc_final_products.csv"

def main():
    """
    Scraping process start karta hai.
    """
    print("🚀 Starting PocketValue HHC Scraper...")

    # Make sure required Python libraries are installed
    try:
        import selenium
        import bs4
        import webdriver_manager # This refers to the pip package, not local file
    except ImportError:
        print("\n❌ Required Python libraries are not installed.")
        print("   Please run: pip install selenium beautifulsoup4 webdriver-manager")
        sys.exit(1)

    # HHCScraper ko initialize karein
    scraper = HHCScraper(
        headless=SCRAPE_HEADLESS,
        output_file=OUTPUT_CSV_FILENAME
    )

    try:
        # Scraping process run karein
        scraper.run(YOUR_REAL_CATEGORIES)
    except ValueError as e: # Catch the specific ValueError from hhc_scraper for credentials
        print(f"\n❌ Configuration Error: {e}")
        print("   Please ensure you have updated the credentials in 'hhc_scraper.py'.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ A critical error occurred during scraping: {e}")
        sys.exit(1) # Exit with an error code
    finally:
        # Ensure driver is always closed
        if 'scraper' in locals() and scraper.driver: # Check if scraper object and driver exist
            scraper.driver_manager.quit_driver()
            print("\n✅ Scraping process completed (or terminated).")


if __name__ == "__main__":
    main()


    