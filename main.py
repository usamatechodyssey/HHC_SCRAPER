# # 📂 main.py

# import sys

# # Custom Modules
# from hhc_scraper import HHCScraper

# # --- GLOBAL CONFIGURATION ---
# YOUR_REAL_CATEGORIES = [
#     # HHC URL category matching query parameters
#     # Example: collections?category=groceries&&subcategory=baking-and-cooking
#     {
#         'name': 'Baking and Cooking', 
#         'parent': 'grocery-pets', 
#         'hhc_main_category_slug': 'groceries', 
#         'hhc_sub_category_slug': 'baking-and-cooking'
#     }
# ]

# # Scraper run-time settings
# SCRAPE_HEADLESS = False # Set to True to run browser in background, False to see browser window
# OUTPUT_CSV_FILENAME = "pocketvalue_hhc_final_products.csv"

# def main():
#     """
#     Scraping process start karta hai.
#     """
#     print("🚀 Starting PocketValue HHC Scraper...")

#     # Required libraries sanity check
#     try:
#         import selenium
#         import bs4
#         import webdriver_manager
#     except ImportError:
#         print("\n❌ Required Python libraries are not installed.")
#         print("   Please run: pip install selenium beautifulsoup4 webdriver-manager")
#         sys.exit(1)

#     # Clean up output filename to pass as prefix to the constructor
#     clean_prefix = OUTPUT_CSV_FILENAME.split(".csv")[0]

#     # ✅ FIXED: Changed 'output_file' parameter key to 'output_file_prefix' to prevent Mongoose-init TypeError crash!
#     scraper = HHCScraper(
#         headless=SCRAPE_HEADLESS,
#         output_file_prefix=clean_prefix
#     )

#     try:
#         # Scraping process run karein
#         scraper.run(YOUR_REAL_CATEGORIES)
#     except ValueError as e:
#         print(f"\n❌ Configuration Error: {e}")
#         print("   Please ensure you have updated the credentials in 'hhc_scraper.py'.")
#         sys.exit(1)
#     except Exception as e:
#         print(f"\n❌ A critical error occurred during scraping: {e}")
#         sys.exit(1)
#     finally:
#         # Ensure driver is always closed
#         if 'scraper' in locals() and scraper.driver:
#             scraper.driver_manager.quit_driver()
#             print("\n✅ Scraping process completed (or terminated).")


# if __name__ == "__main__":
#     main()

# 📂 main.py

import sys

# Custom Modules
from hhc_scraper import HHCScraper

# ================================================================
# 🗂️ COMPLETE HHC CATEGORY LIST (All 17 Top-Level Categories)
# ================================================================
YOUR_REAL_CATEGORIES = [
    # HHC ki puri 17 top-level categories. Scraper in sab ko ek ek karke scrape karega.
    # Agar aap chahein toh specific subcategories bhi add kar sakte hain (hhc_sub_category_slug),
    # lekin agar sirf top-level slug do ge to wo us category ki saari products (mix) le aayega.
    # Hamara naya classification system har product ko uski sahi PocketValue category mein map kar dega.
    
    # {'name': 'Home & Living', 'hhc_main_category_slug': 'home-living'},
    # {'name': 'Electronics & Appliances', 'hhc_main_category_slug': 'electronics-appliances'},
    # {'name': 'Health & Beauty', 'hhc_main_category_slug': 'health-beauty'},
    # {'name': 'Islamic & Cultural', 'hhc_main_category_slug': 'islamic-cultural'},
    # {'name': 'Tools & DIY', 'hhc_main_category_slug': 'tools-diy'},
    # {'name': 'Automotive', 'hhc_main_category_slug': 'automotive'},
    # {'name': 'Books & Stationery', 'hhc_main_category_slug': 'books-stationery'},
    # {'name': 'Pets & Animals', 'hhc_main_category_slug': 'pets-animals'},
    # {'name': 'Events & Gifting', 'hhc_main_category_slug': 'events-gifting'},
    # {'name': 'Travel & Outdoor', 'hhc_main_category_slug': 'travel-outdoor'},
    # {'name': 'Fashion & Apparel', 'hhc_main_category_slug': 'fashion-apparel'},
    # {'name': 'Toys & Games', 'hhc_main_category_slug': 'toys-games'},
    # {'name': 'Dolls & Action Figures', 'hhc_main_category_slug': 'dolls-action-figures'},
    {'name': 'Groceries', 'hhc_main_category_slug': 'groceries'}
    # {'name': 'Kids Accessories', 'hhc_main_category_slug': 'kids-accessories'},
    # {'name': 'Chemicals & Raw Materials', 'hhc_main_category_slug': 'chemicals-raw-materials'},
    # {'name': 'Packaging Material', 'hhc_main_category_slug': 'packaging-material'},
]

# Scraper run-time settings
SCRAPE_HEADLESS = True  # True for background, False to see browser
OUTPUT_CSV_FILENAME = "pocketvalue_hhc_final_products.csv"

def main():
    """
    Scraping process start karta hai.
    """
    print("🚀 Starting PocketValue HHC Scraper...")

    # Required libraries sanity check
    try:
        import selenium
        import bs4
        import webdriver_manager
    except ImportError:
        print("\n❌ Required Python libraries are not installed.")
        print("   Please run: pip install selenium beautifulsoup4 webdriver-manager")
        sys.exit(1)

    # Clean up output filename
    clean_prefix = OUTPUT_CSV_FILENAME.split(".csv")[0]

    scraper = HHCScraper(
        headless=SCRAPE_HEADLESS,
        output_file_prefix=clean_prefix
    )

    try:
        # Ab scraper puri 17 categories scrape karega
        scraper.run(YOUR_REAL_CATEGORIES)
    except ValueError as e:
        print(f"\n❌ Configuration Error: {e}")
        print("   Please ensure you have updated the credentials in 'hhc_scraper.py'.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ A critical error occurred during scraping: {e}")
        sys.exit(1)
    finally:
        if 'scraper' in locals() and scraper.driver:
            scraper.driver_manager.quit_driver()
            print("\n✅ Scraping process completed (or terminated).")


if __name__ == "__main__":
    main()