# scraper_utils.py
import re
import time
import requests
import json
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
import os
from dotenv import load_dotenv

# Load variables from .env file
load_dotenv()

# --- 🤖 AI KEY ROTATION CONFIGURATION (Loaded from .env) ---
# This code will automatically find all GROQ_API_KEY_1, GROQ_API_KEY_2, etc from your .env file
AI_KEYS = [key for i in range(1, 11) if (key := os.getenv(f"GROQ_API_KEY_{i}"))]

current_key_index = 0
AI_ALL_KEYS_EXHAUSTED = False
last_request_time = 0

def _get_provider_details(key):
    """Detects provider based on prefix."""
    if key.startswith("gsk_"):
        return {"provider": "Groq", "url": "https://api.groq.com/openai/v1/chat/completions", "model": "llama-3.1-8b-instant"}
    elif key.startswith("AIza"):
        return {"provider": "Gemini", "url": f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}", "model": "gemini-2.5-flash"}
    elif key.startswith("sk-"):
        return {"provider": "OpenAI", "url": "https://api.openai.com/v1/chat/completions", "model": "gpt-3.5-turbo"}
    return None

def _call_ai_api(prompt_text, task_name="General Task", max_tokens=150):
    global current_key_index, AI_ALL_KEYS_EXHAUSTED, last_request_time
    
    if not AI_KEYS or AI_ALL_KEYS_EXHAUSTED: 
        print("      🚫 AI Skipped: All keys exhausted or no keys provided.")
        return None

    # Safety Gap for Account Health
    time_since_last = time.time() - last_request_time
    if time_since_last < 5:
        print(f"      ⏳ Safety Gap: Cooling down for {int(5 - time_since_last)}s...")
        time.sleep(5 - time_since_last)

    total_keys = len(AI_KEYS)
    
    # Rotation Loop
    for _ in range(total_keys):
        active_key = AI_KEYS[current_key_index]
        details = _get_provider_details(active_key)
        
        if not details:
            print(f"      ⚠️ Invalid Key format at Index {current_key_index}. Skipping...")
            current_key_index = (current_key_index + 1) % total_keys
            continue

        print(f"      🤖 [AI CALL] Task: {task_name} | Key: #{current_key_index + 1} ({details['provider']})")

        try:
            headers = {
                'Content-Type': 'application/json',
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }

            if details["provider"] == "Gemini":
                payload = json.dumps({"contents": [{"parts": [{"text": prompt_text}]}]})
                response = requests.post(details["url"], headers=headers, data=payload, timeout=25)
            else:
                headers["Authorization"] = f"Bearer {active_key}"
                payload = json.dumps({
                    "model": details["model"],
                    "messages": [{"role": "user", "content": prompt_text}],
                    "temperature": 0.3, "max_tokens": max_tokens
                })
                response = requests.post(details["url"], headers=headers, data=payload, timeout=25)

            last_request_time = time.time()

            if response.status_code == 200:
                print(f"      ✅ AI Success: Data received from {details['provider']}.")
                res_data = response.json()
                if details["provider"] == "Gemini":
                    return res_data['candidates'][0]['content']['parts'][0]['text'].strip()
                else:
                    return res_data['choices'][0]['message']['content'].strip()
            
            elif response.status_code == 429:
                print(f"      🔄 RATE LIMIT! Key #{current_key_index + 1} ({details['provider']}) exhausted. Switching Key...")
                print("      ⏳ Waiting 10s to stay under the radar...")
                time.sleep(10) 
                current_key_index = (current_key_index + 1) % total_keys
                continue 
            
            else:
                print(f"      ⚠️ API Warning: {details['provider']} returned status {response.status_code}. Trying next key...")
                current_key_index = (current_key_index + 1) % total_keys
                continue

        except Exception as e:
            print(f"      ❌ Connection Error: {e}. Trying next key...")
            current_key_index = (current_key_index + 1) % total_keys
            time.sleep(3)

    print("      🚫 CRITICAL: All AI keys are currently failing or limited.")
    AI_ALL_KEYS_EXHAUSTED = True
    return None

# --- SELECTOR HELPERS ---

def safe_extract_multiple_attributes(driver, selector, attribute, by_type=By.CSS_SELECTOR):
    """By module accessed here via parameters and XPATH logic."""
    results = []
    try:
        actual_by, actual_selector = by_type, selector
        if ":contains" in selector:
            match = re.match(r'(.+):contains\("(.+)"\)', selector)
            if match:
                tag, text = match.group(1).strip(), match.group(2)
                actual_selector = f"//{tag}[contains(text(), '{text}')]"
                actual_by = By.XPATH # ✅ By accessed
        
        elements = driver.find_elements(actual_by, actual_selector)
        for el in elements:
            attr = el.get_attribute(attribute)
            if attr: results.append(attr.strip())
        return list(dict.fromkeys(results))
    except: return []

# --- PRODUCT HELPERS ---

def create_slug(text):
    text = str(text).lower().strip()
    text = re.sub(r'\s+', '-', text)
    text = re.sub(r'[^a-z0-9\-]', '', text)
    return text[:80]

def get_high_res_image(url):
    if url and "daraz" in url.lower(): return re.sub(r'_\d+x\d+q\d+\.jpg_\.webp', '', url)
    return url

def clean_price_string(price_str):
    if not price_str: return 0.0
    cleaned_str = re.sub(r'[^\d.]', '', price_str)
    try: return float(cleaned_str) if cleaned_str else 0.0
    except: return 0.0

def generate_specifications(title, description_html):
    if not description_html: return "High Quality | Authentic Product"
    soup = BeautifulSoup(description_html, 'lxml')
    full_text = soup.get_text(separator="\n")
    specs_found = []
    headers = ["key features", "features:", "specifications", "details"]
    lines = [line.strip() for line in full_text.split("\n") if line.strip()]
    capturing = False
    
    for line in lines:
        if any(h in line.lower() for h in headers):
            capturing = True
            continue 
        if capturing:
            if len(line) > 5 and not any(x in line.lower() for x in ['shipping', 'delivery']):
                specs_found.append(line)
            if len(specs_found) >= 6: break
    
    if len(specs_found) < 2:
        print(f"      🔎 Low local specs for '{title[:20]}...'. Requesting AI assistance.")
        ai_specs = _call_ai_api(f"Extract 3-5 technical specs for: {title}\nDesc: {full_text[:800]}", task_name="Specs Generation", max_tokens=150)
        if ai_specs: return ai_specs

    return " | ".join(specs_found[:6]) if specs_found else "Premium Quality | Best Value"

def classify_category_with_ai(title, description_text, category_slugs):
    category_list = " | ".join(category_slugs)
    prompt = f"Product: {title}\nDesc: {description_text[:400]}\nTarget Categories: {category_list}\nReturn ONLY the best category slug."
    
    print(f"      🔎 Requesting AI Classification for '{title[:20]}...'.")
    res = _call_ai_api(prompt, task_name="Category Classification", max_tokens=20)
    return res if res in category_slugs else None

def calculate_dynamic_profit(base_price):
    if base_price < 1000: return 300
    if base_price < 3000: return round(base_price * 0.20 + 100)
    if base_price < 5000: return round(base_price * 0.15 + 200)
    return round(base_price * 0.10 + 500)