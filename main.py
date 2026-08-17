
# # 📂 main.py

# import sys
# import subprocess

# # Custom Modules
# from hhc_scraper import HHCScraper

# # ================================================================
# # 🗂️ COMPLETE HHC CATEGORY LIST (All 17 Top-Level Categories)
# # ================================================================
# YOUR_REAL_CATEGORIES = [
#     # {'name': 'Home & Living', 'hhc_main_category_slug': 'home-living'},
#     # {'name': 'Electronics & Appliances', 'hhc_main_category_slug': 'electronics-appliances'},
#     # {'name': 'Health & Beauty', 'hhc_main_category_slug': 'health-beauty'},
#     # {'name': 'Islamic & Cultural', 'hhc_main_category_slug': 'islamic-cultural'},
#     # {'name': 'Tools & DIY', 'hhc_main_category_slug': 'tools-diy'},
#     # {'name': 'Automotive', 'hhc_main_category_slug': 'automotive'},
#     # {'name': 'Books & Stationery', 'hhc_main_category_slug': 'books-stationery'},
#     # {'name': 'Pets & Animals', 'hhc_main_category_slug': 'pets-animals'},
#     # {'name': 'Events & Gifting', 'hhc_main_category_slug': 'events-gifting'},
#     # {'name': 'Travel & Outdoor', 'hhc_main_category_slug': 'travel-outdoor'},
#     # {'name': 'Fashion & Apparel', 'hhc_main_category_slug': 'fashion-apparel'},
#     # {'name': 'Toys & Games', 'hhc_main_category_slug': 'toys-games'},
#     # {'name': 'Dolls & Action Figures', 'hhc_main_category_slug': 'dolls-action-figures'},
#     {'name': 'Groceries', 'hhc_main_category_slug': 'groceries'}
#     # {'name': 'Kids Accessories', 'hhc_main_category_slug': 'kids-accessories'},
#     # {'name': 'Chemicals & Raw Materials', 'hhc_main_category_slug': 'chemicals-raw-materials'},
#     # {'name': 'Packaging Material', 'hhc_main_category_slug': 'packaging-material'},
# ]

# SCRAPE_HEADLESS = True
# OUTPUT_CSV_FILENAME = "pocketvalue_hhc_final_products.csv"


# def cleanup_leftover_processes():
#     """
#     Pichle crashed/interrupted runs se bache huye 'chromedriver.exe'
#     processes ko script start hone se pehle saaf karta hai.
#     """
#     try:
#         result = subprocess.run(
#             ['taskkill', '/F', '/IM', 'chromedriver.exe'],
#             capture_output=True, text=True
#         )
#         if "SUCCESS" in result.stdout:
#             print("🧹 Cleaned up leftover chromedriver processes from a previous run.")
#     except Exception:
#         pass


# def main():
#     print("🚀 Starting PocketValue HHC Scraper...")
#     cleanup_leftover_processes()

#     try:
#         import selenium
#         import bs4
#         import webdriver_manager
#     except ImportError:
#         print("\n❌ Required Python libraries are not installed.")
#         print("   Please run: pip install selenium beautifulsoup4 webdriver-manager")
#         sys.exit(1)

#     clean_prefix = OUTPUT_CSV_FILENAME.split(".csv")[0]

#     # ✅ FIX: scraper = None pehle define karein taake finally block hamesha safe rahe
#     scraper = None

#     try:
#         # ✅ FIX: HHCScraper(...) ab try block ke ANDAR hai
#         # Agar constructor ke andar bhi Chrome khulne ke baad kuch fail ho,
#         # ab bhi finally block chalega aur Chrome band ho jayega.
#         scraper = HHCScraper(
#             headless=SCRAPE_HEADLESS,
#             output_file_prefix=clean_prefix
#         )
#         scraper.run(YOUR_REAL_CATEGORIES)

#     except ValueError as e:
#         print(f"\n❌ Configuration Error: {e}")
#         print("   Please ensure you have updated the credentials in 'hhc_scraper.py'.")
#         sys.exit(1)
#     except Exception as e:
#         print(f"\n❌ A critical error occurred during scraping: {e}")
#         sys.exit(1)
#     finally:
#         # ✅ FIX: 'driver_manager' ke through direct check, 'scraper.driver' pe depend nahi
#         if scraper is not None and getattr(scraper, 'driver_manager', None) is not None:
#             scraper.driver_manager.quit_driver()
#         print("\n✅ Scraping process completed (or terminated).")


# if __name__ == "__main__":
#     main()
# 📂 main.py
# Application Entry Point & Orchestration — HHC_SCRAPER Enterprise Edition
# Features: File-Based Active Categories, CLI Support, Cross-Platform Process Cleanup,
#           Fail-Safe Resource Management, and Centralized Logging Bootstrap.

import argparse
import platform
import subprocess
import sys
from typing import Dict, List

# Centralized Logging Bootstrap (Must be initialized first)
from logger_config import get_logger, setup_logging

setup_logging()
logger = get_logger(__name__)

# Custom Scraper Module
from hhc_scraper import HHCScraper

# ================================================================
# 🗂️ MASTER HHC CATALOG (Reference Catalog)
# ================================================================
ALL_HHC_CATEGORIES: List[Dict[str, str]] = [
    {"name": "Home & Living", "hhc_main_category_slug": "home-living"},
    {"name": "Electronics & Appliances", "hhc_main_category_slug": "electronics-appliances"},
    {"name": "Health & Beauty", "hhc_main_category_slug": "health-beauty"},
    {"name": "Islamic & Cultural", "hhc_main_category_slug": "islamic-cultural"},
    {"name": "Tools & DIY", "hhc_main_category_slug": "tools-diy"},
    {"name": "Automotive", "hhc_main_category_slug": "automotive"},
    {"name": "Books & Stationery", "hhc_main_category_slug": "books-stationery"},
    {"name": "Pets & Animals", "hhc_main_category_slug": "pets-animals"},
    {"name": "Events & Gifting", "hhc_main_category_slug": "events-gifting"},
    {"name": "Travel & Outdoor", "hhc_main_category_slug": "travel-outdoor"},
    {"name": "Fashion & Apparel", "hhc_main_category_slug": "fashion-apparel"},
    {"name": "Toys & Games", "hhc_main_category_slug": "toys-games"},
    {"name": "Dolls & Action Figures", "hhc_main_category_slug": "dolls-action-figures"},
    {"name": "Groceries", "hhc_main_category_slug": "groceries"},
    {"name": "Kids Accessories", "hhc_main_category_slug": "kids-accessories"},
    {"name": "Chemicals & Raw Materials", "hhc_main_category_slug": "chemicals-raw-materials"},
    {"name": "Packaging Material", "hhc_main_category_slug": "packaging-material"},
]

# ================================================================
# 🎯 ACTIVE CATEGORIES TO SCRAPE (Comment / Uncomment what you want)
# ================================================================
ACTIVE_CATEGORIES: List[Dict[str, str]] = [
    {"name": "Home & Living", "hhc_main_category_slug": "home-living"},
    # {"name": "Electronics & Appliances", "hhc_main_category_slug": "electronics-appliances"},
    # {"name": "Health & Beauty", "hhc_main_category_slug": "health-beauty"},
    # {"name": "Islamic & Cultural", "hhc_main_category_slug": "islamic-cultural"},
    # {"name": "Tools & DIY", "hhc_main_category_slug": "tools-diy"},
    # {"name": "Automotive", "hhc_main_category_slug": "automotive"},
    # {"name": "Books & Stationery", "hhc_main_category_slug": "books-stationery"},
    # {"name": "Pets & Animals", "hhc_main_category_slug": "pets-animals"},
    # {"name": "Events & Gifting", "hhc_main_category_slug": "events-gifting"},
    # {"name": "Travel & Outdoor", "hhc_main_category_slug": "travel-outdoor"},
    # {"name": "Fashion & Apparel", "hhc_main_category_slug": "fashion-apparel"},
    # {"name": "Toys & Games", "hhc_main_category_slug": "toys-games"},
    # {"name": "Dolls & Action Figures", "hhc_main_category_slug": "dolls-action-figures"},
    # {"name": "Groceries", "hhc_main_category_slug": "groceries"},
    # {"name": "Kids Accessories", "hhc_main_category_slug": "kids-accessories"},
    # {"name": "Chemicals & Raw Materials", "hhc_main_category_slug": "chemicals-raw-materials"},
    # {"name": "Packaging Material", "hhc_main_category_slug": "packaging-material"},
]

DEFAULT_OUTPUT_PREFIX = "pocketvalue_hhc_final_products"


# ================================================================
# 🧹 CROSS-PLATFORM PROCESS CLEANUP
# ================================================================
def cleanup_leftover_processes() -> None:
    """
    Terminates orphaned chromedriver instances from previous runs.
    Supports Windows, Linux, and macOS.
    """
    current_os = platform.system().lower()
    try:
        if current_os == "windows":
            subprocess.run(
                ["taskkill", "/F", "/IM", "chromedriver.exe", "/T"],
                capture_output=True,
                text=True,
                check=False,
            )
        elif current_os in ("linux", "darwin"):
            subprocess.run(
                ["pkill", "-f", "chromedriver"],
                capture_output=True,
                text=True,
                check=False,
            )
        logger.info("🧹 Cleaned up leftover ChromeDriver processes (%s).", current_os)
    except Exception as e:
        logger.debug("Process cleanup notice: %s", e)


# ================================================================
# ⚙️ CLI PARSER & CATEGORY RESOLVER
# ================================================================
def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="PocketValue HHC Dropshipping Enterprise Scraper Pipeline"
    )
    parser.add_argument(
        "-c",
        "--category",
        nargs="+",
        help="Category name(s) or slug(s) (e.g. -c Groceries 'Home & Living'). Overrides file list.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Scrape all 17 HHC categories sequentially.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Display all available HHC categories and exit.",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser in headless mode.",
    )
    parser.add_argument(
        "--prefix",
        type=str,
        default=DEFAULT_OUTPUT_PREFIX,
        help=f"Prefix for CSV output files (default: '{DEFAULT_OUTPUT_PREFIX}').",
    )
    return parser.parse_args()


def resolve_categories_to_run(args: argparse.Namespace) -> List[Dict[str, str]]:
    if args.list:
        print("\n📋 Available HHC Categories:")
        for idx, cat in enumerate(ALL_HHC_CATEGORIES, 1):
            print(f"  {idx:2d}. {cat['name']:<28} (Slug: {cat['hhc_main_category_slug']})")
        print()
        sys.exit(0)

    # 1. Flag --all
    if args.all:
        logger.info("🎯 CLI flag --all detected: Scraping ALL 17 Categories.")
        return ALL_HHC_CATEGORIES

    # 2. CLI category argument (-c / --category)
    if args.category:
        selected = []
        user_queries = [q.strip().lower() for q in args.category]

        for query in user_queries:
            matched = False
            for cat in ALL_HHC_CATEGORIES:
                if (
                    query == cat["name"].lower()
                    or query == cat["hhc_main_category_slug"].lower()
                    or query == cat["hhc_main_category_slug"].replace("-", " ")
                ):
                    selected.append(cat)
                    matched = True
                    break
            if not matched:
                logger.warning("⚠️ Unrecognized CLI category query: '%s'. Skipping.", query)

        if not selected:
            logger.error("❌ No matching categories found for CLI input. Use --list to view valid names.")
            sys.exit(1)

        return selected

    # 3. Default: Use ACTIVE_CATEGORIES list from this file
    if ACTIVE_CATEGORIES:
        logger.info(
            "📁 Using active categories configured in main.py (%d category selected).",
            len(ACTIVE_CATEGORIES),
        )
        return ACTIVE_CATEGORIES

    logger.error("❌ No active categories found in ACTIVE_CATEGORIES list! Please uncomment at least one category in main.py.")
    sys.exit(1)


# ================================================================
# 🚀 MAIN RUNNER
# ================================================================
def main() -> None:
    args = parse_arguments()
    target_categories = resolve_categories_to_run(args)

    logger.info("=" * 65)
    logger.info("🚀 Starting PocketValue HHC Scraper Engine")
    logger.info("   Headless Mode : %s", args.headless)
    logger.info("   Output Prefix : %s", args.prefix)
    logger.info("   Categories    : %s", ", ".join([c["name"] for c in target_categories]))
    logger.info("=" * 65)

    cleanup_leftover_processes()

    scraper: HHCScraper = None
    try:
        scraper = HHCScraper(
            # headless=args.headless,
            headless=True,
            output_file_prefix=args.prefix,
        )
        scraper.run(target_categories)

    except KeyboardInterrupt:
        logger.warning("\n⚠️ Process manually interrupted by user (CTRL+C). Checkpoint saved.")
    except EnvironmentError as e:
        logger.error("\n❌ Configuration / Auth Error: %s", e)
        sys.exit(1)
    except Exception as e:
        logger.exception("\n❌ Critical error occurred during the pipeline run: %s", e)
        sys.exit(1)
    finally:
        if scraper is not None and getattr(scraper, "driver_manager", None) is not None:
            scraper.driver_manager.quit_driver()
        logger.info("✅ Scraper run finished and browser closed cleanly.")


if __name__ == "__main__":
    main()