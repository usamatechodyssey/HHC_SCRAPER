
# import random
# import time
# import re
# import csv
# import itertools
# from selenium.webdriver.common.by import By
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# from selenium.common.exceptions import TimeoutException, NoSuchElementException
# from bs4 import BeautifulSoup # Description se HTML tags hatane ke liye

# # Custom Modules
# from config_loader import ConfigLoader
# from chrome_driver_handler import WebDriverManager
# import scraper_utils as utils

# # --- URLs TO TEST ---
# TEST_PRODUCT_URLS = [
#     "https://member.hhcdropshipping.com/en/product/the-bag-master-rectangular-shoulder-bag-stylish-durable-comfortable-and-spacious-for-everyday-use",
#     "https://member.hhcdropshipping.com/en/product/stylish-two-peice-a-printed-round-neck-half-sleeves-casual-tracksuit-amazing-and-trendy-t-shirt-and-trouser-for-men-and-boys-gym-part-shirt-and-jogging-track",
#     "https://member.hhcdropshipping.com/en/product/tab-washing-machine-cleaner-effervescent-detergent-tablets-deep-clean-for-washer-pipes-keeps-machine-fresh"
# ]

# # --- DARAZ CSV FORMAT HEADERS ---
# CSV_HEADERS = [
#     "title", "slug", "videoUrl", "description", "brand", "categories", "specifications", "shippingAndReturns",
#     "rating", "isBestSeller", "isNewArrival", "isFeatured", "isOnDeal",
#     "variant_name", "variant_sku", "variant_price", "variant_salePrice", "variant_stock", "variant_inStock",
#     "variant_images", "variant_weight", "variant_height", "variant_width", "variant_depth",
#     "attribute1_name", "attribute1_value", "attribute2_name", "attribute2_value", "attribute3_name", "attribute3_value"
# ]

# def highlight_and_scroll(driver, element, color='red', scroll=True):
#     try:
#         if scroll: driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});", element)
#         time.sleep(0.3)
#         driver.execute_script(f"arguments[0].style.border='3px solid {color}'; arguments[0].style.backgroundColor='rgba(255, 255,0, 0.2)';", element)
#     except: pass

# def extract_unique_media(driver):
#     images = []
#     videos = []
#     try:
#         img_elements = driver.find_elements(By.CSS_SELECTOR, "div.product-main-1 .slick-slide:not(.slick-cloned) img")
#         images = list(dict.fromkeys([utils.get_high_res_image(img.get_attribute('src')) for img in img_elements if img.get_attribute('src')]))
#     except: pass
#     try:
#         vid_elements = driver.find_elements(By.CSS_SELECTOR, "div.product-main-1 .slick-slide:not(.slick-cloned) video source, div.product-main-1 .slick-slide:not(.slick-cloned) video")
#         videos = list(dict.fromkeys([vid.get_attribute('src') for vid in vid_elements if vid.get_attribute('src')]))
#     except: pass
#     return images, videos

# def run_debug_test():
#     print("\n🔍 STARTING DEBUGGER (Daraz CSV Format)...")
    
#     config_loader = ConfigLoader()
#     site_config = config_loader.get_site_config('hhc')
#     driver_manager = WebDriverManager(headless=False)
#     driver = driver_manager.get_driver()
#     wait = WebDriverWait(driver, 15)

#     with open("debug_test_result.csv", mode='w', newline='', encoding='utf-8') as csv_file:
#         writer = csv.writer(csv_file)
#         writer.writerow(CSV_HEADERS)

#         try:
#             # --- LOGIN ---
#             print("\n🔑 Logging in...")
#             driver.get(site_config['base_url'] + site_config['login']['url'])
#             wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, site_config['login']['email_selector']))).send_keys("alimalikmuhammad440@gmail.com")
#             driver.find_element(By.CSS_SELECTOR, site_config['login']['password_selector']).send_keys("H#cali$$$1")
#             driver.execute_script("arguments[0].click();", driver.find_element(By.CSS_SELECTOR, site_config['login']['submit_button_selector']))
#             try:
#                 wait.until(EC.url_contains("dashboard"))
#                 print("✅ Login Successful.")
#             except: pass
#             time.sleep(2)
#             try: driver.execute_script("document.querySelector('button.ok-button').click();")
#             except: pass

#             # --- PROCESS URLS ---
#             for url in TEST_PRODUCT_URLS:
#                 print(f"\n{'-'*80}\n📦 ANALYZING: {url}\n{'-'*80}")
                
#                 driver.get(url)
#                 wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "h2.name")))
#                 time.sleep(3)

#                 # --- PARENT DATA EXTRACTION ---
#                 title_el = driver.find_element(By.CSS_SELECTOR, "h2.name")
#                 highlight_and_scroll(driver, title_el, color='red')
#                 title = title_el.text.strip()
#                 print(f"   -> Title: {title}")

#                 try:
#                     brand_el = driver.find_element(By.CSS_SELECTOR, "div.right-sidebar-box div.vendor-name h5")
#                     highlight_and_scroll(driver, brand_el, color='orange')
#                     brand = brand_el.text.strip()
#                 except: brand = "Generic"
#                 print(f"   -> Brand: {brand}")
                
#                 # --- DESCRIPTION FIX ---
#                 try:
#                     desc_el_html = driver.find_element(By.CSS_SELECTOR, "div.tab-pane.show.active").get_attribute("innerHTML")
#                     soup = BeautifulSoup(desc_el_html, 'lxml')
#                     description = soup.get_text(separator=' ', strip=True) # HTML tags remove ho jayenge
#                 except: description = f"High quality {title}."

#                 images, videos = extract_unique_media(driver)
#                 all_images_str = ",".join(images)
#                 all_videos_str = ",".join(videos)
                
#                 # Parent row banayen
#                 parent_row_data = [
#                     title, utils.create_slug(title), all_videos_str, description, brand,
#                     "default-category", # Placeholder for category
#                     "", "", # Specs, Shipping
#                     round(random.uniform(4.2, 4.9), 1), # Random Rating
#                     "TRUE", "TRUE", "FALSE", "FALSE" # Flags
#                 ]
                
#                 # --- VARIANT ANALYSIS & EXTRACTION ---
#                 variant_containers = driver.find_elements(By.CSS_SELECTOR, "div.product-package")
#                 valid_groups, group_meta = [], []
#                 for container in variant_containers:
#                     try:
#                         title_el = container.find_element(By.CSS_SELECTOR, "div.product-title h4")
#                         g_name = title_el.text.strip().split(":")[0].strip().title()
#                         buttons = container.find_elements(By.CSS_SELECTOR, "ul.select-package li button")
#                         if buttons:
#                             valid_groups.append(buttons)
#                             group_meta.append({"name": g_name, "title_el": title_el})
#                     except: continue

#                 variants_to_write = []
                
#                 if not valid_groups:
#                     # Simple Product
#                     try: price = utils.clean_price_string(driver.find_element(By.CSS_SELECTOR, "h3.theme-color.price").text)
#                     except: price = 0
#                     try:
#                         info_box = driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
#                         stock = re.search(r'\d+', info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text).group(0)
#                     except: stock = "0"
                    
#                     variant_row = ["Standard", f"PV-HHC-{utils.create_slug(title)[:10]}-STD", price, price + 300, stock, "TRUE" if int(stock)>0 else "FALSE", all_images_str, "", "", "", "", "", "", "", "", "", ""]
#                     variants_to_write.append(variant_row)
#                 else:
#                     # Variable Product
#                     combinations = list(itertools.product(*valid_groups))
#                     is_first = True
#                     for combo in combinations:
#                         current_attrs = []
#                         for i, btn in enumerate(combo):
#                             try:
#                                 driver.execute_script("arguments[0].click();", btn)
#                                 time.sleep(0.3)
#                                 header_text = group_meta[i]["title_el"].text.strip()
#                                 val = header_text.split(":", 1)[1].strip() if ":" in header_text else (btn.get_attribute("title") or btn.text)
#                                 current_attrs.append((group_meta[i]["name"], val))
#                             except: pass
#                         time.sleep(0.5)

#                         try: price = utils.clean_price_string(driver.find_element(By.CSS_SELECTOR, "h3.theme-color.price").text)
#                         except: price = 0
#                         try:
#                             info_box = driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
#                             stock = re.search(r'\d+', info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text).group(0)
#                         except: stock = "0"
                        
#                         var_name = " / ".join([v for k,v in current_attrs])
#                         var_sku_part = "-".join([utils.create_slug(v) for k,v in current_attrs])
#                         sku = f"PV-HHC-{utils.create_slug(title)[:8]}-{var_sku_part}"
                        
#                         variant_row_list = [var_name, sku, price, price + 300, stock, "TRUE" if int(stock)>0 else "FALSE", all_images_str if is_first else images[0] if images else ""]
#                         # Attributes add karein
#                         for idx, (name, val) in enumerate(current_attrs):
#                             if idx < 3: variant_row_list.extend([name, val])
                        
#                         # Padding for remaining columns
#                         variant_row_list.extend([""] * (17 - len(variant_row_list)))
#                         variants_to_write.append(variant_row_list)
#                         is_first = False
                
#                 # --- CSV WRITING (Daraz Style) ---
#                 if variants_to_write:
#                     # Write Parent Row
#                     writer.writerow(parent_row_data + [""] * (len(CSV_HEADERS) - len(parent_row_data)))
                    
#                     # Write Variant Rows
#                     for variant in variants_to_write:
#                         # 13 empty columns for parent data + variant data
#                         writer.writerow([""] * 13 + variant)
#                     print(f"   -> ✅ Saved {len(variants_to_write)} variants to CSV.")

#         except Exception as e:
#             print(f"\n❌ FATAL ERROR: {e}")
#             import traceback
#             traceback.print_exc()
#         finally:
#             print(f"\n✅ Finished. Check 'debug_test_result.csv'.")
#             driver_manager.quit_driver()

# if __name__ == "__main__":
#     run_debug_test()
# 📂 debug_single_product.py

"use client";

import random
import time
import re
import csv
import itertools
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# Custom Modules
from config_loader import ConfigLoader
from chrome_driver_handler import WebDriverManager
import scraper_utils as utils

# --- URLs TO TEST (3 Real Products) ---
TEST_PRODUCT_URLS = [
    "https://member.hhcdropshipping.com/en/product/the-bag-master-rectangular-shoulder-bag-stylish-durable-comfortable-and-spacious-for-everyday-use",
    "https://member.hhcdropshipping.com/en/product/stylish-two-peice-a-printed-round-neck-half-sleeves-casual-tracksuit-amazing-and-trendy-t-shirt-and-trouser-for-men-and-boys-gym-part-shirt-and-jogging-track",
    "https://member.hhcdropshipping.com/en/product/tab-washing-machine-cleaner-effervescent-detergent-tablets-deep-clean-for-washer-pipes-keeps-machine-fresh"
]

# --- DARAZ CSV FORMAT HEADERS ---
CSV_HEADERS = [
    "title", "slug", "videoUrl", "description", "brand", "categories", "specifications", "shippingAndReturns",
    "rating", "isBestSeller", "isNewArrival", "isFeatured", "isOnDeal",
    "variant_name", "variant_sku", "variant_price", "variant_salePrice", "variant_stock", "variant_inStock",
    "variant_images", "variant_weight", "variant_height", "variant_width", "variant_depth",
    "attribute1_name", "attribute1_value", "attribute2_name", "attribute2_value", "attribute3_name", "attribute3_value"
]

def highlight_and_scroll(driver, element, color='red', scroll=True):
    try:
        if scroll: driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});", element)
        time.sleep(0.3)
        driver.execute_script(f"arguments[0].style.border='3px solid {color}'; arguments[0].style.backgroundColor='rgba(255, 255,0, 0.2)';", element)
    except: pass

def extract_unique_media(driver):
    images = []
    videos = []
    try:
        img_elements = driver.find_elements(By.CSS_SELECTOR, "div.product-main-1 .slick-slide:not(.slick-cloned) img")
        images = list(dict.fromkeys([utils.get_high_res_image(img.get_attribute('src')) for img in img_elements if img.get_attribute('src')]))
    except: pass
    try:
        vid_elements = driver.find_elements(By.CSS_SELECTOR, "div.product-main-1 .slick-slide:not(.slick-cloned) video source, div.product-main-1 .slick-slide:not(.slick-cloned) video")
        videos = list(dict.fromkeys([vid.get_attribute('src') for vid in vid_elements if vid.get_attribute('src')]))
    except: pass
    return images, videos

def run_debug_test():
    print("\n🔍 STARTING DEBUGGER (Daraz CSV Format - Raw Pricing)...")
    
    config_loader = ConfigLoader()
    site_config = config_loader.get_site_config('hhc')
    driver_manager = WebDriverManager(headless=False)
    driver = driver_manager.get_driver()
    wait = WebDriverWait(driver, 15)

    with open("debug_test_result.csv", mode='w', newline='', encoding='utf-8') as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(CSV_HEADERS)

        try:
            # ================================================================
            # 🔑 LOGIN (NEW MULTI-WINDOW ENHANCED)
            # ================================================================
            print("\n🔑 Logging in (New Multi-Window Portal)...")
            driver.get(site_config['base_url'] + site_config['login']['url'])
            
            # Store original landing window handle
            original_window = driver.current_window_handle
            
            # 1. Click "Continue with HHC"
            continue_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "div.log-in-box button")))
            driver.execute_script("arguments[0].click();", continue_btn)
            print("   -> Clicked 'Continue with HHC'. Waiting for popup window...")
            
            # 2. Wait for popup window to open
            wait.until(lambda d: len(d.window_handles) > 1)
            
            # 3. Switch to the popup window handle
            for handle in driver.window_handles:
                if handle != original_window:
                    driver.switch_to.window(handle)
                    break
            
            print("   -> Switched to popup window. Executing multi-step credentials...")
            
            # 4. Enter Email and Click Next
            email_field = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "input#email")))
            email_field.send_keys("alimalikmuhammad440@gmail.com")
            
            next_btn = driver.find_element(By.CSS_SELECTOR, "form button[type='submit']")
            driver.execute_script("arguments[0].click();", next_btn)
            print("   -> Email submitted. Waiting for password stage...")
            
            # 5. Enter Password and Click Sign In
            password_field = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "input#password")))
            password_field.send_keys("H#cali$$$1")
            
            signin_btn = driver.find_element(By.CSS_SELECTOR, "div.mt-6 button[type='submit']")
            driver.execute_script("arguments[0].click();", signin_btn)
            print("   -> Password submitted. Waiting for redirection...")
            
            # 6. Wait for popup to auto-close and switch back to main handle
            time.sleep(5) # Safe buffer for token exchange
            driver.switch_to.window(original_window)
            
            try:
                wait.until(EC.url_contains("dashboard"))
                print("✅ Login Successful. Pinned to main dashboard.")
            except:
                pass
                
            time.sleep(2)
            try: driver.execute_script("document.querySelector('button.ok-button').click();")
            except: pass

            # ================================================================
            # 📦 PROCESS TEST URLS
            # ================================================================
            for url in TEST_PRODUCT_URLS:
                print(f"\n{'-'*80}\n📦 ANALYZING: {url}\n{'-'*80}")
                
                driver.get(url)
                wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "h2.name")))
                time.sleep(3)

                title_el = driver.find_element(By.CSS_SELECTOR, "h2.name")
                highlight_and_scroll(driver, title_el, color='red')
                title = title_el.text.strip()
                print(f"   -> Title: {title}")

                try:
                    brand_el = driver.find_element(By.CSS_SELECTOR, "div.right-sidebar-box div.vendor-name h5")
                    highlight_and_scroll(driver, brand_el, color='orange')
                    brand = brand_el.text.strip()
                except: brand = "Generic"
                print(f"   -> Brand: {brand}")
                
                try:
                    desc_el_html = driver.find_element(By.CSS_SELECTOR, "div.tab-pane.show.active").get_attribute("innerHTML")
                    soup = BeautifulSoup(desc_el_html, 'lxml')
                    description = soup.get_text(separator=' ', strip=True)
                except: description = f"High quality {title}."

                images, videos = extract_unique_media(driver)
                all_images_str = ",".join(images)
                all_videos_str = ",".join(videos)
                
                parent_row_data = [
                    title, utils.create_slug(title), all_videos_str, description, brand,
                    "default-category",
                    "", "",
                    round(random.uniform(4.2, 4.9), 1),
                    "TRUE", "TRUE", "FALSE", "FALSE"
                ]
                
                variant_containers = driver.find_elements(By.CSS_SELECTOR, "div.product-package")
                valid_groups, group_meta = [], []
                for container in variant_containers:
                    try:
                        title_el = container.find_element(By.CSS_SELECTOR, "div.product-title h4")
                        g_name = title_el.text.strip().split(":")[0].strip().title()
                        buttons = container.find_elements(By.CSS_SELECTOR, "ul.select-package li button")
                        if buttons:
                            valid_groups.append(buttons)
                            group_meta.append({"name": g_name, "title_el": title_el})
                    except: continue

                variants_to_write = []
                
                if not valid_groups:
                    try: price = utils.clean_price_string(driver.find_element(By.CSS_SELECTOR, "h3.theme-color.price").text)
                    except: price = 0
                    try:
                        info_box = driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
                        stock = re.search(r'\d+', info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text).group(0)
                    except: stock = "0"
                    
                    variant_row = ["Standard", f"PV-HHC-{utils.create_slug(title)[:10]}-STD", price, price, stock, "TRUE" if int(stock)>0 else "FALSE", all_images_str, "", "", "", "", "", "", "", "", "", ""]
                    variants_to_write.append(variant_row)
                else:
                    combinations = list(itertools.product(*valid_groups))
                    is_first = True
                    for combo in combinations:
                        current_attrs = []
                        for i, btn in enumerate(combo):
                            try:
                                driver.execute_script("arguments[0].click();", btn)
                                time.sleep(0.3)
                                header_text = group_meta[i]["title_el"].text.strip()
                                val = header_text.split(":", 1)[1].strip() if ":" in header_text else (btn.get_attribute("title") or btn.text)
                                current_attrs.append((group_meta[i]["name"], val))
                            except: pass
                        time.sleep(0.5)

                        try: price = utils.clean_price_string(driver.find_element(By.CSS_SELECTOR, "h3.theme-color.price").text)
                        except: price = 0
                        try:
                            info_box = driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
                            stock = re.search(r'\d+', info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text).group(0)
                        except: stock = "0"
                        
                        var_name = " / ".join([v for k,v in current_attrs])
                        var_sku_part = "-".join([utils.create_slug(v) for k,v in current_attrs])
                        sku = f"PV-HHC-{utils.create_slug(title)[:8]}-{var_sku_part}"
                        
                        variant_row_list = [var_name, sku, price, price, stock, "TRUE" if int(stock)>0 else "FALSE", all_images_str if is_first else images[0] if images else ""]
                        for idx, (name, val) in enumerate(current_attrs):
                            if idx < 3: variant_row_list.extend([name, val])
                        
                        variant_row_list.extend([""] * (17 - len(variant_row_list)))
                        variants_to_write.append(variant_row_list)
                        is_first = False
                
                if variants_to_write:
                    writer.writerow(parent_row_data + [""] * (len(CSV_HEADERS) - len(parent_row_data)))
                    for variant in variants_to_write:
                        writer.writerow([""] * 13 + variant)
                    print(f"   -> ✅ Saved {len(variants_to_write)} variants to CSV.")

        except Exception as e:
            print(f"\n❌ FATAL ERROR: {e}")
            import traceback
            traceback.print_exc()
        finally:
            print(f"\n✅ Finished. Check 'debug_test_result.csv'.")
            driver_manager.quit_driver()

if __name__ == "__main__":
    run_debug_test()