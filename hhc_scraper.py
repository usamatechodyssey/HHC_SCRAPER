
# hhc_scraper.py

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

# Load variables from .env file
load_dotenv()

CATEGORY_MAP = {
    "fashion-apparel": "women-fashion",
    "women-s-fashion": "women-fashion",
    "handbags-clutches": "women-fashion",
    "gloves": "women-fashion",
    "men-s-fashion": "men-fashion",
    "travel-outdoor": "men-fashion",
    "luggage-suitcases": "men-fashion",
    "backpacks-duffel-bags": "men-fashion",
    "travel-accessories": "men-fashion",
    "camping-gear": "men-fashion",
    "sports-equipment": "men-fashion",
    "fitness-gear": "men-fashion",
    "kids-baby-wear": "kids-toys",
    "toys-games": "kids-toys",
    "educational-creative": "kids-toys",
    "indoor-games": "kids-toys",
    "outdoor-sports-toys": "kids-toys",
    "stuff-toys": "kids-toys",
    "baby-kids-accessories": "kids-toys",
    "safety-care": "kids-toys",
    "dolls-action-figures": "kids-toys",
    "dolls-doll-houses": "kids-toys",
    "health-beauty": "beauty-health",
    "beauty-cosmetics": "beauty-health",
    "skincare": "beauty-health",
    "haircare": "beauty-health",
    "personal-care": "beauty-health",
    "health-wellness": "beauty-health",
    "home-living": "home-lifestyle",
    "furniture": "home-lifestyle",
    "home-decor": "home-lifestyle",
    "bedding-linen": "home-lifestyle",
    "kitchen-dining": "home-lifestyle",
    "cleaning-organization": "home-lifestyle",
    "events-gifting": "home-lifestyle",
    "party-decorations": "home-lifestyle",
    "gift-wrapping-boxes": "home-lifestyle",
    "wedding-favors-decor": "home-lifestyle",
    "personalized-gifts": "home-lifestyle",
    "seasonal-items": "home-lifestyle",
    "tools-diy": "home-lifestyle",
    "power-tools": "home-lifestyle",
    "hand-tools": "home-lifestyle",
    "paint-renovation": "home-lifestyle",
    "electrical-supplies": "home-lifestyle",
    "plumbing-fixtures": "home-lifestyle",
    "gardening-tools": "home-lifestyle",
    "islamic-cultural": "home-lifestyle",
    "islamic-essentials": "home-lifestyle",
    "electronics-appliances": "electronics",
    "gadgets": "electronics",
    "cameras-photography": "electronics",
    "mobile-accessories": "electronics",
    "computers-laptops": "electronics",
    "home-appliances": "electronics",
    "audio-entertainment": "electronics",
    "groceries": "grocery-pets",
    "baking-cooking": "grocery-pets",
    "pets-animals": "grocery-pets",
    "pet-food": "grocery-pets",
    "pet-toys-beds": "grocery-pets",
    "grooming-products": "grocery-pets",
    "bird-cages-feeders": "grocery-pets",
    "livestock-feed-supplements": "grocery-pets",
    "automotive": "automotive",
    "car-accessories": "automotive",
    "motorbike-accessories": "automotive",
    "oils-lubricants": "automotive",
    "car-electronics": "automotive",
    "vehicle-cleaning-supplies": "automotive",
    "books-stationery": "stationery-books",
    "academic-books": "stationery-books",
    "novels-literature": "stationery-books",
    "office-supplies": "stationery-books",
    "art-craft-materials": "stationery-books",
    "diaries-journals": "stationery-books",
}

class HHCScraper:
    def __init__(self, headless=False, site_name='hhc', output_file_prefix="hhc_category_"):
        self.config_loader = ConfigLoader()
        self.site_config = self.config_loader.get_site_config(site_name)
        self.driver_manager = WebDriverManager(headless=headless)
        self.driver = self.driver_manager.get_driver()
        # WebDriverWait ka time 20 seconds rakha hai, jo aam tor par kaafi hota hai.
        self.wait = WebDriverWait(self.driver, 20)
        self.short_wait = WebDriverWait(self.driver, 5) # <-- BADLAO: Chote waits ke liye
        self.output_file_prefix = output_file_prefix 
        self.processed_titles = set()
        
        self.csv_headers = [
            "title", "slug", "videoUrl", "description", "brand", "categories", "specifications", "shippingAndReturns",
            "rating", "isBestSeller", "isNewArrival", "isFeatured", "isOnDeal",
            "variant_name", "variant_sku", "variant_price", "variant_salePrice", "variant_stock", "variant_inStock",
            "variant_images", "variant_weight", "variant_height", "variant_width", "variant_depth",
            "attribute1_name", "attribute1_value", "attribute2_name", "attribute2_value", "attribute3_name", "attribute3_value"
        ]
        print(f"HHCScraper initialized for site: {site_name}")

    def _load_titles_for_current_category(self, filename):
        self.processed_titles = set()
        if os.path.isfile(filename):
            print(f"🔍 Checking file: '{filename}' for Resume data...")
            try:
                with open(filename, mode='r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if row.get('title'):
                            self.processed_titles.add(row['title'])
                print(f"✅ Resume Ready: Found {len(self.processed_titles)} products in '{filename}'.")
            except Exception as e:
                print(f"⚠️ Could not read file: {e}")

    def _highlight_and_scroll(self, element, color='red', scroll=True):
        try:
            if scroll:
                # scrollIntoView ke baad thora sa wait element ke stable hone ke liye zaroori ho sakta hai
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});", element)
                time.sleep(0.3) # <-- Yahan 0.3 second ka chota wait aam taur par theek rehta hai.
            self.driver.execute_script(f"arguments[0].style.border='4px solid {color}'; arguments[0].style.boxShadow='0px 0px 10px {color}';", element)
        except: pass

    def _handle_cookie_consent(self):
        try:
            # yahan short_wait istemal kiya hai kyunke cookie banner ya to foran aata hai ya nahi.
            cookie_btn = self.short_wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.ok-button")))
            cookie_btn.click()
        except: pass

    def _login(self):
        login_url = self.site_config['base_url'] + self.site_config['login']['url']
        self.driver.get(login_url)
        try:
            email_field = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, self.site_config['login']['email_selector'])))
            email_field.send_keys(os.getenv("HHC_EMAIL"))
            password_field = self.driver.find_element(By.CSS_SELECTOR, self.site_config['login']['password_selector'])
            password_field.send_keys(os.getenv("HHC_PASSWORD"))
            submit_btn = self.driver.find_element(By.CSS_SELECTOR, self.site_config['login']['submit_button_selector'])
            self._highlight_and_scroll(submit_btn, color='green', scroll=False)
            self.driver.execute_script("arguments[0].click();", submit_btn)
            self.wait.until(EC.url_contains("dashboard"))
            print("✅ Login Successful.")
            self._handle_cookie_consent()
        except TimeoutException:
            print("❌ Login Failed. Dashboard page load nahi hui.")
            raise

    def _get_product_links_from_category(self, category_info):
        cat_name = category_info['name'] 
        main_cat_slug = category_info.get('hhc_main_category_slug') 

        product_card_selector = self.site_config['category_pages']['product_card_selector']
        product_link_selector = self.site_config['category_pages']['product_link_in_card_selector']
        all_product_links = set()

        base_url = f"{self.site_config['base_url']}/en/collections?category={main_cat_slug}"
        print(f"🚀 Category Shuru: {cat_name}")
        self.driver.get(base_url)
        self._handle_cookie_consent()

        current_page = 1
        last_link_count = 0 
        
        while True:
            try:
                # Wait for the product cards of the current page to be visible
                self.wait.until(EC.visibility_of_all_elements_located((By.CSS_SELECTOR, product_card_selector)))

                # Scroll to the bottom to make sure pagination is in view
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                
                # Wait for pagination to be visible to get total pages
                try:
                    pagination_nav = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "nav.custome-pagination")))
                    p_items = pagination_nav.find_elements(By.CSS_SELECTOR, "li.page-item")
                    total_pages = p_items[-2].text.strip() if len(p_items) > 1 else "1"
                except TimeoutException:
                    total_pages = "1" # Agar pagination nahi hai to 1 page hai

                soup = BeautifulSoup(self.driver.page_source, 'lxml')
                cards = soup.select(product_card_selector)
                for card in cards:
                    link = card.select_one(product_link_selector)
                    if link and link.get('href'):
                        all_product_links.add(self.site_config['base_url'] + link['href'])
                
                current_total = len(all_product_links)
                if current_total == last_link_count and current_page > 1:
                    print("  ⚠️ No new links found on this page. Moving to next category.")
                    break # Agar naye links na milen to loop tor dein

                last_link_count = current_total
                left = int(total_pages) - current_page if total_pages.isdigit() else "???"
                print(f"  📄 [Category: {cat_name}] Page {current_page}/{total_pages} | Links Collected: {current_total} | [Left: {left}]")

                try:
                    next_li = self.driver.find_element(By.CSS_SELECTOR, "nav.custome-pagination ul.pagination li:last-child")
                    if "disabled" in next_li.get_attribute("class"):
                        print("  ✅ Reached the last page.")
                        break # Last page hai
                    
                    next_btn = self.wait.until(EC.element_to_be_clickable(next_li.find_element(By.TAG_NAME, "a")))
                    self._highlight_and_scroll(next_btn, color='blue', scroll=False)
                    self.driver.execute_script("arguments[0].click();", next_btn)
                    
                    current_page += 1
                    # <-- BADLAO: yahan `time.sleep` hata diya gaya hai. Agla loop khud hi wait karega.

                except (NoSuchElementException, StaleElementReferenceException):
                    print("  ✅ Next button not found. Assuming it's the last page.")
                    break # Next button nahi mila
            except TimeoutException:
                print("  ❌ Timeout while loading category page. Moving on.")
                break # Page load hi nahi hua
            
        return list(all_product_links)

    def _scrape_product_detail(self, product_url, original_hhc_category_info, our_main_categories_slugs):
        max_retries = 2
        for retry_count in range(max_retries):
            try:
                self.driver.get(product_url)
                # <-- BADLAO: time.sleep(2) hata kar, title ke load hone ka intezar kiya gaya hai.
                title_el = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "h2.name")))

                parent_data = {}
                self._highlight_and_scroll(title_el, color='red')
                title = title_el.text.strip()
                
                if title in self.processed_titles and title != "Unknown":
                    print(f"    ⏩ Skipped (Already in CSV): {title[:35]}...")
                    return None, []

                parent_data['title'] = title
                parent_data['slug'] = utils.create_slug(title)

                try:
                    brand_el = self.driver.find_element(By.CSS_SELECTOR, "div.right-sidebar-box div.vendor-name h5")
                    self._highlight_and_scroll(brand_el, color='orange')
                    parent_data['brand'] = brand_el.text.strip()
                except NoSuchElementException: parent_data['brand'] = "Generic"

                try:
                    desc_el = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "div.tab-pane.show.active")))
                    self._highlight_and_scroll(desc_el, color='yellow', scroll=True)
                    
                    inner_headers = desc_el.find_elements(By.CSS_SELECTOR, "strong, h2, h3, h4, b")
                    for h in inner_headers[:10]:
                        self.driver.execute_script("arguments[0].style.border='2px solid cyan';", h)

                    desc_html = desc_el.get_attribute("innerHTML")
                    parent_data['description'] = BeautifulSoup(desc_html, 'lxml').get_text(separator=' ', strip=True)
                    parent_data['specifications'] = utils.generate_specifications(title, desc_html)
                except TimeoutException:
                    parent_data['description'] = f"High quality {title}."
                    parent_data['specifications'] = "Premium Quality"

                ai_cat = utils.classify_category_with_ai(title, parent_data['description'], our_main_categories_slugs)
                parent_data['categories'] = ai_cat if ai_cat else CATEGORY_MAP.get(original_hhc_category_info.get('hhc_main_category_slug'), "uncategorized")

                img_els = self.driver.find_elements(By.CSS_SELECTOR, "div.product-main-1 .slick-slide:not(.slick-cloned) img")
                images = list(dict.fromkeys([utils.get_high_res_image(img.get_attribute('src')) for img in img_els if img.get_attribute('src')]))
                all_images_str = ",".join(images)
                
                parent_data.update({"rating": round(random.uniform(4.2, 4.9), 1), "isNewArrival": "TRUE", "isBestSeller": "TRUE", "isFeatured": "FALSE", "isOnDeal": "TRUE"})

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
                    except NoSuchElementException: continue

                if not valid_groups:
                    v_d = {}
                    p_el = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "h3.theme-color.price")))
                    self._highlight_and_scroll(p_el, color='purple')
                    hhc_price = utils.clean_price_string(p_el.text)
                    
                    v_d['variant_salePrice'] = hhc_price + 300
                    v_d['variant_price'] = v_d['variant_salePrice'] + utils.calculate_dynamic_profit(hhc_price)
                    
                    try:
                        info_box = self.driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
                        self._highlight_and_scroll(info_box, color='magenta', scroll=False)
                        stock = info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text
                        stock_match = re.search(r'\d+', stock)
                        v_d['variant_stock'] = stock_match.group(0) if stock_match else "0"
                    except NoSuchElementException: v_d['variant_stock'] = "0"

                    v_d.update({'variant_inStock': "TRUE" if int(v_d.get('variant_stock', 0)) > 0 else "FALSE", 'variant_name': "Standard", 'variant_sku': f"PV-HHC-{parent_data['slug'][:10]}-STD", 'variant_images': all_images_str})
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
                        
                        # <-- BADLAO: time.sleep(2) hata kar price ke update hone ka wait kiya. Yeh thora mushkil ho sakta hai.
                        # Hum assume karte hain ke click ke foran baad price update ho jati hai, agar na ho to yahan explicit wait lagana parega.
                        time.sleep(0.5) # Chota sa pause AJAX update ke liye.
                        p_el = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "h3.theme-color.price")))
                        self._highlight_and_scroll(p_el, color='purple', scroll=False)
                        hhc_p = utils.clean_price_string(p_el.text)
                        
                        v_d['variant_salePrice'] = hhc_p + 300
                        v_d['variant_price'] = v_d['variant_salePrice'] + utils.calculate_dynamic_profit(hhc_p)

                        try:
                            info_box = self.driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
                            self._highlight_and_scroll(info_box, color='magenta', scroll=False)
                            stock = info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text
                            stock_match = re.search(r'\d+', stock)
                            v_d['variant_stock'] = stock_match.group(0) if stock_match else "0"
                        except NoSuchElementException: v_d['variant_stock'] = "0"

                        vn = " / ".join([v for k,v in attrs])
                        v_d.update({'variant_inStock': "TRUE" if int(v_d.get('variant_stock', 0)) > 0 else "FALSE", 'variant_name': vn, 'variant_sku': f"PV-HHC-{parent_data['slug'][:8]}-{utils.create_slug(vn)}"})
                        v_d['variant_images'] = all_images_str if is_first else (images[0] if images else "")

                        for idx, (n, v) in enumerate(attrs[:3]):
                            v_d[f'attribute{idx+1}_name'], v_d[f'attribute{idx+1}_value'] = n, v
                        
                        variants_to_write.append(v_d)
                        is_first = False

                self.processed_titles.add(title)
                return parent_data, variants_to_write
            
            except TimeoutException:
                print(f"    ❌ Timeout on attempt {retry_count + 1} for URL: {product_url}")
                if retry_count == max_retries - 1: return None, []
                time.sleep(3) # Retry se pehle chota sa wait
            except Exception as e:
                print(f"    ❌ An error occurred scraping {product_url}: {e}")
                return None, []
        return None, []

    def _determine_variant_value(self, button, header_element):
        val = button.text.strip()
        if val: return val
        val = button.get_attribute("title")
        if val: return val.strip()
        btn_id = button.get_attribute("id")
        if btn_id: return btn_id.replace("color-", "").replace("size-", "").replace("-", " ").title()
        header_text = header_element.text.strip()
        if ":" in header_text: return header_text.split(":", 1)[1].strip()
        return "Unknown"

    def run(self, categories_to_scrape):
        try:
            self._login()
            our_slugs = list(set(CATEGORY_MAP.values()))
            
            for cat_info in categories_to_scrape:
                clean_name = re.sub(r'[^a-zA-Z0-9\s]', '', cat_info['name']).replace(' ', '_')
                filename = f"{self.output_file_prefix}{clean_name}.csv"
                
                self._load_titles_for_current_category(filename)
                
                exists = os.path.isfile(filename)
                mode = 'a' if exists else 'w'
                
                print(f"\n--- 📝 Current File: {filename} ---")
                
                with open(filename, mode=mode, newline='', encoding='utf-8') as csv_file:
                    writer = csv.DictWriter(csv_file, fieldnames=self.csv_headers)
                    if not exists: writer.writeheader()

                    links = self._get_product_links_from_category(cat_info)
                    if not links:
                        print(f"  🤷 No links found for category '{cat_info['name']}'. Skipping.")
                        continue

                    total_links = len(links)
                    print(f"  📦 Total Links Found: {total_links}. Filtering for New Products...")
                    
                    new_scraped = 0
                    duplicates_skipped = 0

                    for idx, link in enumerate(links, 1):
                        p, vs = self._scrape_product_detail(link, cat_info, our_slugs)
                        
                        if p is None:
                            # Agar p None hai to iska matlab ya to product skip hua ya error aya
                            # _scrape_product_detail function ke andar pehle hi message print ho chuka hai.
                            if not vs: # Agar variants bhi khali hain to matlab product skip hua.
                                duplicates_skipped += 1
                        else:
                            new_scraped += 1
                            # Ek parent row banate hain
                            first_row = p.copy()
                            if vs:
                                first_row.update(vs[0]) # Pehle variant ka data parent row ke sath
                            writer.writerow(first_row)
                            
                            # Baqi variants ke liye, sirf variant ki maloomat likhte hain
                            for v in vs[1:]:
                                writer.writerow(v) # sirf variant data
                            
                            csv_file.flush() 

                        print(f"  [{idx}/{total_links}] [New: {new_scraped} | Skip: {duplicates_skipped}] Processing Link: {link}")
                        # <-- BADLAO: yahan `time.sleep` hata diya gaya hai, taake agla product foran scrape ho.

            print("\n🎉 Alhamdulillah! Scraping Complete.")
        finally:
            self.driver_manager.quit_driver()

if __name__ == "__main__":
    to_run = [
        {'name': 'Home & Living', 'hhc_main_category_slug': 'home-living'},
        {'name': 'Toys & Games', 'hhc_main_category_slug': 'toys-games'},
        {'name': 'Baby & Kids Accessories', 'hhc_main_category_slug': 'baby-kids-accessories'},
        {'name': 'Dolls & Action Figures', 'hhc_main_category_slug': 'dolls-action-figures'},
    ]
    for c in to_run: c['parent'] = CATEGORY_MAP.get(c.get('hhc_main_category_slug'), "uncategorized")
    # `headless=True` se browser background mein chalega aur thora tez hoga.
    # Agar aap browser dekhna chahte hain to isko `False` kar dein.
    HHCScraper(headless=True).run(to_run)