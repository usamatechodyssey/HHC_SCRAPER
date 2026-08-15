
# # 📂 hhc_scraper.py

# import time
# import re
# import csv
# import itertools
# import random
# import os
# from selenium.webdriver.common.by import By
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
# from bs4 import BeautifulSoup

# # Custom Modules
# from config_loader import ConfigLoader
# from chrome_driver_handler import WebDriverManager
# import scraper_utils as utils
# from dotenv import load_dotenv

# load_dotenv()

# PARENT_DISPLAY_NAMES = utils.PARENT_DISPLAY_NAMES

# def extract_unique_media(driver):
#     images = []
#     videos = []
#     try:
#         soup = BeautifulSoup(driver.page_source, 'lxml')
#         img_elements = soup.select("div.product-main-1 .slick-slide:not(.slick-cloned) img")
#         images = list(dict.fromkeys([utils.get_high_res_image(img.get('src')) for img in img_elements if img.get('src')]))
        
#         vid_elements = soup.select("div.slider-image video, video[src]")
#         for vid in vid_elements:
#             src = vid.get('src')
#             if src and src.endswith(".mp4"):
#                 videos.append(src)
                
#         videos = list(dict.fromkeys(videos))
#     except Exception as e:
#         print(f"      ⚠️ Failed to extract media: {e}")
#     return images, videos


# class HHCScraper:
#     def __init__(self, headless=False, site_name='hhc', output_file_prefix="hhc_category_"):
#         self.config_loader = ConfigLoader()
#         self.site_config = self.config_loader.get_site_config(site_name)
#         self.driver_manager = WebDriverManager(headless=headless)
#         self.driver = self.driver_manager.get_driver()
#         self.wait = WebDriverWait(self.driver, 20)
#         self.short_wait = WebDriverWait(self.driver, 5)
#         self.output_file_prefix = output_file_prefix 
#         self.processed_titles = set()
        
#         self.csv_headers = [
#             "title", "slug", "videoUrl", "description", "brand", "categories", "specifications", "shippingAndReturns",
#             "rating", "isBestSeller", "isNewArrival", "isFeatured", "isOnDeal",
#             "variant_name", "variant_sku", "variant_price", "variant_salePrice", "variant_stock", "variant_inStock",
#             "variant_images", "variant_weight", "variant_height", "variant_width", "variant_depth",
#             "attribute1_name", "attribute1_value", "attribute2_name", "attribute2_value", "attribute3_name", "attribute3_value"
#         ]

#         self.category_filename = "pocketvalue_import_categories.csv"
#         self.category_headers = ["name", "slug", "parent_slug", "image_url"]
#         self.written_categories = set()
        
#         self._init_category_csv()
#         print(f"HHCScraper initialized for site: {site_name}")

#     def _init_category_csv(self):
#         exists = os.path.isfile(self.category_filename)
#         if exists:
#             try:
#                 with open(self.category_filename, mode='r', encoding='utf-8') as f:
#                     reader = csv.DictReader(f)
#                     for row in reader:
#                         if row.get('slug'):
#                             self.written_categories.add(row['slug'])
#             except Exception as e:
#                 print(f"⚠️ Failed to read category history: {e}")
#         else:
#             with open(self.category_filename, mode='w', newline='', encoding='utf-8') as f:
#                 writer = csv.writer(f)
#                 writer.writerow(self.category_headers)

#     def _write_category_to_csv(self, name, slug, parent_slug=""):
#         if slug in self.written_categories:
#             return
        
#         try:
#             with open(self.category_filename, mode='a', newline='', encoding='utf-8') as f:
#                 writer = csv.writer(f)
#                 writer.writerow([name, slug, parent_slug, ""])
#             self.written_categories.add(slug)
#             print(f"      📁 [Category CSV] Saved: '{name}' (Slug: {slug} | Parent: {parent_slug})")
#         except Exception as e:
#             print(f"⚠️ Failed to write category to CSV: {e}")

#     def _load_titles_for_current_category(self, filename):
#         self.processed_titles = set()
#         if os.path.isfile(filename):
#             print(f"🔍 Checking file: '{filename}' for Resume data...")
#             try:
#                 with open(filename, mode='r', encoding='utf-8') as f:
#                     reader = csv.DictReader(f)
#                     for row in reader:
#                         if row.get('title'):
#                             self.processed_titles.add(row['title'])
#                 print(f"✅ Resume Ready: Found {len(self.processed_titles)} products in '{filename}'.")
#             except Exception as e:
#                 print(f"⚠️ Could not read file: {e}")

#     def _highlight_and_scroll(self, element, color='red', scroll=True):
#         try:
#             if scroll:
#                 self.driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});", element)
#                 time.sleep(0.3)
#             self.driver.execute_script(f"arguments[0].style.border='4px solid {color}'; arguments[0].style.boxShadow='0px 0px 10px {color}';", element)
#         except: pass

#     def _handle_cookie_consent(self):
#         try:
#             cookie_btn = self.short_wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.ok-button")))
#             cookie_btn.click()
#             print("   -> Dismissed cookie consent modal.")
#         except: pass

#     def _login(self):
#         login_url = self.site_config['base_url'] + self.site_config['login']['url']
#         self.driver.get(login_url)
#         try:
#             original_window = self.driver.current_window_handle
            
#             time.sleep(2)
#             self._handle_cookie_consent()
            
#             continue_btn = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "div.log-in-box button")))
#             self.driver.execute_script("arguments[0].click();", continue_btn)
#             print("   -> Clicked 'Continue with HHC'. Waiting for popup window...")
            
#             self.wait.until(lambda d: len(d.window_handles) > 1)
            
#             for handle in self.driver.window_handles:
#                 if handle != original_window:
#                     self.driver.switch_to.window(handle)
#                     break
            
#             print("   -> Switched to popup window. Executing multi-step credentials...")
            
#             email_val = os.getenv("HHC_EMAIL") or "alimalikmuhammad440@gmail.com"
#             password_val = os.getenv("HHC_PASSWORD") or "H#cali$$$1"
            
#             email_field = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "input#email")))
#             email_field.send_keys(email_val)
            
#             next_btn = self.driver.find_element(By.CSS_SELECTOR, "form button[type='submit']")
#             self.driver.execute_script("arguments[0].click();", next_btn)
#             print("   -> Email submitted. Waiting for password stage...")
            
#             password_field = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "input#password")))
#             password_field.send_keys(password_val)
            
#             signin_btn = self.driver.find_element(By.CSS_SELECTOR, "div.mt-6 button[type='submit']")
#             self.driver.execute_script("arguments[0].click();", signin_btn)
#             print("   -> Password submitted. Waiting for redirection...")
            
#             time.sleep(5) 
#             self.driver.switch_to.window(original_window)
            
#             self.wait.until(EC.url_contains("dashboard"))
#             print("✅ Login Successful. Pinned to main dashboard.")
#         except TimeoutException:
#             print("❌ Login Failed. Dashboard page load nahi hui.")
#             raise

#     def _get_product_links_from_category(self, category_info):
#         cat_name = category_info['name'] 
#         main_cat_slug = category_info.get('hhc_main_category_slug') 
#         sub_cat_slug = category_info.get('hhc_sub_category_slug') 

#         product_card_selector = self.site_config['category_pages']['product_card_selector']
#         product_link_selector = self.site_config['category_pages']['product_link_in_card_selector']
#         all_product_links = set()

#         if sub_cat_slug:
#             base_url = f"{self.site_config['base_url']}/en/collections?category={main_cat_slug}&&subcategory={sub_cat_slug}"
#         else:
#             base_url = f"{self.site_config['base_url']}/en/collections?category={main_cat_slug}"

#         print(f"🚀 Category Shuru: {cat_name} (URL: {base_url})")
#         self.driver.get(base_url)
#         self._handle_cookie_consent()

#         current_page = 1
#         last_link_count = 0 
        
#         while True:
#             try:
#                 self.wait.until(EC.visibility_of_all_elements_located((By.CSS_SELECTOR, product_card_selector)))
#                 self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
#                 time.sleep(1.5)
                
#                 try:
#                     pagination_nav = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "nav.custome-pagination")))
#                     p_items = pagination_nav.find_elements(By.CSS_SELECTOR, "li.page-item")
#                     total_pages = p_items[-2].text.strip() if len(p_items) > 1 else "1"
#                 except TimeoutException:
#                     total_pages = "1"

#                 soup = BeautifulSoup(self.driver.page_source, 'lxml')
#                 cards = soup.select(product_card_selector)

#                 for card in cards:
#                     link = card.select_one(product_link_selector)
#                     if link and link.get('href'):
#                         all_product_links.add(self.site_config['base_url'] + link['href'])
                
#                 current_total = len(all_product_links)
#                 if current_total == last_link_count and current_page > 1:
#                     print("  ⚠️ No new links found on this page. Moving to next category.")
#                     break

#                 last_link_count = current_total
#                 left = int(total_pages) - current_page if total_pages.isdigit() else "???"
#                 print(f"  📄 [Category: {cat_name}] Page {current_page}/{total_pages} | Links Collected: {current_total} | [Left: {left}]")

#                 try:
#                     next_li = self.driver.find_element(By.CSS_SELECTOR, "nav.custome-pagination ul.pagination li:last-child")
#                     if "disabled" in next_li.get_attribute("class"):
#                         print("  ✅ Reached the last page.")
#                         break
                    
#                     next_btn = self.wait.until(EC.element_to_be_clickable(next_li.find_element(By.TAG_NAME, "a")))
#                     self._highlight_and_scroll(next_btn, color='blue', scroll=False)
#                     self.driver.execute_script("arguments[0].click();", next_btn)
                    
#                     current_page += 1

#                 except (NoSuchElementException, StaleElementReferenceException):
#                     print("  ✅ Next button not found. Assuming it's the last page.")
#                     break
#             except TimeoutException:
#                 print("  ❌ Timeout while loading category page. Moving on.")
#                 break
            
#         return list(all_product_links)

#     def _scrape_product_detail(self, product_url, original_hhc_category_info, existing_grandchild_categories):
#         max_retries = 2
#         for retry_count in range(max_retries):
#             try:
#                 self.driver.get(product_url)
#                 title_el = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "h2.name")))

#                 parent_data = {}
#                 self._highlight_and_scroll(title_el, color='red')
                
#                 # 🧹 DYNAMIC TITLE CLEANING ENGINE APPLIED HERE
#                 raw_title = title_el.text.strip()
#                 clean_title = utils.clean_product_title(raw_title)

#                 if clean_title in self.processed_titles and clean_title != "Unknown":
#                     print(f"    ⏩ Skipped (Already in CSV): {clean_title[:35]}...")
#                     return None, []

#                 parent_data['title'] = clean_title
#                 parent_data['slug'] = utils.create_slug(clean_title)

#                 try:
#                     brand_el = self.driver.find_element(By.CSS_SELECTOR, "div.right-sidebar-box div.vendor-name h5")
#                     self._highlight_and_scroll(brand_el, color='orange')
#                     parent_data['brand'] = brand_el.text.strip()
#                 except NoSuchElementException: parent_data['brand'] = "Generic"

#                 try:
#                     desc_el = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "div.tab-pane.show.active")))
#                     self._highlight_and_scroll(desc_el, color='yellow', scroll=True)
                    
#                     inner_headers = desc_el.find_elements(By.CSS_SELECTOR, "strong, h2, h3, h4, b")
#                     for h in inner_headers[:10]:
#                         self.driver.execute_script("arguments[0].style.border='2px solid cyan';", h)

#                     desc_html = desc_el.get_attribute("innerHTML")
#                     parent_data['description'] = BeautifulSoup(desc_html, 'lxml').get_text(separator=' ', strip=True)
#                     parent_data['specifications'] = utils.generate_specifications(clean_title, desc_html)
#                 except TimeoutException:
#                     parent_data['description'] = f"High quality {clean_title}."
#                     parent_data['specifications'] = "Premium Quality | Durable Build"

#                 hhc_fallback_slug = original_hhc_category_info.get('hhc_main_category_slug', 'groceries')

#                 grandchild_name, grandchild_slug, parent_slug, child_slug = utils.resolve_grandchild_category_ai(
#                     product_title=clean_title,
#                     description=parent_data['description'],
#                     existing_categories=existing_grandchild_categories,
#                     fallback_hhc_slug=hhc_fallback_slug
#                 )

#                 parent_display_name = PARENT_DISPLAY_NAMES.get(parent_slug, parent_slug.replace("-", " ").title())
#                 self._write_category_to_csv(name=parent_display_name, slug=parent_slug, parent_slug="")
#                 child_display_name = child_slug.replace("-", " ").title()
#                 self._write_category_to_csv(name=child_display_name, slug=child_slug, parent_slug=parent_slug)
#                 self._write_category_to_csv(name=grandchild_name, slug=grandchild_slug, parent_slug=child_slug)

#                 parent_data['categories'] = grandchild_slug

#                 images, videos = extract_unique_media(self.driver)
#                 all_images_str = ",".join(images)
#                 parent_data['videoUrl'] = ",".join(videos)
                
#                 parent_data.update({"rating": round(random.uniform(4.2, 4.9), 1), "isNewArrival": "TRUE", "isBestSeller": "TRUE", "isFeatured": "FALSE", "isOnDeal": "TRUE"})

#                 variants_to_write = []
#                 v_containers = self.driver.find_elements(By.CSS_SELECTOR, "div.product-package")
#                 valid_groups, group_meta = [], []

#                 for container in v_containers:
#                     try:
#                         vt_el = container.find_element(By.CSS_SELECTOR, "div.product-title h4")
#                         btns = container.find_elements(By.CSS_SELECTOR, "ul.select-package li button")
#                         if btns:
#                             valid_groups.append(btns)
#                             group_meta.append({"name": vt_el.text.strip().split(":")[0].strip().title(), "title_el": vt_el})
#                     except NoSuchElementException: continue

#                 if not valid_groups:
#                     v_d = {}
#                     p_el = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "h3.theme-color.price")))
#                     self._highlight_and_scroll(p_el, color='purple')
#                     hhc_price = utils.clean_price_string(p_el.text)
                    
#                     v_d['variant_salePrice'] = hhc_price
#                     v_d['variant_price'] = hhc_price
                    
#                     try:
#                         info_box = self.driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
#                         self._highlight_and_scroll(info_box, color='magenta', scroll=False)
#                         stock = info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text
#                         stock_match = re.search(r'\d+', stock)
#                         v_d['variant_stock'] = stock_match.group(0) if stock_match else "0"
#                     except NoSuchElementException: v_d['variant_stock'] = "0"

#                     v_d.update({'variant_inStock': "TRUE" if int(v_d.get('variant_stock', 0)) > 0 else "FALSE", 'variant_name': "Standard", 'variant_sku': f"PV-HHC-{parent_data['slug'][:10]}-STD", 'variant_images': all_images_str})
#                     variants_to_write.append(v_d)
#                 else:
#                     combinations = list(itertools.product(*valid_groups))
#                     is_first = True
#                     for combo in combinations:
#                         v_d, attrs = {}, []
#                         for i, btn in enumerate(combo):
#                             self.driver.execute_script("arguments[0].click();", btn)
#                             self._highlight_and_scroll(btn, color='magenta', scroll=False)
#                             attrs.append((group_meta[i]["name"], self._determine_variant_value(btn, group_meta[i]["title_el"])))
                        
#                         time.sleep(0.5) 
#                         p_el = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "h3.theme-color.price")))
#                         self._highlight_and_scroll(p_el, color='purple', scroll=False)
#                         hhc_p = utils.clean_price_string(p_el.text)
                        
#                         v_d['variant_salePrice'] = hhc_p
#                         v_d['variant_price'] = hhc_p

#                         try:
#                             info_box = self.driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
#                             self._highlight_and_scroll(info_box, color='magenta', scroll=False)
#                             stock = info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text
#                             stock_match = re.search(r'\d+', stock)
#                             v_d['variant_stock'] = stock_match.group(0) if stock_match else "0"
#                         except NoSuchElementException: v_d['variant_stock'] = "0"

#                         try:
#                             active_img_el = self.driver.find_element(By.CSS_SELECTOR, "div.product-main-1 .slick-current img")
#                             active_img_url = utils.get_high_res_image(active_img_el.get_attribute("src"))
#                         except:
#                             active_img_url = images[0] if images else ""

#                         vn = " / ".join([v for k,v in attrs])
#                         v_d.update({'variant_inStock': "TRUE" if int(v_d.get('variant_stock', 0)) > 0 else "FALSE", 'variant_name': vn, 'variant_sku': f"PV-HHC-{parent_data['slug'][:8]}-{utils.create_slug(vn)}"})
#                         v_d['variant_images'] = all_images_str if is_first else active_img_url

#                         for idx, (n, v) in enumerate(attrs[:3]):
#                             v_d[f'attribute{idx+1}_name'], v_d[f'attribute{idx+1}_value'] = n, v
                        
#                         variants_to_write.append(v_d)
#                         is_first = False

#                 self.processed_titles.add(clean_title)
#                 return parent_data, variants_to_write
            
#             except TimeoutException:
#                 print(f"    ❌ Timeout on attempt {retry_count + 1} for URL: {product_url}")
#                 if retry_count == max_retries - 1: return None, []
#                 time.sleep(3) 
#             except Exception as e:
#                 print(f"    ❌ An error occurred scraping {product_url}: {e}")
#                 return None, []
#         return None, []

#     def _determine_variant_value(self, button, header_element):
#         val = button.text.strip()
#         if val: return val
#         val = button.get_attribute("title")
#         if val: return val.strip()
#         btn_id = button.get_attribute("id")
#         if btn_id: return btn_id.replace("color-", "").replace("size-", "").replace("-", " ").title()
#         header_text = header_element.text.strip()
#         if ":" in header_text: return header_text.split(":", 1)[1].strip()
#         return "Unknown"

#     def run(self, categories_to_scrape):
#         try:
#             self._login()
            
#             for cat_info in categories_to_scrape:
#                 clean_name = re.sub(r'[^a-zA-Z0-9\s]', '', cat_info['name']).replace(' ', '_')
#                 filename = f"{self.output_file_prefix}{clean_name}.csv"
                
#                 self._load_titles_for_current_category(filename)
                
#                 exists = os.path.isfile(filename)
#                 mode = 'a' if exists else 'w'
                
#                 print(f"\n--- 📝 Current File: {filename} ---")
                
#                 existing_grandchild_categories = []
                
#                 with open(filename, mode=mode, newline='', encoding='utf-8') as csv_file:
#                     writer = csv.DictWriter(csv_file, fieldnames=self.csv_headers)
#                     if not exists: writer.writeheader()

#                     links = self._get_product_links_from_category(cat_info)
#                     if not links:
#                         print(f"  🤷 No links found for category '{cat_info['name']}'. Skipping.")
#                         continue

#                     total_links = len(links)
#                     print(f"  📦 Total Links Found: {total_links}. Filtering for New Products...")
                    
#                     new_scraped = 0
#                     duplicates_skipped = 0

#                     for idx, link in enumerate(links, 1):
#                         p, vs = self._scrape_product_detail(link, cat_info, existing_grandchild_categories)
                        
#                         if p is None:
#                             if not vs:
#                                 duplicates_skipped += 1
#                         else:
#                             new_scraped += 1
#                             first_row = p.copy()
#                             if vs:
#                                 first_row.update(vs[0]) 
#                             writer.writerow(first_row)
                            
#                             for v in vs[1:]:
#                                 writer.writerow(v) 
                            
#                             csv_file.flush() 

#                         print(f"  [{idx}/{total_links}] [New: {new_scraped} | Skip: {duplicates_skipped}] Processing Link: {link}")

#             print("\n🎉 Alhamdulillah! Scraping Complete.")
#         finally:
#             self.driver_manager.quit_driver()

# if __name__ == "__main__":
#     to_run = [
#         {'name': 'Home & Living', 'hhc_main_category_slug': 'home-living'},
#         {'name': 'Toys & Games', 'hhc_main_category_slug': 'toys-games'},
#     ]
#     HHCScraper(headless=False).run(to_run)

# 📂 hhc_scraper.py
# PocketValue HHC Scraper v2.1 - Enterprise Edition
# Fixes: Zero-size CSV header bug, Login config integration, Review queue deduplication

import time
import re
import csv
import itertools
import random
import os
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
from bs4 import BeautifulSoup

# Custom Modules
from config_loader import ConfigLoader
from chrome_driver_handler import WebDriverManager
import scraper_utils as utils
from dotenv import load_dotenv

load_dotenv()

# ================================================================
# 🖼️ MEDIA EXTRACTOR (Helper function)
# ================================================================
def extract_unique_media(driver):
    images = []
    videos = []
    try:
        soup = BeautifulSoup(driver.page_source, 'lxml')
        img_elements = soup.select("div.product-main-1 .slick-slide:not(.slick-cloned) img")
        images = list(dict.fromkeys([utils.get_high_res_image(img.get('src')) for img in img_elements if img.get('src')]))
        
        vid_elements = soup.select("div.slider-image video, video[src]")
        for vid in vid_elements:
            src = vid.get('src')
            if src and src.endswith(".mp4"):
                videos.append(src)
                
        videos = list(dict.fromkeys(videos))
    except Exception as e:
        print(f"      ⚠️ Failed to extract media: {e}")
    return images, videos


# ================================================================
# 🕷️ MAIN SCRAPER CLASS
# ================================================================
class HHCScraper:
    def __init__(self, headless=False, site_name='hhc', output_file_prefix="hhc_category_"):
        self.config_loader = ConfigLoader()
        self.site_config = self.config_loader.get_site_config(site_name)
        self.driver_manager = WebDriverManager(headless=headless)
        self.driver = self.driver_manager.get_driver()
        self.wait = WebDriverWait(self.driver, 20)
        self.short_wait = WebDriverWait(self.driver, 5)
        self.output_file_prefix = output_file_prefix 
        self.processed_titles = set()
        
        # CSV Headers (includes confidence & review)
        self.csv_headers = [
            "title", "slug", "videoUrl", "description", "brand", "categories", "specifications", "shippingAndReturns",
            "rating", "isBestSeller", "isNewArrival", "isFeatured", "isOnDeal",
            "variant_name", "variant_sku", "variant_price", "variant_salePrice", "variant_stock", "variant_inStock",
            "variant_images", "variant_weight", "variant_height", "variant_width", "variant_depth",
            "attribute1_name", "attribute1_value", "attribute2_name", "attribute2_value", "attribute3_name", "attribute3_value",
            "confidence_score", "needs_review"
        ]

        self.category_filename = "pocketvalue_import_categories.csv"
        self.category_headers = ["name", "slug", "parent_slug", "image_url"]
        self.written_categories = set()
        
        self._init_category_csv()
        print(f"HHCScraper initialized for site: {site_name}")

    # ----------------------------------------------------------------
    # 📂 CATEGORY CSV MANAGER
    # ----------------------------------------------------------------
    def _init_category_csv(self):
        exists = os.path.isfile(self.category_filename)
        if exists:
            try:
                with open(self.category_filename, mode='r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if row.get('slug'):
                            self.written_categories.add(row['slug'])
            except Exception as e:
                print(f"⚠️ Failed to read category history: {e}")
        else:
            with open(self.category_filename, mode='w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(self.category_headers)

    def _write_category_to_csv(self, name, slug, parent_slug=""):
        if slug in self.written_categories:
            return
        
        try:
            with open(self.category_filename, mode='a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([name, slug, parent_slug, ""])
            self.written_categories.add(slug)
            print(f"      📁 [Category CSV] Saved: '{name}' (Slug: {slug} | Parent: {parent_slug})")
        except Exception as e:
            print(f"⚠️ Failed to write category to CSV: {e}")

    # ----------------------------------------------------------------
    # 📖 RESUME / DEDUPLICATION LOGIC (FIXED for Review Queue)
    # ----------------------------------------------------------------
    def _load_titles_for_current_category(self, main_filename, review_filename=None):
        """
        Loads titles from both Main and Review CSVs to prevent duplicates across runs.
        """
        self.processed_titles = set()
        files_to_read = [main_filename]
        if review_filename and os.path.isfile(review_filename):
            files_to_read.append(review_filename)
        
        for filename in files_to_read:
            if os.path.isfile(filename):
                print(f"🔍 Checking file: '{filename}' for Resume data...")
                try:
                    with open(filename, mode='r', encoding='utf-8') as f:
                        reader = csv.DictReader(f)
                        count = 0
                        for row in reader:
                            if row.get('title'):
                                self.processed_titles.add(row['title'])
                                count += 1
                        print(f"✅ Resume Ready: Found {count} products in '{filename}'.")
                except Exception as e:
                    print(f"⚠️ Could not read file: {e}")

    # ----------------------------------------------------------------
    # 🖱️ UI HELPERS
    # ----------------------------------------------------------------
    def _highlight_and_scroll(self, element, color='red', scroll=True):
        try:
            if scroll:
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});", element)
                time.sleep(0.3)
            self.driver.execute_script(f"arguments[0].style.border='4px solid {color}'; arguments[0].style.boxShadow='0px 0px 10px {color}';", element)
        except:
            pass

    def _handle_cookie_consent(self):
        try:
            cookie_btn = self.short_wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.ok-button")))
            cookie_btn.click()
            print("   -> Dismissed cookie consent modal.")
        except:
            pass

    # ----------------------------------------------------------------
    # 🔐 LOGIN HANDLER (FIXED: Uses Config Selectors)
    # ----------------------------------------------------------------
    def _login(self):
        login_url = self.site_config['base_url'] + self.site_config['login']['url']
        self.driver.get(login_url)
        try:
            original_window = self.driver.current_window_handle
            
            time.sleep(2)
            self._handle_cookie_consent()
            
            # 1. Main page pe 'Continue with HHC' button click
            continue_btn = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "div.log-in-box button")))
            self.driver.execute_script("arguments[0].click();", continue_btn)
            print("   -> Clicked 'Continue with HHC'. Waiting for popup window...")
            
            # 2. Popup window handle
            self.wait.until(lambda d: len(d.window_handles) > 1)
            for handle in self.driver.window_handles:
                if handle != original_window:
                    self.driver.switch_to.window(handle)
                    break
            
            print("   -> Switched to popup window. Executing multi-step credentials...")
            
            # 3. Credentials (Read from Config, Fallback to Hardcoded if missing)
            email_val = os.getenv("HHC_EMAIL") or "alimalikmuhammad440@gmail.com"
            password_val = os.getenv("HHC_PASSWORD") or "H#cali$$$1"
            
            # Email Step
            email_selector = self.site_config['login'].get('email_selector', 'input#email')
            email_field = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, email_selector)))
            email_field.send_keys(email_val)
            
            # Next Button (Email submit) - Usually standard, keeping fallback safe
            try:
                next_btn = self.driver.find_element(By.CSS_SELECTOR, "form button[type='submit']")
            except:
                next_btn = self.driver.find_element(By.CSS_SELECTOR, self.site_config['login'].get('submit_button_selector', 'button[type="submit"]'))
            self.driver.execute_script("arguments[0].click();", next_btn)
            print("   -> Email submitted. Waiting for password stage...")
            
            # Password Step
            password_selector = self.site_config['login'].get('password_selector', 'input#password')
            password_field = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, password_selector)))
            password_field.send_keys(password_val)
            
            # Signin Button (Password submit) - Specific to popup UI, keeping fallback
            try:
                signin_btn = self.driver.find_element(By.CSS_SELECTOR, "div.mt-6 button[type='submit']")
            except:
                signin_btn = self.driver.find_element(By.CSS_SELECTOR, self.site_config['login'].get('submit_button_selector', 'button[type="submit"]'))
            self.driver.execute_script("arguments[0].click();", signin_btn)
            print("   -> Password submitted. Waiting for redirection...")
            
            time.sleep(5) 
            self.driver.switch_to.window(original_window)
            
            self.wait.until(EC.url_contains("dashboard"))
            print("✅ Login Successful. Pinned to main dashboard.")
        except TimeoutException:
            print("❌ Login Failed. Dashboard page load nahi hui.")
            raise

    # ----------------------------------------------------------------
    # 📄 PRODUCT LINKS COLLECTOR
    # ----------------------------------------------------------------
    def _get_product_links_from_category(self, category_info):
        cat_name = category_info['name'] 
        main_cat_slug = category_info.get('hhc_main_category_slug') 
        sub_cat_slug = category_info.get('hhc_sub_category_slug') 

        product_card_selector = self.site_config['category_pages']['product_card_selector']
        product_link_selector = self.site_config['category_pages']['product_link_in_card_selector']
        all_product_links = set()

        if sub_cat_slug:
            base_url = f"{self.site_config['base_url']}/en/collections?category={main_cat_slug}&&subcategory={sub_cat_slug}"
        else:
            base_url = f"{self.site_config['base_url']}/en/collections?category={main_cat_slug}"

        print(f"🚀 Category Shuru: {cat_name} (URL: {base_url})")
        self.driver.get(base_url)
        self._handle_cookie_consent()

        current_page = 1
        last_link_count = 0 
        
        while True:
            try:
                self.wait.until(EC.visibility_of_all_elements_located((By.CSS_SELECTOR, product_card_selector)))
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(1.5)
                
                try:
                    pagination_nav = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "nav.custome-pagination")))
                    p_items = pagination_nav.find_elements(By.CSS_SELECTOR, "li.page-item")
                    total_pages = p_items[-2].text.strip() if len(p_items) > 1 else "1"
                except TimeoutException:
                    total_pages = "1"

                soup = BeautifulSoup(self.driver.page_source, 'lxml')
                cards = soup.select(product_card_selector)

                for card in cards:
                    link = card.select_one(product_link_selector)
                    if link and link.get('href'):
                        all_product_links.add(self.site_config['base_url'] + link['href'])
                
                current_total = len(all_product_links)
                if current_total == last_link_count and current_page > 1:
                    print("  ⚠️ No new links found on this page. Moving to next category.")
                    break

                last_link_count = current_total
                left = int(total_pages) - current_page if total_pages.isdigit() else "???"
                print(f"  📄 [Category: {cat_name}] Page {current_page}/{total_pages} | Links Collected: {current_total} | [Left: {left}]")

                try:
                    next_li = self.driver.find_element(By.CSS_SELECTOR, "nav.custome-pagination ul.pagination li:last-child")
                    if "disabled" in next_li.get_attribute("class"):
                        print("  ✅ Reached the last page.")
                        break
                    
                    next_btn = self.wait.until(EC.element_to_be_clickable(next_li.find_element(By.TAG_NAME, "a")))
                    self._highlight_and_scroll(next_btn, color='blue', scroll=False)
                    self.driver.execute_script("arguments[0].click();", next_btn)
                    
                    current_page += 1

                except (NoSuchElementException, StaleElementReferenceException):
                    print("  ✅ Next button not found. Assuming it's the last page.")
                    break
            except TimeoutException:
                print("  ❌ Timeout while loading category page. Moving on.")
                break
            
        return list(all_product_links)

    # ----------------------------------------------------------------
    # 🔍 PRODUCT DETAIL SCRAPER
    # ----------------------------------------------------------------
    def _scrape_product_detail(self, product_url, original_hhc_category_info, existing_grandchild_categories):
        max_retries = 2
        for retry_count in range(max_retries):
            try:
                self.driver.get(product_url)
                title_el = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "h2.name")))

                parent_data = {}
                self._highlight_and_scroll(title_el, color='red')
                
                raw_title = title_el.text.strip()
                clean_title = utils.clean_product_title(raw_title)

                if clean_title in self.processed_titles and clean_title != "Unknown":
                    print(f"    ⏩ Skipped (Already in CSV): {clean_title[:35]}...")
                    return None, []

                parent_data['title'] = clean_title
                parent_data['slug'] = utils.create_slug(clean_title)

                # Brand
                try:
                    brand_el = self.driver.find_element(By.CSS_SELECTOR, "div.right-sidebar-box div.vendor-name h5")
                    self._highlight_and_scroll(brand_el, color='orange')
                    parent_data['brand'] = brand_el.text.strip()
                except NoSuchElementException:
                    parent_data['brand'] = "Generic"

                # Description & Specs
                try:
                    desc_el = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "div.tab-pane.show.active")))
                    self._highlight_and_scroll(desc_el, color='yellow', scroll=True)
                    
                    desc_html = desc_el.get_attribute("innerHTML")
                    parent_data['description'] = BeautifulSoup(desc_html, 'lxml').get_text(separator=' ', strip=True)
                    parent_data['specifications'] = utils.generate_specifications(clean_title, desc_html)
                except TimeoutException:
                    parent_data['description'] = f"High quality {clean_title}."
                    parent_data['specifications'] = "Premium Quality | Durable Build"

                # 🧠 NEW CLASSIFICATION ENGINE
                try:
                    (grandchild_name, grandchild_slug, parent_slug, child_slug, 
                     confidence_score, needs_review) = utils.resolve_grandchild_category_ai(
                        product_title=clean_title,
                        description=parent_data['description'],
                        existing_categories=existing_grandchild_categories,
                        fallback_hhc_slug=original_hhc_category_info.get('hhc_main_category_slug', 'groceries')
                    )
                except Exception as e:
                    print(f"    ❌ Classification engine error: {e}. Using fallback.")
                    grandchild_name = "Other"
                    grandchild_slug = "other"
                    parent_slug = "uncategorized"
                    child_slug = "miscellaneous"
                    confidence_score = 0.0
                    needs_review = True

                parent_data['confidence_score'] = round(confidence_score, 4)
                parent_data['needs_review'] = "TRUE" if needs_review else "FALSE"
                parent_data['categories'] = grandchild_slug

                # Write to category CSV (if confidence > 0)
                if confidence_score > 0.0:
                    parent_display_name = parent_slug.replace('-', ' ').title()
                    self._write_category_to_csv(name=parent_display_name, slug=parent_slug, parent_slug="")
                    child_display_name = child_slug.replace('-', ' ').title()
                    self._write_category_to_csv(name=child_display_name, slug=child_slug, parent_slug=parent_slug)
                    self._write_category_to_csv(name=grandchild_name, slug=grandchild_slug, parent_slug=child_slug)

                # Media Extraction
                images, videos = extract_unique_media(self.driver)
                all_images_str = ",".join(images)
                parent_data['videoUrl'] = ",".join(videos)
                
                parent_data.update({
                    "rating": round(random.uniform(4.2, 4.9), 1),
                    "isNewArrival": "TRUE",
                    "isBestSeller": "TRUE",
                    "isFeatured": "FALSE",
                    "isOnDeal": "TRUE"
                })

                # ----------------------------------------------------------------
                # VARIANT EXTRACTION (Unchanged)
                # ----------------------------------------------------------------
                variants_to_write = []
                v_containers = self.driver.find_elements(By.CSS_SELECTOR, "div.product-package")
                valid_groups, group_meta = [], []

                for container in v_containers:
                    try:
                        vt_el = container.find_element(By.CSS_SELECTOR, "div.product-title h4")
                        btns = container.find_elements(By.CSS_SELECTOR, "ul.select-package li button")
                        if btns:
                            valid_groups.append(btns)
                            group_meta.append({"name": vt_el.text.strip().split(":")[0].strip().title(), "title_el": vt_el})
                    except NoSuchElementException:
                        continue

                if not valid_groups:
                    v_d = {}
                    p_el = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "h3.theme-color.price")))
                    self._highlight_and_scroll(p_el, color='purple')
                    hhc_price = utils.clean_price_string(p_el.text)
                    
                    v_d['variant_salePrice'] = hhc_price
                    v_d['variant_price'] = hhc_price
                    
                    try:
                        info_box = self.driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
                        self._highlight_and_scroll(info_box, color='magenta', scroll=False)
                        stock = info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text
                        stock_match = re.search(r'\d+', stock)
                        v_d['variant_stock'] = stock_match.group(0) if stock_match else "0"
                    except NoSuchElementException:
                        v_d['variant_stock'] = "0"

                    v_d.update({
                        'variant_inStock': "TRUE" if int(v_d.get('variant_stock', 0)) > 0 else "FALSE",
                        'variant_name': "Standard",
                        'variant_sku': f"PV-HHC-{parent_data['slug'][:10]}-STD",
                        'variant_images': all_images_str
                    })
                    variants_to_write.append(v_d)
                else:
                    combinations = list(itertools.product(*valid_groups))
                    is_first = True
                    for combo in combinations:
                        v_d, attrs = {}, []
                        for i, btn in enumerate(combo):
                            self.driver.execute_script("arguments[0].click();", btn)
                            self._highlight_and_scroll(btn, color='magenta', scroll=False)
                            attrs.append((group_meta[i]["name"], self._determine_variant_value(btn, group_meta[i]["title_el"])))
                        
                        time.sleep(0.5) 
                        p_el = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "h3.theme-color.price")))
                        self._highlight_and_scroll(p_el, color='purple', scroll=False)
                        hhc_p = utils.clean_price_string(p_el.text)
                        
                        v_d['variant_salePrice'] = hhc_p
                        v_d['variant_price'] = hhc_p

                        try:
                            info_box = self.driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
                            self._highlight_and_scroll(info_box, color='magenta', scroll=False)
                            stock = info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text
                            stock_match = re.search(r'\d+', stock)
                            v_d['variant_stock'] = stock_match.group(0) if stock_match else "0"
                        except NoSuchElementException:
                            v_d['variant_stock'] = "0"

                        try:
                            active_img_el = self.driver.find_element(By.CSS_SELECTOR, "div.product-main-1 .slick-current img")
                            active_img_url = utils.get_high_res_image(active_img_el.get_attribute("src"))
                        except:
                            active_img_url = images[0] if images else ""

                        vn = " / ".join([v for k,v in attrs])
                        v_d.update({
                            'variant_inStock': "TRUE" if int(v_d.get('variant_stock', 0)) > 0 else "FALSE",
                            'variant_name': vn,
                            'variant_sku': f"PV-HHC-{parent_data['slug'][:8]}-{utils.create_slug(vn)}"
                        })
                        v_d['variant_images'] = all_images_str if is_first else active_img_url

                        for idx, (n, v) in enumerate(attrs[:3]):
                            v_d[f'attribute{idx+1}_name'], v_d[f'attribute{idx+1}_value'] = n, v
                        
                        variants_to_write.append(v_d)
                        is_first = False

                self.processed_titles.add(clean_title)
                return parent_data, variants_to_write
            
            except TimeoutException:
                print(f"    ❌ Timeout on attempt {retry_count + 1} for URL: {product_url}")
                if retry_count == max_retries - 1:
                    return None, []
                time.sleep(3) 
            except Exception as e:
                print(f"    ❌ An error occurred scraping {product_url}: {e}")
                return None, []
        return None, []

    # ----------------------------------------------------------------
    # 🔧 HELPER: Determine variant value
    # ----------------------------------------------------------------
    def _determine_variant_value(self, button, header_element):
        val = button.text.strip()
        if val:
            return val
        val = button.get_attribute("title")
        if val:
            return val.strip()
        btn_id = button.get_attribute("id")
        if btn_id:
            return btn_id.replace("color-", "").replace("size-", "").replace("-", " ").title()
        header_text = header_element.text.strip()
        if ":" in header_text:
            return header_text.split(":", 1)[1].strip()
        return "Unknown"

    # ----------------------------------------------------------------
    # 🚀 MAIN RUNNER (FIXED: Header, Login, and Review Dedup)
    # ----------------------------------------------------------------
    def run(self, categories_to_scrape):
        try:
            self._login()
            
            for cat_info in categories_to_scrape:
                clean_name = re.sub(r'[^a-zA-Z0-9\s]', '', cat_info['name']).replace(' ', '_')
                main_filename = f"{self.output_file_prefix}{clean_name}.csv"
                review_filename = f"{self.output_file_prefix}{clean_name}_review.csv"
                
                # ✅ FIXED: Load titles from BOTH main and review files to prevent duplicates
                self._load_titles_for_current_category(main_filename, review_filename)
                
                # ✅ FIXED: Check if file exists AND has content (> 0 bytes)
                main_exists = os.path.isfile(main_filename) and os.path.getsize(main_filename) > 0
                review_exists = os.path.isfile(review_filename) and os.path.getsize(review_filename) > 0
                
                print(f"\n--- 📝 Main File: {main_filename} | Review File: {review_filename} ---")
                
                existing_grandchild_categories = []
                
                with open(main_filename, mode='a' if main_exists else 'w', newline='', encoding='utf-8') as main_csv, \
                     open(review_filename, mode='a' if review_exists else 'w', newline='', encoding='utf-8') as review_csv:
                    
                    main_writer = csv.DictWriter(main_csv, fieldnames=self.csv_headers)
                    review_writer = csv.DictWriter(review_csv, fieldnames=self.csv_headers)
                    
                    if not main_exists:
                        main_writer.writeheader()
                    if not review_exists:
                        review_writer.writeheader()

                    links = self._get_product_links_from_category(cat_info)
                    if not links:
                        print(f"  🤷 No links found for category '{cat_info['name']}'. Skipping.")
                        continue

                    total_links = len(links)
                    print(f"  📦 Total Links Found: {total_links}. Filtering for New Products...")
                    
                    new_scraped = 0
                    duplicates_skipped = 0

                    for idx, link in enumerate(links, 1):
                        p, vs = self._scrape_product_detail(link, cat_info, existing_grandchild_categories)
                        
                        if p is None:
                            if not vs:
                                duplicates_skipped += 1
                            continue
                        
                        new_scraped += 1
                        first_row = p.copy()
                        if vs:
                            first_row.update(vs[0])
                        
                        if p.get('needs_review') == "TRUE":
                            target_writer = review_writer
                        else:
                            target_writer = main_writer
                        
                        target_writer.writerow(first_row)
                        
                        for v in vs[1:]:
                            target_writer.writerow(v)
                        
                        main_csv.flush()
                        review_csv.flush()

                        print(f"  [{idx}/{total_links}] [New: {new_scraped} | Skip: {duplicates_skipped}] Processing Link: {link}")

            print("\n🎉 Alhamdulillah! Scraping Complete.")
        finally:
            self.driver_manager.quit_driver()

# ================================================================
# 🧪 LOCAL TESTING (Optional)
# ================================================================
if __name__ == "__main__":
    to_run = [
        {'name': 'Home & Living', 'hhc_main_category_slug': 'home-living'},
        {'name': 'Toys & Games', 'hhc_main_category_slug': 'toys-games'},
    ]
    HHCScraper(headless=False).run(to_run)