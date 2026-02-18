# import time
# import re
# import csv
# import itertools
# from selenium.webdriver.common.by import By
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# from selenium.common.exceptions import TimeoutException, NoSuchElementException, ElementClickInterceptedException
# from bs4 import BeautifulSoup

# # Import existing modules
# from config_loader import ConfigLoader
# from chrome_driver_handler import WebDriverManager
# import scraper_utils as utils

# # --- URLs TO TEST (Mix of all types) ---
# TEST_PRODUCT_URLS = [
#     "https://member.hhcdropshipping.com/en/product/stylish-two-peice-a-printed-round-neck-half-sleeves-casual-tracksuit-amazing-and-trendy-t-shirt-and-trouser-for-men-and-boys-gym-part-shirt-and-jogging-track",
#     "https://member.hhcdropshipping.com/en/product/premium-100-natural-pumpkin-seeds-without-shell-fresh-crunchy-and-nutritious-snack-rich-in-protein-magnesium-zinc-omega-3-fatty-acids-1kg"
# ]

# CSV_HEADERS = [
#     "title", "slug", "videoUrl", "description", "brand", "categories", "specifications", "shippingAndReturns",
#     "rating", "isBestSeller", "isNewArrival", "isFeatured", "isOnDeal",
#     "variant_name", "variant_sku", "variant_price", "variant_salePrice", "variant_stock", "variant_inStock",
#     "variant_images", "variant_weight", "variant_height", "variant_width", "variant_depth",
#     "attribute1_name", "attribute1_value", "attribute2_name", "attribute2_value", "attribute3_name", "attribute3_value"
# ]

# def highlight(driver, element, color='red', scroll=True):
#     """
#     Element ko Red Border deta hai aur optionally us tak scroll karta hai.
#     """
#     try:
#         if scroll:
#             driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});", element)
#         driver.execute_script(f"arguments[0].style.border='3px solid {color}'; arguments[0].style.backgroundColor='yellow';", element)
#         time.sleep(0.5) # Thora ruken taake user dekh sake
#     except:
#         pass

# def run_full_debug():
#     print("\n🔍 STARTING FULL EXTRACTION VISUAL TEST...")
    
#     config_loader = ConfigLoader()
#     site_config = config_loader.get_site_config('hhc')
#     driver_manager = WebDriverManager(headless=False)
#     driver = driver_manager.get_driver()
#     wait = WebDriverWait(driver, 20)

#     # --- CSV SETUP ---
#     csv_filename = "debug_test_result.csv"
#     csv_file = open(csv_filename, mode='w', newline='', encoding='utf-8')
#     writer = csv.writer(csv_file)
#     writer.writerow(CSV_HEADERS)

#     try:
#         # 1. LOGIN
#         print("\n🔑 Logging in...")
#         driver.get(site_config['base_url'] + site_config['login']['url'])
        
#         # CREDENTIALS
#         email = "alimalikmuhammad440@gmail.com"
#         password = "H#cali$$$1"
        
#         driver.find_element(By.CSS_SELECTOR, site_config['login']['email_selector']).send_keys(email)
#         driver.find_element(By.CSS_SELECTOR, site_config['login']['password_selector']).send_keys(password)
#         submit_btn = driver.find_element(By.CSS_SELECTOR, site_config['login']['submit_button_selector'])
#         driver.execute_script("arguments[0].click();", submit_btn)
        
#         wait.until(EC.url_contains("dashboard"))
#         print("✅ Login Successful.")

#         # 2. COOKIES
#         try:
#             time.sleep(2)
#             cookie_btn = driver.find_element(By.CSS_SELECTOR, "button.ok-button")
#             highlight(driver, cookie_btn, color='blue')
#             driver.execute_script("arguments[0].click();", cookie_btn)
#             print("✅ Cookies Dismissed.")
#             time.sleep(1)
#         except:
#             print("ℹ️ Cookies not found.")

#         # 3. PROCESS EACH URL
#         for url in TEST_PRODUCT_URLS:
#             print(f"\n{'-'*60}")
#             print(f"📦 TESTING: {url}")
#             print(f"{'-'*60}")
            
#             driver.get(url)
#             time.sleep(3)
            
#             # --- A. VISUALIZE PARENT DATA ---
#             print("\n👀 1. Visualizing Parent Data:")

#             # Title
#             try:
#                 title_el = driver.find_element(By.CSS_SELECTOR, site_config['product_detail_page']['selectors']['title'])
#                 highlight(driver, title_el)
#                 title_txt = title_el.text.strip()
#                 print(f"   -> Title: {title_txt}")
#             except: print("   ❌ Title Not Found")

#             # Brand
#             try:
#                 brand_el = driver.find_element(By.CSS_SELECTOR, site_config['product_detail_page']['selectors']['brand'])
#                 highlight(driver, brand_el)
#                 print(f"   -> Brand: {brand_el.text}")
#             except: print("   ❌ Brand Not Found")

#             # Description (Container)
#             try:
#                 desc_el = driver.find_element(By.CSS_SELECTOR, site_config['product_detail_page']['selectors']['description_html_container'])
#                 highlight(driver, desc_el)
#                 print(f"   -> Description found (Length: {len(desc_el.text)} chars)")
#             except: print("   ❌ Description Not Found")

#             # Images
#             imgs = driver.find_elements(By.CSS_SELECTOR, site_config['product_detail_page']['media']['main_images'])
#             print(f"   -> Found {len(imgs)} Main Images (Highlighting first 3)")
#             for img in imgs[:3]:
#                 highlight(driver, img, scroll=False)
            
#             # Video
#             videos = driver.find_elements(By.CSS_SELECTOR, site_config['product_detail_page']['media']['videos'])
#             if videos:
#                 print(f"   -> Found {len(videos)} Videos")
#                 highlight(driver, videos[0])
#             else:
#                 print("   -> No Videos found.")

#             # --- B. DYNAMIC VARIANT LOGIC & DATA COLLECTION ---
#             print("\n🧪 2. Testing Variants & Creating CSV Rows:")
            
#             # Find Containers
#             variant_containers = driver.find_elements(By.CSS_SELECTOR, "div.product-package")
#             valid_variant_groups = []
#             variant_group_names = []

#             for index, container in enumerate(variant_containers):
#                 try:
#                     title_el = container.find_element(By.CSS_SELECTOR, "div.product-title h4")
#                     full_text = title_el.text.strip()
#                     group_name = full_text.split(":")[0].strip().title() if ":" in full_text else full_text.strip().title()
                    
#                     buttons = container.find_elements(By.CSS_SELECTOR, "ul.select-package li button")
#                     if buttons:
#                         valid_variant_groups.append(buttons)
#                         variant_group_names.append(group_name)
#                         highlight(driver, container, color='green') # Mark container as found
#                 except: continue

#             price_selector = site_config['product_detail_page']['variants']['variant_price_display']
#             hhc_id = "0000" # Dummy for test

#             # Parent Row Prepare
#             parent_row = [""] * len(CSV_HEADERS)
#             parent_row[0] = title_txt # Title
#             parent_row[3] = "Description HTML content..." # Truncated
#             writer.writerow(parent_row) # Write Parent

#             if not valid_variant_groups:
#                 print("   -> Simple Product (No Variants). Collecting single row.")
#                 # Highlight Price & Stock
#                 try:
#                     p_el = driver.find_element(By.CSS_SELECTOR, price_selector)
#                     highlight(driver, p_el)
#                 except: pass
                
#                 # Write simple row
#                 v_row = [""] * len(CSV_HEADERS)
#                 v_row[13] = "Standard"
#                 writer.writerow(v_row)

#             else:
#                 # Complex Product
#                 combinations = list(itertools.product(*valid_variant_groups))
#                 print(f"   -> Testing {len(combinations)} Combinations.")

#                 for combo in combinations:
#                     current_attrs = []
                    
#                     for i, btn in enumerate(combo):
#                         # Scroll & Highlight Button
#                         highlight(driver, btn, color='red')
#                         driver.execute_script("arguments[0].click();", btn)
                        
#                         val = btn.get_attribute("title") or btn.text
#                         current_attrs.append(f"{variant_group_names[i]}: {val}")
#                         time.sleep(0.5)

#                     time.sleep(1) # Wait for update

#                     # Highlight Updated Price & Stock
#                     try:
#                         p_el = driver.find_element(By.CSS_SELECTOR, price_selector)
#                         highlight(driver, p_el, color='purple')
#                         price_txt = p_el.text
#                     except: price_txt = "N/A"

#                     try:
#                         # Try to find Quantity Text specifically
#                         qty_el = driver.find_element(By.XPATH, "//li[contains(., 'Quantity') or contains(., 'stock')]")
#                         highlight(driver, qty_el, color='purple')
#                     except: pass

#                     print(f"      Selected: {', '.join(current_attrs)} | Price: {price_txt}")

#                     # Write Dummy Variant Row to CSV
#                     v_row = [""] * len(CSV_HEADERS)
#                     v_row[13] = " / ".join(current_attrs) # Variant Name
#                     v_row[15] = price_txt # Price
#                     writer.writerow(v_row)

#     except Exception as e:
#         print(f"\n❌ ERROR: {e}")
#         import traceback
#         traceback.print_exc()

#     finally:
#         csv_file.close()
#         print(f"\n✅ Finished. Check 'debug_test_result.csv' for output.")
#         print("🛑 Closing in 10 seconds...")
#         time.sleep(10)
#         driver_manager.quit_driver()

# if __name__ == "__main__":
#     run_full_debug()
# import time
# import re # Used for Stock extraction
# import csv
# import itertools
# from selenium.webdriver.common.by import By
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# from selenium.common.exceptions import TimeoutException, NoSuchElementException # Used for error handling

# # Import existing modules
# from config_loader import ConfigLoader
# from chrome_driver_handler import WebDriverManager
# import scraper_utils as utils # Used for cleaning prices

# # --- URLs TO TEST ---
# TEST_PRODUCT_URLS = [
#     "https://member.hhcdropshipping.com/en/product/the-bag-master-rectangular-shoulder-bag-stylish-durable-comfortable-and-spacious-for-everyday-use",
#     "https://member.hhcdropshipping.com/en/product/stylish-two-peice-a-printed-round-neck-half-sleeves-casual-tracksuit-amazing-and-trendy-t-shirt-and-trouser-for-men-and-boys-gym-part-shirt-and-jogging-track","https://member.hhcdropshipping.com/en/product/tab-washing-machine-cleaner-effervescent-detergent-tablets-deep-clean-for-washer-pipes-keeps-machine-fresh",
# ]

# CSV_HEADERS = [
#     "title", "slug", "videoUrl", "description", "brand", "categories", "specifications", "shippingAndReturns",
#     "rating", "isBestSeller", "isNewArrival", "isFeatured", "isOnDeal",
#     "variant_name", "variant_sku", "variant_price", "variant_salePrice", "variant_stock", "variant_inStock",
#     "variant_images", "variant_weight", "variant_height", "variant_width", "variant_depth",
#     "attribute1_name", "attribute1_value", "attribute2_name", "attribute2_value", "attribute3_name", "attribute3_value"
# ]

# def highlight(driver, element, color='red', scroll=True):
#     try:
#         if scroll:
#             driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});", element)
#         driver.execute_script(f"arguments[0].style.border='3px solid {color}'; arguments[0].style.backgroundColor='yellow';", element)
#         time.sleep(0.5)
#     except:
#         pass

# def run_full_debug():
#     print("\n🔍 STARTING FINAL VISUAL DEBUG (CLEANED)...")
    
#     config_loader = ConfigLoader()
#     site_config = config_loader.get_site_config('hhc')
#     driver_manager = WebDriverManager(headless=False)
#     driver = driver_manager.get_driver()
#     wait = WebDriverWait(driver, 20)

#     csv_file = open("debug_test_result.csv", mode='w', newline='', encoding='utf-8')
#     writer = csv.writer(csv_file)
#     writer.writerow(CSV_HEADERS)

#     try:
#         # 1. LOGIN
#         print("\n🔑 Logging in...")
#         driver.get(site_config['base_url'] + site_config['login']['url'])
        
#         email = "alimalikmuhammad440@gmail.com"
#         password = "H#cali$$$1"
        
#         driver.find_element(By.CSS_SELECTOR, site_config['login']['email_selector']).send_keys(email)
#         driver.find_element(By.CSS_SELECTOR, site_config['login']['password_selector']).send_keys(password)
#         submit_btn = driver.find_element(By.CSS_SELECTOR, site_config['login']['submit_button_selector'])
#         driver.execute_script("arguments[0].click();", submit_btn)
        
#         try:
#             wait.until(EC.url_contains("dashboard"))
#             print("✅ Login Successful.")
#         except TimeoutException: # Using TimeoutException
#             print("⚠️ Login wait timed out (might still be logged in).")

#         # 2. COOKIES
#         try:
#             time.sleep(2)
#             driver.execute_script("document.querySelector('button.ok-button').click();")
#             print("✅ Cookies Dismissed.")
#             time.sleep(1)
#         except:
#             pass

#         # 3. PROCESS EACH URL
#         for url in TEST_PRODUCT_URLS:
#             print(f"\n{'-'*60}")
#             print(f"📦 TESTING: {url}")
#             print(f"{'-'*60}")
            
#             driver.get(url)
#             time.sleep(4)
            
#             # --- A. VISUALIZE PARENT DATA ---
#             print("\n👀 1. Visualizing Parent Data:")

#             # Title
#             try:
#                 title_el = driver.find_element(By.CSS_SELECTOR, site_config['product_detail_page']['selectors']['title'])
#                 highlight(driver, title_el)
#                 print(f"   -> Title: {title_el.text.strip()}")
#             except NoSuchElementException: print("   ❌ Title Not Found")

#             # Brand
#             try:
#                 brand_el = driver.find_element(By.CSS_SELECTOR, site_config['product_detail_page']['selectors']['brand'])
#                 highlight(driver, brand_el, color='blue')
#                 brand_txt = brand_el.text.strip().split('|')[0].strip()
#                 print(f"   -> Brand: {brand_txt}")
#             except: 
#                 brand_txt = "Generic"
#                 print("   ⚠️ Brand Not Found (Defaulting to Generic)")

#             # Description
#             try:
#                 desc_el = driver.find_element(By.CSS_SELECTOR, site_config['product_detail_page']['selectors']['description_html_container'])
#                 highlight(driver, desc_el)
#                 print(f"   -> Description found (Length: {len(desc_el.text)} chars)")
#             except: print("   ❌ Description Not Found")

#             # Images
#             imgs = driver.find_elements(By.CSS_SELECTOR, site_config['product_detail_page']['media']['main_images'])
#             print(f"   -> Found {len(imgs)} Main Images")
#             if imgs: highlight(driver, imgs[0], scroll=False)
            
#             # Videos
#             videos = driver.find_elements(By.TAG_NAME, "video")
#             video_url = ""
#             if videos:
#                 print(f"   -> Found {len(videos)} Video(s)")
#                 highlight(driver, videos[0], color='purple')
#                 video_url = videos[0].get_attribute("src")
#                 print(f"   -> Video URL: {video_url}")
#             else:
#                 print("   -> No Videos found.")

#             # Stock & Weight Info (Using re)
#             print("\n   Checking 'Product Information' Box:")
#             try:
#                 qty_xpath = "//li[contains(., 'Quantity')]"
#                 qty_el = driver.find_element(By.XPATH, qty_xpath)
#                 highlight(driver, qty_el, color='orange')
#                 # Using re to extract number
#                 stock_count = re.search(r'\d+', qty_el.text)
#                 if stock_count:
#                     print(f"   -> Quantity Found: {stock_count.group(0)}")
#                 else:
#                     print(f"   -> Quantity Text Found, but no number: {qty_el.text}")
#             except: print("   ❌ Quantity Element Not Found")

#             # --- B. DYNAMIC VARIANT LOGIC ---
#             print("\n🧪 2. Testing Variants:")
            
#             variant_containers = driver.find_elements(By.CSS_SELECTOR, "div.product-package")
#             valid_variant_groups = []
#             variant_group_names = []

#             for container in variant_containers:
#                 try:
#                     title_el = container.find_element(By.CSS_SELECTOR, "div.product-title h4")
#                     full_text = title_el.text.strip()
#                     group_name = full_text.split(":")[0].strip().title() if ":" in full_text else full_text.strip().title()
                    
#                     buttons = container.find_elements(By.CSS_SELECTOR, "ul.select-package li button")
#                     if buttons:
#                         valid_variant_groups.append(buttons)
#                         variant_group_names.append(group_name)
#                         highlight(driver, container, color='green') 
#                         print(f"   -> Found Group: {group_name}")
#                 except: continue

#             price_selector = site_config['product_detail_page']['variants']['variant_price_display']
            
#             if not valid_variant_groups:
#                 print("   -> Simple Product. Writing 1 row.")
#                 try:
#                     p_el = driver.find_element(By.CSS_SELECTOR, price_selector)
#                     clean_price = utils.clean_price_string(p_el.text) # Using utils
#                     print(f"      Clean Price: {clean_price}")
#                 except:
#                     pass
#                 # Write dummy row
#                 writer.writerow(["Simple Product", "", video_url if videos else ""]) 
#             else:
#                 combinations = list(itertools.product(*valid_variant_groups))
#                 print(f"   -> Testing {len(combinations)} Combinations.")

#                 for combo in combinations:
#                     current_attrs = []
#                     for i, btn in enumerate(combo):
#                         highlight(driver, btn, color='red')
#                         driver.execute_script("arguments[0].click();", btn)
#                         val = btn.get_attribute("title") or btn.text
#                         current_attrs.append(f"{variant_group_names[i]}: {val}")
#                         time.sleep(0.5)

#                     time.sleep(1) # Wait for update
                    
#                     # Get Updated Price
#                     try:
#                         p_el = driver.find_element(By.CSS_SELECTOR, price_selector)
#                         highlight(driver, p_el, color='purple')
#                         # Using utils to clean the price string for verification
#                         raw_price = p_el.text
#                         clean_price = utils.clean_price_string(raw_price)
#                         print(f"      Selected: {', '.join(current_attrs)} | Raw Price: {raw_price} | Clean: {clean_price}")
#                     except: 
#                         print(f"      Selected: {', '.join(current_attrs)} | Price: N/A")

#                     # Write Row
#                     row = [""] * len(CSV_HEADERS)
#                     row[13] = " / ".join(current_attrs)
#                     row[2] = video_url if videos else ""
#                     row[4] = brand_txt if 'brand_txt' in locals() else ""
#                     writer.writerow(row)

#     except Exception as e:
#         print(f"\n❌ ERROR: {e}")
#         import traceback
#         traceback.print_exc()

#     finally:
#         csv_file.close()
#         print(f"\n✅ Finished. Check 'debug_test_result.csv'.")
#         time.sleep(5)
#         driver_manager.quit_driver()

# if __name__ == "__main__":
#     run_full_debug()
import random
import time
import re
import csv
import itertools
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from bs4 import BeautifulSoup # Description se HTML tags hatane ke liye

# Custom Modules
from config_loader import ConfigLoader
from chrome_driver_handler import WebDriverManager
import scraper_utils as utils

# --- URLs TO TEST ---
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
    print("\n🔍 STARTING DEBUGGER (Daraz CSV Format)...")
    
    config_loader = ConfigLoader()
    site_config = config_loader.get_site_config('hhc')
    driver_manager = WebDriverManager(headless=False)
    driver = driver_manager.get_driver()
    wait = WebDriverWait(driver, 15)

    with open("debug_test_result.csv", mode='w', newline='', encoding='utf-8') as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(CSV_HEADERS)

        try:
            # --- LOGIN ---
            print("\n🔑 Logging in...")
            driver.get(site_config['base_url'] + site_config['login']['url'])
            wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, site_config['login']['email_selector']))).send_keys("alimalikmuhammad440@gmail.com")
            driver.find_element(By.CSS_SELECTOR, site_config['login']['password_selector']).send_keys("H#cali$$$1")
            driver.execute_script("arguments[0].click();", driver.find_element(By.CSS_SELECTOR, site_config['login']['submit_button_selector']))
            try:
                wait.until(EC.url_contains("dashboard"))
                print("✅ Login Successful.")
            except: pass
            time.sleep(2)
            try: driver.execute_script("document.querySelector('button.ok-button').click();")
            except: pass

            # --- PROCESS URLS ---
            for url in TEST_PRODUCT_URLS:
                print(f"\n{'-'*80}\n📦 ANALYZING: {url}\n{'-'*80}")
                
                driver.get(url)
                wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "h2.name")))
                time.sleep(3)

                # --- PARENT DATA EXTRACTION ---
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
                
                # --- DESCRIPTION FIX ---
                try:
                    desc_el_html = driver.find_element(By.CSS_SELECTOR, "div.tab-pane.show.active").get_attribute("innerHTML")
                    soup = BeautifulSoup(desc_el_html, 'lxml')
                    description = soup.get_text(separator=' ', strip=True) # HTML tags remove ho jayenge
                except: description = f"High quality {title}."

                images, videos = extract_unique_media(driver)
                all_images_str = ",".join(images)
                all_videos_str = ",".join(videos)
                
                # Parent row banayen
                parent_row_data = [
                    title, utils.create_slug(title), all_videos_str, description, brand,
                    "default-category", # Placeholder for category
                    "", "", # Specs, Shipping
                    round(random.uniform(4.2, 4.9), 1), # Random Rating
                    "TRUE", "TRUE", "FALSE", "FALSE" # Flags
                ]
                
                # --- VARIANT ANALYSIS & EXTRACTION ---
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
                    # Simple Product
                    try: price = utils.clean_price_string(driver.find_element(By.CSS_SELECTOR, "h3.theme-color.price").text)
                    except: price = 0
                    try:
                        info_box = driver.find_element(By.CSS_SELECTOR, "div.pickup-box")
                        stock = re.search(r'\d+', info_box.find_element(By.XPATH, ".//li[contains(., 'Quantity')]").text).group(0)
                    except: stock = "0"
                    
                    variant_row = ["Standard", f"PV-HHC-{utils.create_slug(title)[:10]}-STD", price, price + 300, stock, "TRUE" if int(stock)>0 else "FALSE", all_images_str, "", "", "", "", "", "", "", "", "", ""]
                    variants_to_write.append(variant_row)
                else:
                    # Variable Product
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
                        
                        variant_row_list = [var_name, sku, price, price + 300, stock, "TRUE" if int(stock)>0 else "FALSE", all_images_str if is_first else images[0] if images else ""]
                        # Attributes add karein
                        for idx, (name, val) in enumerate(current_attrs):
                            if idx < 3: variant_row_list.extend([name, val])
                        
                        # Padding for remaining columns
                        variant_row_list.extend([""] * (17 - len(variant_row_list)))
                        variants_to_write.append(variant_row_list)
                        is_first = False
                
                # --- CSV WRITING (Daraz Style) ---
                if variants_to_write:
                    # Write Parent Row
                    writer.writerow(parent_row_data + [""] * (len(CSV_HEADERS) - len(parent_row_data)))
                    
                    # Write Variant Rows
                    for variant in variants_to_write:
                        # 13 empty columns for parent data + variant data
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