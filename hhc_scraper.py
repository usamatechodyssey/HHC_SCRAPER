
# # 📂 hhc_scraper.py
# # PocketValue HHC Scraper v3.0 - Enterprise Edition
# # Full implementation: Strict .env Auth, URL Deduplication, Checkpoint Resume,
# # Interactive API-Exhaustion Pause, Explicit Waits, and Enterprise Logging.

# import csv
# import itertools
# import json
# import os
# import random
# import re
# import time
# from typing import Dict, List, Optional, Set, Tuple

# from bs4 import BeautifulSoup
# from dotenv import load_dotenv
# from selenium.common.exceptions import (
#     NoSuchElementException,
#     StaleElementReferenceException,
#     TimeoutException,
#     WebDriverException,
# )
# from selenium.webdriver.common.by import By
# from selenium.webdriver.support import expected_conditions as EC
# from selenium.webdriver.support.ui import WebDriverWait

# # Custom Modules
# from chrome_driver_handler import WebDriverManager
# from config_loader import ConfigLoader
# from logger_config import get_logger
# import scraper_utils as utils

# logger = get_logger(__name__)
# load_dotenv()

# # ================================================================
# # 🖼️ MEDIA EXTRACTOR
# # ================================================================
# def extract_unique_media(driver) -> Tuple[List[str], List[str]]:
#     """Extracts unique high-resolution image URLs and MP4 video URLs from DOM."""
#     images: List[str] = []
#     videos: List[str] = []
#     try:
#         soup = BeautifulSoup(driver.page_source, "lxml")
#         img_elements = soup.select("div.product-main-1 .slick-slide:not(.slick-cloned) img")
#         for img in img_elements:
#             src = img.get("src")
#             if src:
#                 images.append(utils.get_high_res_image(src))

#         # Deduplicate while preserving order
#         images = list(dict.fromkeys([img for img in images if img]))

#         vid_elements = soup.select("div.slider-image video, video[src]")
#         for vid in vid_elements:
#             src = vid.get("src")
#             if src and src.endswith(".mp4"):
#                 videos.append(src)

#         videos = list(dict.fromkeys(videos))
#     except Exception as e:
#         logger.warning("⚠️ Failed to extract media components: %s", e)

#     return images, videos


# # ================================================================
# # 🕷️ MAIN SCRAPER ENGINE
# # ================================================================
# class HHCScraper:
#     def __init__(
#         self,
#         headless: bool = False,
#         site_name: str = "hhc",
#         output_file_prefix: str = "pocketvalue_hhc_final_products",
#     ):
#         self.config_loader = ConfigLoader()
#         self.site_config = self.config_loader.get_site_config(site_name)
#         self.driver_manager = WebDriverManager(headless=headless)
#         self.driver = self.driver_manager.get_driver()
#         self.wait = WebDriverWait(self.driver, 20)
#         self.short_wait = WebDriverWait(self.driver, 5)
#         self.output_file_prefix = output_file_prefix

#         # Composite deduplication sets
#         self.processed_urls: Set[str] = set()
#         self.processed_titles: Set[str] = set()

#         # CSV Schema
#         self.csv_headers = [
#             "title", "slug", "videoUrl", "description", "brand", "categories",
#             "specifications", "shippingAndReturns", "rating", "isBestSeller",
#             "isNewArrival", "isFeatured", "isOnDeal", "variant_name", "variant_sku",
#             "variant_price", "variant_salePrice", "variant_stock", "variant_inStock",
#             "variant_images", "variant_weight", "variant_height", "variant_width",
#             "variant_depth", "attribute1_name", "attribute1_value", "attribute2_name",
#             "attribute2_value", "attribute3_name", "attribute3_value",
#             "confidence_score", "needs_review",
#         ]

#         self.category_filename = "pocketvalue_import_categories.csv"
#         self.category_headers = ["name", "slug", "parent_slug", "image_url"]
#         self.written_categories: Set[str] = set()

#         self._init_category_csv()
#         logger.info("🕷️ [HHCScraper] Engine initialized for site target: '%s'", site_name)

#     # ----------------------------------------------------------------
#     # 📂 TAXONOMY CSV HIERARCHY MANAGER
#     # ----------------------------------------------------------------
#     def _init_category_csv(self) -> None:
#         """Loads existing categories to prevent writing duplicate taxonomy rows."""
#         if os.path.isfile(self.category_filename):
#             try:
#                 with open(self.category_filename, mode="r", encoding="utf-8") as f:
#                     reader = csv.DictReader(f)
#                     for row in reader:
#                         if row.get("slug"):
#                             self.written_categories.add(row["slug"])
#             except Exception as e:
#                 logger.warning("⚠️ Failed to load existing category CSV: %s", e)
#         else:
#             with open(self.category_filename, mode="w", newline="", encoding="utf-8") as f:
#                 writer = csv.writer(f)
#                 writer.writerow(self.category_headers)

#     def _write_category_to_csv(self, name: str, slug: str, parent_slug: str = "") -> None:
#         """Appends unique category to import categories file."""
#         if not slug or slug in self.written_categories:
#             return

#         try:
#             with open(self.category_filename, mode="a", newline="", encoding="utf-8") as f:
#                 writer = csv.writer(f)
#                 writer.writerow([name, slug, parent_slug, ""])
#             self.written_categories.add(slug)
#             logger.info(
#                 "📁 [Taxonomy CSV] Saved: '%s' (Slug: %s | Parent: %s)",
#                 name,
#                 slug,
#                 parent_slug,
#             )
#         except Exception as e:
#             logger.exception("⚠️ Failed to write category row: %s", e)

#     # ----------------------------------------------------------------
#     # 💾 CHECKPOINT MANAGEMENT (Crash & Pause Recovery)
#     # ----------------------------------------------------------------
#     def _get_checkpoint_path(self, clean_cat_name: str) -> str:
#         checkpoint_dir = os.path.join(os.getcwd(), "logs", "checkpoints")
#         os.makedirs(checkpoint_dir, exist_ok=True)
#         return os.path.join(checkpoint_dir, f"checkpoint_{clean_cat_name}.json")

#     def _load_checkpoint(self, clean_cat_name: str) -> Optional[Dict]:
#         path = self._get_checkpoint_path(clean_cat_name)
#         if os.path.isfile(path):
#             try:
#                 with open(path, "r", encoding="utf-8") as f:
#                     data = json.load(f)
#                 logger.info(
#                     "💾 [Checkpoint] Found saved progress for '%s' (Processed: %d / %d)",
#                     clean_cat_name,
#                     data.get("current_index", 0),
#                     len(data.get("links", [])),
#                 )
#                 return data
#             except Exception as e:
#                 logger.warning("⚠️ Could not read checkpoint file: %s", e)
#         return None

#     def _save_checkpoint(self, clean_cat_name: str, links: List[str], current_index: int) -> None:
#         path = self._get_checkpoint_path(clean_cat_name)
#         try:
#             with open(path, "w", encoding="utf-8") as f:
#                 json.dump(
#                     {
#                         "category": clean_cat_name,
#                         "links": links,
#                         "current_index": current_index,
#                         "timestamp": time.time(),
#                     },
#                     f,
#                     indent=2,
#                 )
#         except Exception as e:
#             logger.warning("⚠️ Failed to write checkpoint: %s", e)

#     def _clear_checkpoint(self, clean_cat_name: str) -> None:
#         path = self._get_checkpoint_path(clean_cat_name)
#         if os.path.isfile(path):
#             try:
#                 os.remove(path)
#                 logger.info("🧹 [Checkpoint] Removed completed checkpoint for '%s'", clean_cat_name)
#             except Exception as e:
#                 logger.warning("⚠️ Failed to delete checkpoint file: %s", e)

#     # ----------------------------------------------------------------
#     # 📖 DEDUPLICATION & RESUME
#     # ----------------------------------------------------------------
#     def _load_existing_records(self, main_filename: str, review_filename: Optional[str] = None) -> None:
#         """Builds deduplication sets from existing Main and Review CSVs."""
#         self.processed_urls.clear()
#         self.processed_titles.clear()

#         files_to_read = [main_filename]
#         if review_filename and os.path.isfile(review_filename):
#             files_to_read.append(review_filename)

#         total_loaded = 0
#         for filename in files_to_read:
#             if not os.path.isfile(filename):
#                 continue
#             try:
#                 with open(filename, mode="r", encoding="utf-8") as f:
#                     reader = csv.DictReader(f)
#                     for row in reader:
#                         title = row.get("title")
#                         slug = row.get("slug")
#                         if title:
#                             self.processed_titles.add(title.strip().lower())
#                         if slug:
#                             self.processed_urls.add(slug.strip().lower())
#                         total_loaded += 1
#             except Exception as e:
#                 logger.warning("⚠️ Could not read history from '%s': %s", filename, e)

#         logger.info("✅ [Resume Ready] Loaded %d existing items for deduplication.", total_loaded)

#     # ----------------------------------------------------------------
#     # 🖱️ UI HELPERS
#     # ----------------------------------------------------------------
#     def _highlight_and_scroll(self, element, color: str = "red", scroll: bool = True) -> None:
#         try:
#             if scroll:
#                 self.driver.execute_script(
#                     "arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});",
#                     element,
#                 )
#                 time.sleep(0.2)
#             self.driver.execute_script(
#                 f"arguments[0].style.border='3px solid {color}'; arguments[0].style.boxShadow='0px 0px 8px {color}';",
#                 element,
#             )
#         except Exception:
#             pass

#     def _handle_cookie_consent(self) -> None:
#         try:
#             cookie_btn = self.short_wait.until(
#                 EC.element_to_be_clickable((By.CSS_SELECTOR, "button.ok-button"))
#             )
#             cookie_btn.click()
#             logger.info("   -> Dismissed cookie consent banner.")
#         except TimeoutException:
#             pass
#         except Exception as e:
#             logger.debug("Cookie banner check: %s", e)

#     # ----------------------------------------------------------------
#     # 🔐 AUTHENTICATION ENGINE (Strict .env — Zero Hardcoding)
#     # ----------------------------------------------------------------
#     def _login(self) -> None:
#         email_val = os.getenv("HHC_EMAIL")
#         password_val = os.getenv("HHC_PASSWORD")

#         if not email_val or not password_val:
#             error_msg = (
#                 "CRITICAL: 'HHC_EMAIL' and/or 'HHC_PASSWORD' are missing in your .env file. "
#                 "Please configure valid credentials in .env before starting the scraper."
#             )
#             logger.error("❌ %s", error_msg)
#             raise EnvironmentError(error_msg)

#         login_url = self.site_config["base_url"] + self.site_config["login"]["url"]
#         logger.info("🔐 Navigating to login URL: %s", login_url)
#         self.driver.get(login_url)

#         try:
#             original_window = self.driver.current_window_handle
#             self._handle_cookie_consent()

#             continue_btn = self.wait.until(
#                 EC.element_to_be_clickable((By.CSS_SELECTOR, "div.log-in-box button"))
#             )
#             self.driver.execute_script("arguments[0].click();", continue_btn)
#             logger.info("   -> Clicked 'Continue with HHC'. Switching to authentication popup...")

#             self.wait.until(lambda d: len(d.window_handles) > 1)
#             for handle in self.driver.window_handles:
#                 if handle != original_window:
#                     self.driver.switch_to.window(handle)
#                     break

#             # 1. Email Step
#             email_selector = self.site_config["login"].get("email_selector", "input#email")
#             email_field = self.wait.until(
#                 EC.visibility_of_element_located((By.CSS_SELECTOR, email_selector))
#             )
#             email_field.clear()
#             email_field.send_keys(email_val)

#             try:
#                 next_btn = self.driver.find_element(By.CSS_SELECTOR, "form button[type='submit']")
#             except NoSuchElementException:
#                 next_btn = self.driver.find_element(
#                     By.CSS_SELECTOR,
#                     self.site_config["login"].get("submit_button_selector", "button[type='submit']"),
#                 )
#             self.driver.execute_script("arguments[0].click();", next_btn)
#             logger.info("   -> Email submitted. Awaiting password field...")

#             # 2. Password Step
#             password_selector = self.site_config["login"].get("password_selector", "input#password")
#             password_field = self.wait.until(
#                 EC.visibility_of_element_located((By.CSS_SELECTOR, password_selector))
#             )
#             password_field.clear()
#             password_field.send_keys(password_val)

#             try:
#                 signin_btn = self.driver.find_element(By.CSS_SELECTOR, "div.mt-6 button[type='submit']")
#             except NoSuchElementException:
#                 signin_btn = self.driver.find_element(
#                     By.CSS_SELECTOR,
#                     self.site_config["login"].get("submit_button_selector", "button[type='submit']"),
#                 )
#             self.driver.execute_script("arguments[0].click();", signin_btn)
#             logger.info("   -> Credentials submitted. Waiting for redirect...")

#             # 3. Explicit wait for redirection back to original window
#             self.wait.until(lambda d: len(d.window_handles) == 1)
#             self.driver.switch_to.window(original_window)

#             # Explicit wait for dashboard URL & verified element
#             self.wait.until(EC.url_contains("dashboard"))
#             logger.info("✅ Login Successful. Authenticated and pinned to dashboard.")

#         except TimeoutException as e:
#             logger.exception("❌ Authentication timeout: Failed to reach dashboard within 20s.")
#             raise TimeoutException("Login failed due to timeout.") from e
#         except WebDriverException as e:
#             logger.exception("❌ WebDriver exception encountered during login: %s", e)
#             raise

#     # ----------------------------------------------------------------
#     # 📄 CATEGORY PAGINATION & LINK CRAWLER
#     # ----------------------------------------------------------------
#     def _get_product_links_from_category(self, category_info: Dict[str, str]) -> List[str]:
#         cat_name = category_info["name"]
#         main_cat_slug = category_info.get("hhc_main_category_slug", "")
#         sub_cat_slug = category_info.get("hhc_sub_category_slug")

#         product_card_selector = self.site_config["category_pages"]["product_card_selector"]
#         product_link_selector = self.site_config["category_pages"]["product_link_in_card_selector"]
#         all_product_links: List[str] = []
#         seen_links: Set[str] = set()

#         if sub_cat_slug:
#             base_url = f"{self.site_config['base_url']}/en/collections?category={main_cat_slug}&&subcategory={sub_cat_slug}"
#         else:
#             base_url = f"{self.site_config['base_url']}/en/collections?category={main_cat_slug}"

#         logger.info("🚀 Starting Category Crawl: %s (URL: %s)", cat_name, base_url)
#         self.driver.get(base_url)
#         self._handle_cookie_consent()

#         current_page = 1
#         last_link_count = 0

#         while True:
#             try:
#                 self.wait.until(
#                     EC.visibility_of_all_elements_located((By.CSS_SELECTOR, product_card_selector))
#                 )
#                 self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
#                 time.sleep(1.0)

#                 try:
#                     pagination_nav = self.short_wait.until(
#                         EC.visibility_of_element_located((By.CSS_SELECTOR, "nav.custome-pagination"))
#                     )
#                     p_items = pagination_nav.find_elements(By.CSS_SELECTOR, "li.page-item")
#                     total_pages = p_items[-2].text.strip() if len(p_items) > 1 else "1"
#                 except TimeoutException:
#                     total_pages = "1"

#                 soup = BeautifulSoup(self.driver.page_source, "lxml")
#                 cards = soup.select(product_card_selector)

#                 for card in cards:
#                     link = card.select_one(product_link_selector)
#                     if link and link.get("href"):
#                         full_url = self.site_config["base_url"] + link["href"]
#                         if full_url not in seen_links:
#                             seen_links.add(full_url)
#                             all_product_links.append(full_url)

#                 current_total = len(all_product_links)
#                 if current_total == last_link_count and current_page > 1:
#                     logger.info("  📄 No new links found on page %d. Ending pagination.", current_page)
#                     break

#                 last_link_count = current_total
#                 pages_left = int(total_pages) - current_page if total_pages.isdigit() else 0
#                 logger.info(
#                     "  📄 [Category: %s] Page %d/%s | Links Collected: %d | Remaining Pages: %d",
#                     cat_name,
#                     current_page,
#                     total_pages,
#                     current_total,
#                     max(0, pages_left),
#                 )

#                 try:
#                     next_li = self.driver.find_element(
#                         By.CSS_SELECTOR, "nav.custome-pagination ul.pagination li:last-child"
#                     )
#                     if "disabled" in next_li.get_attribute("class"):
#                         logger.info("  ✅ Reached the last pagination page.")
#                         break

#                     next_btn = self.wait.until(
#                         EC.element_to_be_clickable(next_li.find_element(By.TAG_NAME, "a"))
#                     )
#                     self.driver.execute_script("arguments[0].click();", next_btn)
#                     current_page += 1
#                 except (NoSuchElementException, StaleElementReferenceException, TimeoutException):
#                     logger.info("  ✅ Pagination Next button not available. Completed crawl.")
#                     break

#             except TimeoutException:
#                 logger.warning("  ❌ Timeout loading category page %d for '%s'", current_page, cat_name)
#                 break
#             except Exception as e:
#                 logger.exception("  ❌ Error while paginating category '%s': %s", cat_name, e)
#                 break

#         return all_product_links

#     # ----------------------------------------------------------------
#     # 🧠 CLASSIFICATION WITH INTERACTIVE EXHAUSTION PAUSE
#     # ----------------------------------------------------------------
#     def _classify_with_exhaustion_pause(
#         self, title: str, description: str, fallback_slug: str, cat_name: str
#     ) -> Tuple[str, str, str, str, float, bool]:
#         """
#         Invokes the AI classifier. If all keys are exhausted, pauses execution
#         interactively without corrupting CSVs with bad fallbacks. Resumes on [Enter].
#         """
#         while True:
#             (
#                 grandchild_name,
#                 grandchild_slug,
#                 parent_slug,
#                 child_slug,
#                 confidence_score,
#                 needs_review,
#             ) = utils.resolve_grandchild_category_ai(
#                 product_title=title,
#                 description=description,
#                 fallback_hhc_slug=fallback_slug,
#                 current_category=cat_name,
#             )

#             # Check if all keys became exhausted during the classification attempt
#             if utils.are_all_keys_exhausted():
#                 print("\n" + "=" * 70)
#                 print("⚠️  [SCRAPER PAUSED] All AI API keys (Gemini / Groq / OpenAI) are exhausted.")
#                 print("   Action required:")
#                 print("   1. Add new API keys to your '.env' file, OR")
#                 print("   2. Wait for provider rate-limit cooldown (e.g., 60 seconds).")
#                 print("   3. Press [ENTER] in this terminal to reload keys and resume.")
#                 print("=" * 70 + "\n")
#                 logger.warning("⚠️ [PAUSE] Scraper paused on item '%s' due to API exhaustion.", title[:30])

#                 try:
#                     input("👉 Press [ENTER] to reload .env and resume scraping...")
#                 except (KeyboardInterrupt, EOFError):
#                     logger.info("User requested termination during pause.")
#                     raise

#                 new_count = utils.reload_api_keys()
#                 logger.info("🔄 [Resuming] Reloaded %d API keys from .env. Retrying classification...", new_count)
#                 continue

#             return (
#                 grandchild_name,
#                 grandchild_slug,
#                 parent_slug,
#                 child_slug,
#                 confidence_score,
#                 needs_review,
#             )

#     # ----------------------------------------------------------------
#     # 🔍 PRODUCT DETAIL SCRAPER
#     # ----------------------------------------------------------------
#     def _scrape_product_detail(
#         self, product_url: str, category_info: Dict[str, str]
#     ) -> Tuple[Optional[Dict], List[Dict]]:
#         max_retries = 2
#         cat_name = category_info["name"]
#         main_cat_slug = category_info.get("hhc_main_category_slug", "groceries")

#         for retry in range(max_retries):
#             try:
#                 self.driver.get(product_url)
#                 title_el = self.wait.until(
#                     EC.visibility_of_element_located((By.CSS_SELECTOR, "h2.name"))
#                 )

#                 raw_title = title_el.text.strip()
#                 clean_title = utils.clean_product_title(raw_title)
#                 prod_slug = utils.create_slug(clean_title)

#                 # Deduplication Check (Title & Slug)
#                 if (
#                     clean_title.lower() in self.processed_titles
#                     or prod_slug.lower() in self.processed_urls
#                 ):
#                     logger.info("    ⏩ Skipped (Already Processed): %s", clean_title[:40])
#                     return None, []

#                 parent_data: Dict = {
#                     "title": clean_title,
#                     "slug": prod_slug,
#                 }
#                 self._highlight_and_scroll(title_el, color="red")

#                 # Brand Extraction
#                 try:
#                     brand_el = self.driver.find_element(
#                         By.CSS_SELECTOR, "div.right-sidebar-box div.vendor-name h5"
#                     )
#                     self._highlight_and_scroll(brand_el, color="orange")
#                     parent_data["brand"] = brand_el.text.strip()
#                 except NoSuchElementException:
#                     parent_data["brand"] = "Generic"

#                 # Description & Specifications
#                 try:
#                     desc_el = self.wait.until(
#                         EC.visibility_of_element_located((By.CSS_SELECTOR, "div.tab-pane.show.active"))
#                     )
#                     self._highlight_and_scroll(desc_el, color="yellow", scroll=True)
#                     desc_html = desc_el.get_attribute("innerHTML")
#                     parent_data["description"] = BeautifulSoup(desc_html, "lxml").get_text(
#                         separator=" ", strip=True
#                     )
#                     parent_data["specifications"] = utils.generate_specifications(clean_title, desc_html)
#                 except TimeoutException:
#                     parent_data["description"] = f"High quality {clean_title}."
#                     parent_data["specifications"] = "High Quality | Durable Build | Best Value"

#                 # AI Taxonomy Categorization (with interactive pause handling)
#                 (
#                     grandchild_name,
#                     grandchild_slug,
#                     parent_slug,
#                     child_slug,
#                     confidence_score,
#                     needs_review,
#                 ) = self._classify_with_exhaustion_pause(
#                     title=clean_title,
#                     description=parent_data["description"],
#                     fallback_slug=main_cat_slug,
#                     cat_name=cat_name,
#                 )

#                 parent_data["confidence_score"] = confidence_score
#                 parent_data["needs_review"] = "TRUE" if needs_review else "FALSE"
#                 parent_data["categories"] = grandchild_slug

#                 # Append Taxonomy Node to Categories CSV
#                 if confidence_score > 0.0:
#                     parent_display = parent_slug.replace("-", " ").title()
#                     child_display = child_slug.replace("-", " ").title()
#                     self._write_category_to_csv(name=parent_display, slug=parent_slug, parent_slug="")
#                     self._write_category_to_csv(name=child_display, slug=child_slug, parent_slug=parent_slug)
#                     self._write_category_to_csv(name=grandchild_name, slug=grandchild_slug, parent_slug=child_slug)

#                 # Media Extraction
#                 images, videos = extract_unique_media(self.driver)
#                 all_images_str = ",".join(images)
#                 parent_data["videoUrl"] = ",".join(videos)

#                 # Enterprise Standards: Rating is float 4.2-4.9, all promotional flags default FALSE
#                 parent_data.update(
#                     {
#                         "rating": round(random.uniform(4.2, 4.9), 1),
#                         "isNewArrival": "FALSE",
#                         "isBestSeller": "FALSE",
#                         "isFeatured": "FALSE",
#                         "isOnDeal": "FALSE",
#                         "shippingAndReturns": "Standard delivery in 3-5 business days. 7-day easy return policy.",
#                     }
#                 )

#                 # ------------------------------------------------------------
#                 # VARIANT MATRIX EXTRACTION
#                 # ------------------------------------------------------------
#                 variants_to_write: List[Dict] = []
#                 v_containers = self.driver.find_elements(By.CSS_SELECTOR, "div.product-package")
#                 valid_groups = []
#                 group_meta = []

#                 for container in v_containers:
#                     try:
#                         vt_el = container.find_element(By.CSS_SELECTOR, "div.product-title h4")
#                         btns = container.find_elements(By.CSS_SELECTOR, "ul.select-package li button")
#                         if btns:
#                             valid_groups.append(btns)
#                             group_meta.append(
#                                 {
#                                     "name": vt_el.text.strip().split(":")[0].strip().title(),
#                                     "title_el": vt_el,
#                                 }
#                             )
#                     except NoSuchElementException:
#                         continue

#                 # Single Product (No button variants)
#                 if not valid_groups:
#                     v_d: Dict = {}
#                     p_el = self.wait.until(
#                         EC.visibility_of_element_located((By.CSS_SELECTOR, "h3.theme-color.price"))
#                     )
#                     self._highlight_and_scroll(p_el, color="purple")
#                     hhc_price = utils.clean_price_string(p_el.text)

#                     v_d["variant_salePrice"] = hhc_price
#                     v_d["variant_price"] = hhc_price

#                     try:
#                         info_box = self.driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
#                         self._highlight_and_scroll(info_box, color="magenta", scroll=False)
#                         stock_text = info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text
#                         stock_match = re.search(r"\d+", stock_text)
#                         v_d["variant_stock"] = stock_match.group(0) if stock_match else "0"
#                     except NoSuchElementException:
#                         v_d["variant_stock"] = "0"

#                     stock_int = int(v_d.get("variant_stock", 0))
#                     v_d.update(
#                         {
#                             "variant_inStock": "TRUE" if stock_int > 0 else "FALSE",
#                             "variant_name": "Standard",
#                             "variant_sku": f"PV-HHC-{parent_data['slug'][:10].upper()}-STD",
#                             "variant_images": all_images_str,
#                             "variant_weight": "",
#                             "variant_height": "",
#                             "variant_width": "",
#                             "variant_depth": "",
#                             "attribute1_name": "",
#                             "attribute1_value": "",
#                             "attribute2_name": "",
#                             "attribute2_value": "",
#                             "attribute3_name": "",
#                             "attribute3_value": "",
#                         }
#                     )
#                     variants_to_write.append(v_d)

#                 # Multi-Variant Matrix (Cartesian Product)
#                 else:
#                     combinations = list(itertools.product(*valid_groups))
#                     is_first = True

#                     for combo in combinations:
#                         v_d, attrs = {}, []
#                         for i, btn in enumerate(combo):
#                             self.driver.execute_script("arguments[0].click();", btn)
#                             self._highlight_and_scroll(btn, color="magenta", scroll=False)
#                             attr_val = self._determine_variant_value(btn, group_meta[i]["title_el"])
#                             attrs.append((group_meta[i]["name"], attr_val))

#                         time.sleep(0.4)
#                         p_el = self.wait.until(
#                             EC.visibility_of_element_located((By.CSS_SELECTOR, "h3.theme-color.price"))
#                         )
#                         self._highlight_and_scroll(p_el, color="purple", scroll=False)
#                         hhc_p = utils.clean_price_string(p_el.text)

#                         v_d["variant_salePrice"] = hhc_p
#                         v_d["variant_price"] = hhc_p

#                         try:
#                             info_box = self.driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
#                             self._highlight_and_scroll(info_box, color="magenta", scroll=False)
#                             stock_text = info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text
#                             stock_match = re.search(r"\d+", stock_text)
#                             v_d["variant_stock"] = stock_match.group(0) if stock_match else "0"
#                         except NoSuchElementException:
#                             v_d["variant_stock"] = "0"

#                         try:
#                             active_img_el = self.driver.find_element(
#                                 By.CSS_SELECTOR, "div.product-main-1 .slick-current img"
#                             )
#                             active_img_url = utils.get_high_res_image(active_img_el.get_attribute("src"))
#                         except Exception:
#                             active_img_url = images[0] if images else ""

#                         vn = " / ".join([v for _, v in attrs])
#                         stock_int = int(v_d.get("variant_stock", 0))

#                         v_d.update(
#                             {
#                                 "variant_inStock": "TRUE" if stock_int > 0 else "FALSE",
#                                 "variant_name": vn,
#                                 "variant_sku": f"PV-HHC-{parent_data['slug'][:8].upper()}-{utils.create_slug(vn)[:15].upper()}",
#                                 "variant_images": all_images_str if is_first else active_img_url,
#                                 "variant_weight": "",
#                                 "variant_height": "",
#                                 "variant_width": "",
#                                 "variant_depth": "",
#                                 "attribute1_name": "",
#                                 "attribute1_value": "",
#                                 "attribute2_name": "",
#                                 "attribute2_value": "",
#                                 "attribute3_name": "",
#                                 "attribute3_value": "",
#                             }
#                         )

#                         for idx, (n, v) in enumerate(attrs[:3]):
#                             v_d[f"attribute{idx+1}_name"] = n
#                             v_d[f"attribute{idx+1}_value"] = v

#                         variants_to_write.append(v_d)
#                         is_first = False

#                 self.processed_titles.add(clean_title.lower())
#                 self.processed_urls.add(prod_slug.lower())
#                 return parent_data, variants_to_write

#             except TimeoutException:
#                 logger.warning(
#                     "    ❌ Timeout on attempt %d for URL: %s", retry + 1, product_url
#                 )
#                 if retry == max_retries - 1:
#                     return None, []
#                 time.sleep(2)
#             except Exception as e:
#                 logger.exception("    ❌ Critical error scraping product '%s': %s", product_url, e)
#                 return None, []

#         return None, []

#     def _determine_variant_value(self, button, header_element) -> str:
#         """Determines clean attribute value from DOM button attributes."""
#         val = button.text.strip()
#         if val:
#             return val
#         val = button.get_attribute("title")
#         if val:
#             return val.strip()
#         btn_id = button.get_attribute("id")
#         if btn_id:
#             return (
#                 btn_id.replace("color-", "")
#                 .replace("size-", "")
#                 .replace("-", " ")
#                 .title()
#             )
#         header_text = header_element.text.strip()
#         if ":" in header_text:
#             return header_text.split(":", 1)[1].strip()
#         return "Standard"

#     # ----------------------------------------------------------------
#     # 🚀 MAIN RUNNER (With Checkpoint Recovery)
#     # ----------------------------------------------------------------
#     def run(self, categories_to_scrape: List[Dict[str, str]]) -> None:
#         try:
#             self._login()

#             for cat_info in categories_to_scrape:
#                 clean_name = re.sub(r"[^a-zA-Z0-9\s]", "", cat_info["name"]).replace(" ", "_")
#                 main_filename = f"{self.output_file_prefix}{clean_name}.csv"
#                 review_filename = f"{self.output_file_prefix}{clean_name}_review.csv"

#                 self._load_existing_records(main_filename, review_filename)

#                 main_exists = os.path.isfile(main_filename) and os.path.getsize(main_filename) > 0
#                 review_exists = os.path.isfile(review_filename) and os.path.getsize(review_filename) > 0

#                 logger.info(
#                     "\n--- 📝 Category Output: Main='%s' | Review='%s' ---",
#                     main_filename,
#                     review_filename,
#                 )

#                 # Checkpoint inspection
#                 checkpoint = self._load_checkpoint(clean_name)
#                 if checkpoint and checkpoint.get("links"):
#                     links = checkpoint["links"]
#                     start_index = checkpoint.get("current_index", 0)
#                     logger.info("🔁 [Resume] Restored %d links from checkpoint. Resuming from item #%d", len(links), start_index + 1)
#                 else:
#                     links = self._get_product_links_from_category(cat_info)
#                     start_index = 0
#                     if not links:
#                         logger.warning("🤷 No product links found for '%s'. Skipping category.", cat_info["name"])
#                         continue
#                     self._save_checkpoint(clean_name, links, 0)

#                 total_links = len(links)
#                 logger.info("📦 Processing %d total links for '%s'...", total_links, cat_info["name"])

#                 with open(main_filename, mode="a" if main_exists else "w", newline="", encoding="utf-8") as main_csv, \
#                      open(review_filename, mode="a" if review_exists else "w", newline="", encoding="utf-8") as review_csv:

#                     main_writer = csv.DictWriter(main_csv, fieldnames=self.csv_headers)
#                     review_writer = csv.DictWriter(review_csv, fieldnames=self.csv_headers)

#                     if not main_exists:
#                         main_writer.writeheader()
#                     if not review_exists:
#                         review_writer.writeheader()

#                     new_scraped = 0
#                     duplicates_skipped = 0

#                     for idx in range(start_index, total_links):
#                         link = links[idx]
#                         p, vs = self._scrape_product_detail(link, cat_info)

#                         # Update checkpoint after each product attempt
#                         self._save_checkpoint(clean_name, links, idx + 1)

#                         if p is None:
#                             if not vs:
#                                 duplicates_skipped += 1
#                             continue

#                         new_scraped += 1
#                         first_row = p.copy()
#                         if vs:
#                             first_row.update(vs[0])

#                         target_writer = review_writer if p.get("needs_review") == "TRUE" else main_writer
#                         target_writer.writerow(first_row)

#                         for v in vs[1:]:
#                             target_writer.writerow(v)

#                         main_csv.flush()
#                         review_csv.flush()

#                         logger.info(
#                             "  [%d/%d] [Scraped: %d | Skipped: %d] Processed: %s",
#                             idx + 1,
#                             total_links,
#                             new_scraped,
#                             duplicates_skipped,
#                             link,
#                         )

#                 # Category finished cleanly -> remove checkpoint
#                 self._clear_checkpoint(clean_name)
#                 logger.info("🎉 Completed category: '%s' (Total New Scraped: %d)", cat_info["name"], new_scraped)

#             logger.info("\n🎉 All requested categories successfully scraped.")

#         except KeyboardInterrupt:
#             logger.warning("\n⚠️ Scraping paused by user (KeyboardInterrupt). Checkpoints intact.")
#         except Exception as e:
#             logger.exception("❌ Critical error in scraper run execution: %s", e)
#             raise
#         finally:
#             if self.driver_manager:
#                 self.driver_manager.quit_driver()
#                 logger.info("🛑 ChromeDriver process cleanly terminated.")


# # ================================================================
# # 🧪 LOCAL CLI TESTING
# # ================================================================
# if __name__ == "__main__":
#     test_categories = [
#         {"name": "Groceries", "hhc_main_category_slug": "groceries"}
#     ]
#     HHCScraper(headless=False).run(test_categories)
# 📂 hhc_scraper.py
# PocketValue HHC Scraper v3.5 - Enterprise Edition
# Upgrades: Full 77-Pages Pagination, AJAX Staleness Sync, Missing Pages Extender,
#           Pure URL-Based Deduplication (External Log Tracking - CSV Unaltered),
#           Strict .env Auth, Interactive API-Pause, and Resilient Checkpointing.

import csv
import itertools
import json
import os
import random
import re
import time
from typing import Dict, List, Optional, Set, Tuple

from bs4 import BeautifulSoup
from dotenv import load_dotenv
from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# Custom Modules
from chrome_driver_handler import WebDriverManager
from config_loader import ConfigLoader
from logger_config import get_logger
import scraper_utils as utils

logger = get_logger(__name__)
load_dotenv()

# ================================================================
# 🖼️ MEDIA EXTRACTOR
# ================================================================
def extract_unique_media(driver) -> Tuple[List[str], List[str]]:
    """Extracts unique high-resolution image URLs and MP4 video URLs from DOM."""
    images: List[str] = []
    videos: List[str] = []
    try:
        soup = BeautifulSoup(driver.page_source, "lxml")
        img_elements = soup.select("div.product-main-1 .slick-slide:not(.slick-cloned) img")
        for img in img_elements:
            src = img.get("src")
            if src:
                images.append(utils.get_high_res_image(src))

        # Deduplicate while preserving order
        images = list(dict.fromkeys([img for img in images if img]))

        vid_elements = soup.select("div.slider-image video, video[src]")
        for vid in vid_elements:
            src = vid.get("src")
            if src and src.endswith(".mp4"):
                videos.append(src)

        videos = list(dict.fromkeys(videos))
    except Exception as e:
        logger.warning("⚠️ Failed to extract media components: %s", e)

    return images, videos


# ================================================================
# 🕷️ MAIN SCRAPER ENGINE
# ================================================================
class HHCScraper:
    def __init__(
        self,
        headless: bool = False,
        site_name: str = "hhc",
        output_file_prefix: str = "pocketvalue_hhc_final_products",
    ):
        self.config_loader = ConfigLoader()
        self.site_config = self.config_loader.get_site_config(site_name)
        self.driver_manager = WebDriverManager(headless=headless)
        self.driver = self.driver_manager.get_driver()
        self.wait = WebDriverWait(self.driver, 20)
        self.short_wait = WebDriverWait(self.driver, 5)
        self.output_file_prefix = output_file_prefix

        # In-memory deduplication set (Populated from dedicated log tracking file)
        self.processed_urls: Set[str] = set()

        # CSV Schema (Unaltered, strict enterprise schema)
        self.csv_headers = [
            "title", "slug", "videoUrl", "description", "brand", "categories",
            "specifications", "shippingAndReturns", "rating", "isBestSeller",
            "isNewArrival", "isFeatured", "isOnDeal", "variant_name", "variant_sku",
            "variant_price", "variant_salePrice", "variant_stock", "variant_inStock",
            "variant_images", "variant_weight", "variant_height", "variant_width",
            "variant_depth", "attribute1_name", "attribute1_value", "attribute2_name",
            "attribute2_value", "attribute3_name", "attribute3_value",
            "confidence_score", "needs_review",
        ]

        self.category_filename = "pocketvalue_import_categories.csv"
        self.category_headers = ["name", "slug", "parent_slug", "image_url"]
        self.written_categories: Set[str] = set()

        self._init_category_csv()
        logger.info("🕷️ [HHCScraper] Engine initialized for site target: '%s'", site_name)

    # ----------------------------------------------------------------
    # 📂 TAXONOMY CSV HIERARCHY MANAGER
    # ----------------------------------------------------------------
    def _init_category_csv(self) -> None:
        """Loads existing categories to prevent writing duplicate taxonomy rows."""
        if os.path.isfile(self.category_filename):
            try:
                with open(self.category_filename, mode="r", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if row.get("slug"):
                            self.written_categories.add(row["slug"])
            except Exception as e:
                logger.warning("⚠️ Failed to load existing category CSV: %s", e)
        else:
            with open(self.category_filename, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(self.category_headers)

    def _write_category_to_csv(self, name: str, slug: str, parent_slug: str = "") -> None:
        """Appends unique category to import categories file."""
        if not slug or slug in self.written_categories:
            return

        try:
            with open(self.category_filename, mode="a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([name, slug, parent_slug, ""])
            self.written_categories.add(slug)
            logger.info(
                "📁 [Taxonomy CSV] Saved: '%s' (Slug: %s | Parent: %s)",
                name,
                slug,
                parent_slug,
            )
        except Exception as e:
            logger.exception("⚠️ Failed to write category row: %s", e)

    # ----------------------------------------------------------------
    # 💾 CHECKPOINT MANAGEMENT (Crash & Pause Recovery)
    # ----------------------------------------------------------------
    def _get_checkpoint_path(self, clean_cat_name: str) -> str:
        checkpoint_dir = os.path.join(os.getcwd(), "logs", "checkpoints")
        os.makedirs(checkpoint_dir, exist_ok=True)
        return os.path.join(checkpoint_dir, f"checkpoint_{clean_cat_name}.json")

    def _load_checkpoint(self, clean_cat_name: str) -> Optional[Dict]:
        path = self._get_checkpoint_path(clean_cat_name)
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                logger.info(
                    "💾 [Checkpoint] Found saved progress for '%s' (Processed: %d / %d)",
                    clean_cat_name,
                    data.get("current_index", 0),
                    len(data.get("links", [])),
                )
                return data
            except Exception as e:
                logger.warning("⚠️ Could not read checkpoint file: %s", e)
        return None

    def _save_checkpoint(self, clean_cat_name: str, links: List[str], current_index: int) -> None:
        path = self._get_checkpoint_path(clean_cat_name)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "category": clean_cat_name,
                        "links": links,
                        "current_index": current_index,
                        "timestamp": time.time(),
                    },
                    f,
                    indent=2,
                )
        except Exception as e:
            logger.warning("⚠️ Failed to write checkpoint: %s", e)

    def _clear_checkpoint(self, clean_cat_name: str) -> None:
        path = self._get_checkpoint_path(clean_cat_name)
        if os.path.isfile(path):
            try:
                os.remove(path)
                logger.info("🧹 [Checkpoint] Removed completed checkpoint for '%s'", clean_cat_name)
            except Exception as e:
                logger.warning("⚠️ Failed to delete checkpoint file: %s", e)

    # ----------------------------------------------------------------
    # 📖 EXTERNAL LOG DEDUPLICATION TRACKER (No CSV Schema Changes)
    # ----------------------------------------------------------------
    def _get_processed_urls_path(self, clean_cat_name: str) -> str:
        urls_dir = os.path.join(os.getcwd(), "logs", "processed_urls")
        os.makedirs(urls_dir, exist_ok=True)
        return os.path.join(urls_dir, f"processed_urls_{clean_cat_name}.log")

    def _load_existing_records(self, clean_cat_name: str) -> None:
        """Loads already-scraped URLs from external tracking file for pure URL dedup."""
        self.processed_urls.clear()
        path = self._get_processed_urls_path(clean_cat_name)
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    for line in f:
                        url_clean = line.strip().lower()
                        if url_clean:
                            self.processed_urls.add(url_clean)
                logger.info("✅ [Resume Ready] Loaded %d processed URLs from tracking log.", len(self.processed_urls))
            except Exception as e:
                logger.warning("⚠️ Could not read processed URLs tracking file: %s", e)

    def _record_processed_url(self, clean_cat_name: str, product_url: str) -> None:
        """Persists scraped product URL to disk tracking log immediately."""
        path = self._get_processed_urls_path(clean_cat_name)
        norm_url = product_url.strip().lower()
        self.processed_urls.add(norm_url)
        try:
            with open(path, "a", encoding="utf-8") as f:
                f.write(product_url.strip() + "\n")
        except Exception as e:
            logger.warning("⚠️ Failed to write to processed URLs tracking log: %s", e)

    # ----------------------------------------------------------------
    # 🖱️ UI HELPERS
    # ----------------------------------------------------------------
    def _highlight_and_scroll(self, element, color: str = "red", scroll: bool = True) -> None:
        try:
            if scroll:
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});",
                    element,
                )
                time.sleep(0.1)
            self.driver.execute_script(
                f"arguments[0].style.border='3px solid {color}'; arguments[0].style.boxShadow='0px 0px 8px {color}';",
                element,
            )
        except Exception:
            pass

    def _handle_cookie_consent(self) -> None:
        try:
            cookie_btn = self.short_wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "button.ok-button"))
            )
            cookie_btn.click()
            logger.info("   -> Dismissed cookie consent banner.")
        except TimeoutException:
            pass
        except Exception as e:
            logger.debug("Cookie banner check: %s", e)

    # ----------------------------------------------------------------
    # 🔐 AUTHENTICATION ENGINE (Strict .env — Zero Hardcoding)
    # ----------------------------------------------------------------
    def _login(self) -> None:
        email_val = os.getenv("HHC_EMAIL")
        password_val = os.getenv("HHC_PASSWORD")

        if not email_val or not password_val:
            error_msg = (
                "CRITICAL: 'HHC_EMAIL' and/or 'HHC_PASSWORD' are missing in your .env file. "
                "Please configure valid credentials in .env before starting the scraper."
            )
            logger.error("❌ %s", error_msg)
            raise EnvironmentError(error_msg)

        login_url = self.site_config["base_url"] + self.site_config["login"]["url"]
        logger.info("🔐 Navigating to login URL: %s", login_url)
        self.driver.get(login_url)

        try:
            original_window = self.driver.current_window_handle
            self._handle_cookie_consent()

            continue_btn = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "div.log-in-box button"))
            )
            self.driver.execute_script("arguments[0].click();", continue_btn)
            logger.info("   -> Clicked 'Continue with HHC'. Switching to authentication popup...")

            self.wait.until(lambda d: len(d.window_handles) > 1)
            for handle in self.driver.window_handles:
                if handle != original_window:
                    self.driver.switch_to.window(handle)
                    break

            # 1. Email Step
            email_selector = self.site_config["login"].get("email_selector", "input#email")
            email_field = self.wait.until(
                EC.visibility_of_element_located((By.CSS_SELECTOR, email_selector))
            )
            email_field.clear()
            email_field.send_keys(email_val)

            try:
                next_btn = self.driver.find_element(By.CSS_SELECTOR, "form button[type='submit']")
            except NoSuchElementException:
                next_btn = self.driver.find_element(
                    By.CSS_SELECTOR,
                    self.site_config["login"].get("submit_button_selector", "button[type='submit']"),
                )
            self.driver.execute_script("arguments[0].click();", next_btn)
            logger.info("   -> Email submitted. Awaiting password field...")

            # 2. Password Step
            password_selector = self.site_config["login"].get("password_selector", "input#password")
            password_field = self.wait.until(
                EC.visibility_of_element_located((By.CSS_SELECTOR, password_selector))
            )
            password_field.clear()
            password_field.send_keys(password_val)

            try:
                signin_btn = self.driver.find_element(By.CSS_SELECTOR, "div.mt-6 button[type='submit']")
            except NoSuchElementException:
                signin_btn = self.driver.find_element(
                    By.CSS_SELECTOR,
                    self.site_config["login"].get("submit_button_selector", "button[type='submit']"),
                )
            self.driver.execute_script("arguments[0].click();", signin_btn)
            logger.info("   -> Credentials submitted. Waiting for redirect...")

            # 3. Explicit wait for redirection back to original window
            self.wait.until(lambda d: len(d.window_handles) == 1)
            self.driver.switch_to.window(original_window)

            # Explicit wait for dashboard URL
            self.wait.until(EC.url_contains("dashboard"))
            logger.info("✅ Login Successful. Authenticated and pinned to dashboard.")

        except TimeoutException as e:
            logger.exception("❌ Authentication timeout: Failed to reach dashboard within 20s.")
            raise TimeoutException("Login failed due to timeout.") from e
        except WebDriverException as e:
            logger.exception("❌ WebDriver exception encountered during login: %s", e)
            raise

    # ----------------------------------------------------------------
    # 📄 FULL PAGINATION & MISSING PAGES EXTENDER (Full 77-Pages Handler)
    # ----------------------------------------------------------------
    def _get_or_extend_product_links(
        self, category_info: Dict[str, str], existing_links: Optional[List[str]] = None
    ) -> List[str]:
        cat_name = category_info["name"]
        main_cat_slug = category_info.get("hhc_main_category_slug", "")
        sub_cat_slug = category_info.get("hhc_sub_category_slug")

        product_card_selector = self.site_config["category_pages"]["product_card_selector"]
        product_link_selector = self.site_config["category_pages"]["product_link_in_card_selector"]

        all_product_links: List[str] = list(existing_links) if existing_links else []
        seen_links: Set[str] = set(all_product_links)

        if sub_cat_slug:
            base_url = f"{self.site_config['base_url']}/en/collections?category={main_cat_slug}&&subcategory={sub_cat_slug}"
        else:
            base_url = f"{self.site_config['base_url']}/en/collections?category={main_cat_slug}"

        logger.info("🚀 Starting / Verifying Category Crawl: %s (URL: %s)", cat_name, base_url)
        self.driver.get(base_url)
        self._handle_cookie_consent()

        current_page = 1
        total_pages_num = 1

        while True:
            try:
                # 1. Wait for cards to appear
                cards_present = self.wait.until(
                    EC.visibility_of_all_elements_located((By.CSS_SELECTOR, product_card_selector))
                )
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(0.4)

                # 2. Extract total pages dynamically from pagination nav
                try:
                    pagination_nav = self.short_wait.until(
                        EC.visibility_of_element_located((By.CSS_SELECTOR, "nav.custome-pagination"))
                    )
                    p_items = pagination_nav.find_elements(By.CSS_SELECTOR, "li.page-item")
                    if len(p_items) > 1:
                        last_page_text = p_items[-2].text.strip()
                        if last_page_text.isdigit():
                            total_pages_num = int(last_page_text)
                except Exception:
                    pass

                # 3. Parse and append only fresh, unseen product links
                soup = BeautifulSoup(self.driver.page_source, "lxml")
                cards = soup.select(product_card_selector)

                new_on_this_page = 0
                for card in cards:
                    link = card.select_one(product_link_selector)
                    if link and link.get("href"):
                        full_url = self.site_config["base_url"] + link["href"]
                        if full_url not in seen_links:
                            seen_links.add(full_url)
                            all_product_links.append(full_url)
                            new_on_this_page += 1

                current_total = len(all_product_links)
                pages_left = max(0, total_pages_num - current_page)
                logger.info(
                    "  📄 [Category: %s] Page %d/%d | Links Total: %d (+%d new) | Remaining Pages: %d",
                    cat_name,
                    current_page,
                    total_pages_num,
                    current_total,
                    new_on_this_page,
                    pages_left,
                )

                # 4. Stop ONLY when the verified final page has been traversed
                if current_page >= total_pages_num:
                    logger.info("  ✅ Reached target final page (%d/%d). Completed crawl.", current_page, total_pages_num)
                    break

                # 5. Safe Next Click with AJAX Staleness Wait
                try:
                    next_li = self.driver.find_element(
                        By.CSS_SELECTOR, "nav.custome-pagination ul.pagination li:last-child"
                    )
                    if "disabled" in next_li.get_attribute("class"):
                        logger.info("  ✅ Next button disabled. Completed crawl.")
                        break

                    next_btn = next_li.find_element(By.TAG_NAME, "a")
                    first_card = cards_present[0] if cards_present else None

                    self.driver.execute_script("arguments[0].click();", next_btn)
                    current_page += 1

                    # AJAX sync: wait for previous DOM cards to refresh
                    if first_card:
                        try:
                            WebDriverWait(self.driver, 4).until(EC.staleness_of(first_card))
                        except TimeoutException:
                            time.sleep(0.7)
                    else:
                        time.sleep(0.7)

                except (NoSuchElementException, StaleElementReferenceException, TimeoutException) as e:
                    logger.warning("  ⚠️ Pagination button error on page %d: %s. Ending crawl.", current_page, e)
                    break

            except TimeoutException:
                logger.warning("  ❌ Timeout loading category page %d for '%s'", current_page, cat_name)
                break
            except Exception as e:
                logger.exception("  ❌ Error while paginating category '%s': %s", cat_name, e)
                break

        return all_product_links

    # ----------------------------------------------------------------
    # 🧠 CLASSIFICATION WITH INTERACTIVE EXHAUSTION PAUSE
    # ----------------------------------------------------------------
    def _classify_with_exhaustion_pause(
        self, title: str, description: str, fallback_slug: str, cat_name: str
    ) -> Tuple[str, str, str, str, float, bool]:
        """
        Invokes AI classifier. If all keys are exhausted, pauses execution
        interactively without corrupting CSVs with bad fallbacks. Resumes on [Enter].
        """
        while True:
            (
                grandchild_name,
                grandchild_slug,
                parent_slug,
                child_slug,
                confidence_score,
                needs_review,
            ) = utils.resolve_grandchild_category_ai(
                product_title=title,
                description=description,
                fallback_hhc_slug=fallback_slug,
                current_category=cat_name,
            )

            if utils.are_all_keys_exhausted():
                print("\n" + "=" * 70)
                print("⚠️  [SCRAPER PAUSED] All AI API keys (Gemini / Groq / OpenAI) are exhausted.")
                print("   Action required:")
                print("   1. Add new API keys to your '.env' file, OR")
                print("   2. Wait for provider rate-limit cooldown (e.g., 60 seconds).")
                print("   3. Press [ENTER] in this terminal to reload keys and resume.")
                print("=" * 70 + "\n")
                logger.warning("⚠️ [PAUSE] Scraper paused on item '%s' due to API exhaustion.", title[:30])

                try:
                    input("👉 Press [ENTER] to reload .env and resume scraping...")
                except (KeyboardInterrupt, EOFError):
                    logger.info("User requested termination during pause.")
                    raise

                new_count = utils.reload_api_keys()
                logger.info("🔄 [Resuming] Reloaded %d API keys from .env. Retrying classification...", new_count)
                continue

            return (
                grandchild_name,
                grandchild_slug,
                parent_slug,
                child_slug,
                confidence_score,
                needs_review,
            )

    # ----------------------------------------------------------------
    # 🔍 PRODUCT DETAIL SCRAPER (Pure URL-Based Deduplication)
    # ----------------------------------------------------------------
    def _scrape_product_detail(
        self, product_url: str, category_info: Dict[str, str], clean_cat_name: str
    ) -> Tuple[Optional[Dict], List[Dict]]:
        max_retries = 2
        cat_name = category_info["name"]
        main_cat_slug = category_info.get("hhc_main_category_slug", "groceries")
        norm_url = product_url.strip().lower()

        # 🔒 PURE URL-BASED DEDUPLICATION (Title collision proof)
        if norm_url in self.processed_urls:
            logger.info("    ⏩ Skipped (URL Already Processed): %s", product_url)
            return None, []

        for retry in range(max_retries):
            try:
                self.driver.get(product_url)
                title_el = self.wait.until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, "h2.name"))
                )

                raw_title = title_el.text.strip()
                clean_title = utils.clean_product_title(raw_title)
                prod_slug = utils.create_slug(clean_title)

                parent_data: Dict = {
                    "title": clean_title,
                    "slug": prod_slug,
                }
                self._highlight_and_scroll(title_el, color="red")

                # Brand Extraction
                try:
                    brand_el = self.driver.find_element(
                        By.CSS_SELECTOR, "div.right-sidebar-box div.vendor-name h5"
                    )
                    self._highlight_and_scroll(brand_el, color="orange")
                    parent_data["brand"] = brand_el.text.strip()
                except NoSuchElementException:
                    parent_data["brand"] = "Generic"

                # Description & Specifications
                try:
                    desc_el = self.wait.until(
                        EC.visibility_of_element_located((By.CSS_SELECTOR, "div.tab-pane.show.active"))
                    )
                    self._highlight_and_scroll(desc_el, color="yellow", scroll=True)
                    desc_html = desc_el.get_attribute("innerHTML")
                    parent_data["description"] = BeautifulSoup(desc_html, "lxml").get_text(
                        separator=" ", strip=True
                    )
                    parent_data["specifications"] = utils.generate_specifications(clean_title, desc_html)
                except TimeoutException:
                    parent_data["description"] = f"High quality {clean_title}."
                    parent_data["specifications"] = "High Quality | Durable Build | Best Value"

                # AI Taxonomy Categorization
                (
                    grandchild_name,
                    grandchild_slug,
                    parent_slug,
                    child_slug,
                    confidence_score,
                    needs_review,
                ) = self._classify_with_exhaustion_pause(
                    title=clean_title,
                    description=parent_data["description"],
                    fallback_slug=main_cat_slug,
                    cat_name=cat_name,
                )

                parent_data["confidence_score"] = confidence_score
                parent_data["needs_review"] = "TRUE" if needs_review else "FALSE"
                parent_data["categories"] = grandchild_slug

                # Append Taxonomy Node to Categories CSV
                if confidence_score > 0.0:
                    parent_display = parent_slug.replace("-", " ").title()
                    child_display = child_slug.replace("-", " ").title()
                    self._write_category_to_csv(name=parent_display, slug=parent_slug, parent_slug="")
                    self._write_category_to_csv(name=child_display, slug=child_slug, parent_slug=parent_slug)
                    self._write_category_to_csv(name=grandchild_name, slug=grandchild_slug, parent_slug=child_slug)

                # Media Extraction
                images, videos = extract_unique_media(self.driver)
                all_images_str = ",".join(images)
                parent_data["videoUrl"] = ",".join(videos)

                # Enterprise Standards: Rating is float 4.2-4.9, promotional flags default FALSE
                parent_data.update(
                    {
                        "rating": round(random.uniform(4.2, 4.9), 1),
                        "isNewArrival": "FALSE",
                        "isBestSeller": "FALSE",
                        "isFeatured": "FALSE",
                        "isOnDeal": "FALSE",
                        "shippingAndReturns": "Standard delivery in 3-5 business days. 7-day easy return policy.",
                    }
                )

                # ------------------------------------------------------------
                # VARIANT MATRIX EXTRACTION
                # ------------------------------------------------------------
                variants_to_write: List[Dict] = []
                v_containers = self.driver.find_elements(By.CSS_SELECTOR, "div.product-package")
                valid_groups = []
                group_meta = []

                for container in v_containers:
                    try:
                        vt_el = container.find_element(By.CSS_SELECTOR, "div.product-title h4")
                        btns = container.find_elements(By.CSS_SELECTOR, "ul.select-package li button")
                        if btns:
                            valid_groups.append(btns)
                            group_meta.append(
                                {
                                    "name": vt_el.text.strip().split(":")[0].strip().title(),
                                    "title_el": vt_el,
                                }
                            )
                    except NoSuchElementException:
                        continue

                # Single Product (No button variants)
                if not valid_groups:
                    v_d: Dict = {}
                    p_el = self.wait.until(
                        EC.visibility_of_element_located((By.CSS_SELECTOR, "h3.theme-color.price"))
                    )
                    self._highlight_and_scroll(p_el, color="purple")
                    hhc_price = utils.clean_price_string(p_el.text)

                    v_d["variant_salePrice"] = hhc_price
                    v_d["variant_price"] = hhc_price

                    try:
                        info_box = self.driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
                        self._highlight_and_scroll(info_box, color="magenta", scroll=False)
                        stock_text = info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text
                        stock_match = re.search(r"\d+", stock_text)
                        v_d["variant_stock"] = stock_match.group(0) if stock_match else "0"
                    except NoSuchElementException:
                        v_d["variant_stock"] = "0"

                    stock_int = int(v_d.get("variant_stock", 0))
                    v_d.update(
                        {
                            "variant_inStock": "TRUE" if stock_int > 0 else "FALSE",
                            "variant_name": "Standard",
                            "variant_sku": f"PV-HHC-{parent_data['slug'][:10].upper()}-STD",
                            "variant_images": all_images_str,
                            "variant_weight": "",
                            "variant_height": "",
                            "variant_width": "",
                            "variant_depth": "",
                            "attribute1_name": "",
                            "attribute1_value": "",
                            "attribute2_name": "",
                            "attribute2_value": "",
                            "attribute3_name": "",
                            "attribute3_value": "",
                        }
                    )
                    variants_to_write.append(v_d)

                # Multi-Variant Matrix (Cartesian Product)
                else:
                    combinations = list(itertools.product(*valid_groups))
                    is_first = True

                    for combo in combinations:
                        v_d, attrs = {}, []
                        for i, btn in enumerate(combo):
                            self.driver.execute_script("arguments[0].click();", btn)
                            self._highlight_and_scroll(btn, color="magenta", scroll=False)
                            attr_val = self._determine_variant_value(btn, group_meta[i]["title_el"])
                            attrs.append((group_meta[i]["name"], attr_val))

                        time.sleep(0.3)
                        p_el = self.wait.until(
                            EC.visibility_of_element_located((By.CSS_SELECTOR, "h3.theme-color.price"))
                        )
                        self._highlight_and_scroll(p_el, color="purple", scroll=False)
                        hhc_p = utils.clean_price_string(p_el.text)

                        v_d["variant_salePrice"] = hhc_p
                        v_d["variant_price"] = hhc_p

                        try:
                            info_box = self.driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
                            self._highlight_and_scroll(info_box, color="magenta", scroll=False)
                            stock_text = info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text
                            stock_match = re.search(r"\d+", stock_text)
                            v_d["variant_stock"] = stock_match.group(0) if stock_match else "0"
                        except NoSuchElementException:
                            v_d["variant_stock"] = "0"

                        try:
                            active_img_el = self.driver.find_element(
                                By.CSS_SELECTOR, "div.product-main-1 .slick-current img"
                            )
                            active_img_url = utils.get_high_res_image(active_img_el.get_attribute("src"))
                        except Exception:
                            active_img_url = images[0] if images else ""

                        vn = " / ".join([v for _, v in attrs])
                        stock_int = int(v_d.get("variant_stock", 0))

                        v_d.update(
                            {
                                "variant_inStock": "TRUE" if stock_int > 0 else "FALSE",
                                "variant_name": vn,
                                "variant_sku": f"PV-HHC-{parent_data['slug'][:8].upper()}-{utils.create_slug(vn)[:15].upper()}",
                                "variant_images": all_images_str if is_first else active_img_url,
                                "variant_weight": "",
                                "variant_height": "",
                                "variant_width": "",
                                "variant_depth": "",
                                "attribute1_name": "",
                                "attribute1_value": "",
                                "attribute2_name": "",
                                "attribute2_value": "",
                                "attribute3_name": "",
                                "attribute3_value": "",
                            }
                        )

                        for idx, (n, v) in enumerate(attrs[:3]):
                            v_d[f"attribute{idx+1}_name"] = n
                            v_d[f"attribute{idx+1}_value"] = v

                        variants_to_write.append(v_d)
                        is_first = False

                # Record processed URL to dedicated external log tracking file
                self._record_processed_url(clean_cat_name, product_url)
                return parent_data, variants_to_write

            except TimeoutException:
                logger.warning("    ❌ Timeout on attempt %d for URL: %s", retry + 1, product_url)
                if retry == max_retries - 1:
                    return None, []
                time.sleep(2)
            except Exception as e:
                logger.exception("    ❌ Critical error scraping product '%s': %s", product_url, e)
                return None, []

        return None, []

    def _determine_variant_value(self, button, header_element) -> str:
        """Determines clean attribute value from DOM button attributes."""
        val = button.text.strip()
        if val:
            return val
        val = button.get_attribute("title")
        if val:
            return val.strip()
        btn_id = button.get_attribute("id")
        if btn_id:
            return (
                btn_id.replace("color-", "")
                .replace("size-", "")
                .replace("-", " ")
                .title()
            )
        header_text = header_element.text.strip()
        if ":" in header_text:
            return header_text.split(":", 1)[1].strip()
        return "Standard"

    # ----------------------------------------------------------------
    # 🚀 MAIN RUNNER (With Re-Verification & Extension)
    # ----------------------------------------------------------------
    def run(self, categories_to_scrape: List[Dict[str, str]]) -> None:
        try:
            self._login()

            for cat_info in categories_to_scrape:
                clean_name = re.sub(r"[^a-zA-Z0-9\s]", "", cat_info["name"]).replace(" ", "_")
                main_filename = f"{self.output_file_prefix}{clean_name}.csv"
                review_filename = f"{self.output_file_prefix}{clean_name}_review.csv"

                # Load already-scraped URLs from external tracking file
                self._load_existing_records(clean_name)

                main_exists = os.path.isfile(main_filename) and os.path.getsize(main_filename) > 0
                review_exists = os.path.isfile(review_filename) and os.path.getsize(review_filename) > 0

                logger.info(
                    "\n--- 📝 Category Output: Main='%s' | Review='%s' ---",
                    main_filename,
                    review_filename,
                )

                # Checkpoint & Missing Pages Re-Verification
                checkpoint = self._load_checkpoint(clean_name)
                saved_links = checkpoint.get("links", []) if checkpoint else []
                start_index = checkpoint.get("current_index", 0) if checkpoint else 0

                # Full crawl or missing pages extension crawl
                links = self._get_or_extend_product_links(cat_info, existing_links=saved_links)

                if not links:
                    logger.warning("🤷 No product links found for '%s'. Skipping category.", cat_info["name"])
                    continue

                # Save / Update extended checkpoint
                self._save_checkpoint(clean_name, links, start_index)

                total_links = len(links)
                logger.info(
                    "📦 Processing %d total links for '%s' (Starting from index #%d)...",
                    total_links,
                    cat_info["name"],
                    start_index + 1,
                )

                with open(main_filename, mode="a" if main_exists else "w", newline="", encoding="utf-8") as main_csv, \
                     open(review_filename, mode="a" if review_exists else "w", newline="", encoding="utf-8") as review_csv:

                    main_writer = csv.DictWriter(main_csv, fieldnames=self.csv_headers)
                    review_writer = csv.DictWriter(review_csv, fieldnames=self.csv_headers)

                    if not main_exists:
                        main_writer.writeheader()
                    if not review_exists:
                        review_writer.writeheader()

                    new_scraped = 0
                    duplicates_skipped = 0

                    for idx in range(start_index, total_links):
                        link = links[idx]
                        p, vs = self._scrape_product_detail(link, cat_info, clean_name)

                        # Update checkpoint progress after each attempt
                        self._save_checkpoint(clean_name, links, idx + 1)

                        if p is None:
                            if not vs:
                                duplicates_skipped += 1
                            continue

                        new_scraped += 1
                        first_row = p.copy()
                        if vs:
                            first_row.update(vs[0])

                        target_writer = review_writer if p.get("needs_review") == "TRUE" else main_writer
                        target_writer.writerow(first_row)

                        for v in vs[1:]:
                            target_writer.writerow(v)

                        main_csv.flush()
                        review_csv.flush()

                        logger.info(
                            "  [%d/%d] [Scraped: %d | Skipped: %d] Processed: %s",
                            idx + 1,
                            total_links,
                            new_scraped,
                            duplicates_skipped,
                            link,
                        )

                # Category completely finished -> remove checkpoint
                self._clear_checkpoint(clean_name)
                logger.info("🎉 Completed category: '%s' (Total New Scraped: %d)", cat_info["name"], new_scraped)

            logger.info("\n🎉 All requested categories successfully scraped.")

        except KeyboardInterrupt:
            logger.warning("\n⚠️ Scraping paused by user (KeyboardInterrupt). Checkpoints & tracking logs intact.")
        except Exception as e:
            logger.exception("❌ Critical error in scraper run execution: %s", e)
            raise
        finally:
            if self.driver_manager:
                self.driver_manager.quit_driver()
                logger.info("🛑 ChromeDriver process cleanly terminated.")


# ================================================================
# 🧪 LOCAL CLI TESTING
# ================================================================
if __name__ == "__main__":
    test_categories = [
        {"name": "Home & Living", "hhc_main_category_slug": "home-living"}
    ]
    HHCScraper(headless=False).run(test_categories)