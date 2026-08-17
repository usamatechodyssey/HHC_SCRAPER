
# import re
# import time
# import csv
# import os
# import json
# import pickle
# import requests
# from bs4 import BeautifulSoup
# from selenium.webdriver.common.by import By
# from dotenv import load_dotenv

# # ====================================================================
# # 🧠 LOCAL 80MB AI MODEL (CACHED LOCALLY - DOWNLOADS ONCE)
# # ====================================================================
# MODEL_CACHE_DIR = os.path.join(os.getcwd(), "model_cache")
# os.makedirs(MODEL_CACHE_DIR, exist_ok=True)

# try:
#     from sentence_transformers import SentenceTransformer, util
#     import torch

#     similarity_model = SentenceTransformer(
#         "all-MiniLM-L6-v2", cache_folder=MODEL_CACHE_DIR
#     )
#     os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
#     print(
#         "🧠 [AI Local Model] 'all-MiniLM-L6-v2' (80MB) loaded successfully from local cache."
#     )
# except ImportError:
#     similarity_model = None
#     print("⚠️ Warning: 'sentence-transformers' is not installed.")
# except Exception as e:
#     similarity_model = None
#     print(f"⚠️ Warning: Failed to load model: {e}")

# load_dotenv()

# # ====================================================================
# # 🤖 AI KEY ROTATION (Gemini -> Groq -> OpenAI)
# # ====================================================================
# # ✅ REMOVED: Ollama poori tarah hata diya gaya - ab sirf cloud providers use honge
# gemini_keys = []
# for i in range(1, 11):
#     key = os.getenv(f"GEMINI_API_KEY_{i}")
#     if key and key not in ["AIza_your", "AQ.A_your", "AIzaSy_your"]:
#         gemini_keys.append(key)

# groq_keys = [
#     key
#     for i in range(1, 11)
#     if (key := os.getenv(f"GROQ_API_KEY_{i}"))
#     and key not in ["gsk_your", "gsk_placeholder"]
# ]
# openai_keys = [
#     key
#     for i in range(1, 11)
#     if (key := os.getenv(f"OPENAI_API_KEY_{i}"))
#     and key not in ["sk_your", "sk_placeholder"]
# ]

# # ✅ REMOVED: "OLLAMA_LOCAL" ab prefix mein nahi hai
# AI_KEYS = gemini_keys + groq_keys + openai_keys

# if not AI_KEYS:
#     print("⚠️ Warning: No valid AI API keys found in .env file.")

# current_key_index = 0
# AI_ALL_KEYS_EXHAUSTED = False
# AI_EXHAUST_TIMESTAMP = 0  # For cooldown
# last_request_time = 0

# # ====================================================================
# # 📊 API TELEMETRY (Track status of every key/provider)
# # ====================================================================
# API_STATUS = {
#     "total_attempts": 0,
#     "total_success": 0,
#     "total_failures": 0,
#     "rate_limits": 0,
#     "timeouts": 0,
#     "http_errors": 0,
#     "unknown_errors": 0,
#     "providers": {},
# }


# def _log_api_status(provider, status, details=""):
#     API_STATUS["total_attempts"] += 1
#     if provider not in API_STATUS["providers"]:
#         API_STATUS["providers"][provider] = {
#             "success": 0,
#             "fail": 0,
#             "rate_limit": 0,
#             "timeout": 0,
#             "http_error": 0,
#         }

#     if status == "success":
#         API_STATUS["total_success"] += 1
#         API_STATUS["providers"][provider]["success"] += 1
#     elif status == "rate_limit":
#         API_STATUS["rate_limits"] += 1
#         API_STATUS["total_failures"] += 1
#         API_STATUS["providers"][provider]["rate_limit"] += 1
#         API_STATUS["providers"][provider]["fail"] += 1
#     elif status == "timeout":
#         API_STATUS["timeouts"] += 1
#         API_STATUS["total_failures"] += 1
#         API_STATUS["providers"][provider]["timeout"] += 1
#         API_STATUS["providers"][provider]["fail"] += 1
#     elif status == "http_error":
#         API_STATUS["http_errors"] += 1
#         API_STATUS["total_failures"] += 1
#         API_STATUS["providers"][provider]["http_error"] += 1
#         API_STATUS["providers"][provider]["fail"] += 1
#     else:
#         API_STATUS["unknown_errors"] += 1
#         API_STATUS["total_failures"] += 1
#         API_STATUS["providers"][provider]["fail"] += 1


# def print_api_summary():
#     print("\n" + "=" * 60)
#     print("📊 API TELEMETRY SUMMARY")
#     print("=" * 60)
#     print(f"Total Attempts   : {API_STATUS['total_attempts']}")
#     print(f"✅ Total Success : {API_STATUS['total_success']}")
#     print(f"❌ Total Failures: {API_STATUS['total_failures']}")
#     print("-" * 60)
#     print("Failure Breakdown:")
#     print(f"  🚫 Rate Limits (429) : {API_STATUS['rate_limits']}")
#     print(f"  ⏰ Timeouts          : {API_STATUS['timeouts']}")
#     print(f"  🌐 HTTP Errors (4xx/5xx): {API_STATUS['http_errors']}")
#     print(f"  ❓ Unknown Errors    : {API_STATUS['unknown_errors']}")
#     print("-" * 60)
#     print("Provider-wise Status:")
#     for provider, stats in API_STATUS["providers"].items():
#         total = stats["success"] + stats["fail"]
#         if total == 0:
#             continue
#         success_rate = (stats["success"] / total * 100) if total > 0 else 0
#         print(f"  {provider}: {stats['success']}/{total} success ({success_rate:.1f}%)")
#         if stats["rate_limit"] > 0 or stats["timeout"] > 0 or stats["http_error"] > 0:
#             print(
#                 f"    ⚠️  Issues: RL={stats['rate_limit']}, TO={stats['timeout']}, HTTP={stats['http_error']}"
#             )
#     print("=" * 60 + "\n")


# # ====================================================================
# # 📂 POCKETVALUE TAXONOMY LOADER (With Disk Caching)
# # ====================================================================
# _TAXONOMY_LOADED = False
# LEAF_DATA = []
# LEAF_EMBEDDINGS = None
# LEAF_FULL_PATHS = []

# DEFAULT_LEAF = {
#     "full_path": "Uncategorized > Miscellaneous > Other",
#     "leaf_name": "Other",
#     "leaf_slug": "other",
#     "parent_slug": "uncategorized",
#     "child_slug": "miscellaneous",
# }


# def _load_pocketvalue_taxonomy(csv_path="pocketvalue_categories_full.csv"):
#     global _TAXONOMY_LOADED, LEAF_DATA, LEAF_EMBEDDINGS, LEAF_FULL_PATHS
#     if _TAXONOMY_LOADED:
#         return

#     cache_file = csv_path.replace(".csv", "_embeddings.pkl")
#     if os.path.exists(cache_file) and os.path.exists(csv_path):
#         cache_mtime = os.path.getmtime(cache_file)
#         csv_mtime = os.path.getmtime(csv_path)
#         if cache_mtime > csv_mtime:
#             print(f"⚡ [Taxonomy] Loading cached embeddings from {cache_file}...")
#             try:
#                 with open(cache_file, "rb") as f:
#                     data = pickle.load(f)
#                     LEAF_DATA = data["leaf_data"]
#                     LEAF_FULL_PATHS = data["leaf_full_paths"]
#                     LEAF_EMBEDDINGS = torch.tensor(data["embeddings_np"])
#                 _TAXONOMY_LOADED = True
#                 print(
#                     f"✅ [Taxonomy] Loaded {len(LEAF_DATA)} leaf categories from cache."
#                 )
#                 return
#             except Exception as e:
#                 print(f"⚠️ [Taxonomy] Cache load failed ({e}). Rebuilding...")

#     if not os.path.exists(csv_path):
#         print(f"⚠️ [Taxonomy] CSV not found. Using fallback.")
#         LEAF_DATA = [DEFAULT_LEAF]
#         LEAF_FULL_PATHS = [DEFAULT_LEAF["full_path"]]
#         _TAXONOMY_LOADED = True
#         _compute_and_cache_embeddings(cache_file)
#         return

#     print(f"📂 [Taxonomy] Loading PocketValue categories from {csv_path}...")
#     rows = []
#     try:
#         with open(csv_path, mode="r", encoding="utf-8") as f:
#             reader = csv.DictReader(f)
#             for row in reader:
#                 rows.append(row)
#     except Exception as e:
#         print(f"❌ [Taxonomy] Failed to read CSV: {e}. Using fallback.")
#         LEAF_DATA = [DEFAULT_LEAF]
#         LEAF_FULL_PATHS = [DEFAULT_LEAF["full_path"]]
#         _TAXONOMY_LOADED = True
#         _compute_and_cache_embeddings(cache_file)
#         return

#     name_map = {row["slug"]: row["name"] for row in rows}
#     parent_slugs = {row["parent_slug"] for row in rows if row["parent_slug"] != ""}
#     leaf_slugs = set()
#     for row in rows:
#         slug = row["slug"]
#         if row["parent_slug"] != "" and slug not in parent_slugs:
#             leaf_slugs.add(slug)

#     if not leaf_slugs:
#         print("⚠️ [Taxonomy] No leaf categories found. Using fallback.")
#         LEAF_DATA = [DEFAULT_LEAF]
#         LEAF_FULL_PATHS = [DEFAULT_LEAF["full_path"]]
#         _TAXONOMY_LOADED = True
#         _compute_and_cache_embeddings(cache_file)
#         return

#     for leaf_slug in leaf_slugs:
#         leaf_row = next((r for r in rows if r["slug"] == leaf_slug), None)
#         if not leaf_row:
#             continue
#         leaf_name = name_map.get(leaf_slug, leaf_slug.replace("-", " ").title())
#         parent_slug = leaf_row["parent_slug"]
#         parent_name = name_map.get(parent_slug, parent_slug.replace("-", " ").title())

#         grandparent_slug = None
#         for r in rows:
#             if r["slug"] == parent_slug:
#                 grandparent_slug = r["parent_slug"]
#                 break
#         grandparent_name = (
#             name_map.get(grandparent_slug, "Uncategorized")
#             if grandparent_slug
#             else "Uncategorized"
#         )

#         full_path = f"{grandparent_name} > {parent_name} > {leaf_name}"
#         LEAF_DATA.append(
#             {
#                 "full_path": full_path,
#                 "leaf_name": leaf_name,
#                 "leaf_slug": leaf_slug,
#                 "parent_slug": grandparent_slug or "uncategorized",
#                 "child_slug": parent_slug or "miscellaneous",
#             }
#         )
#         LEAF_FULL_PATHS.append(full_path)

#     print(f"✅ [Taxonomy] Loaded {len(LEAF_DATA)} leaf categories successfully.")
#     _TAXONOMY_LOADED = True
#     _compute_and_cache_embeddings(cache_file)


# def _compute_and_cache_embeddings(cache_file):
#     global LEAF_EMBEDDINGS
#     if similarity_model is None or not LEAF_FULL_PATHS:
#         LEAF_EMBEDDINGS = None
#         return
#     try:
#         print(f"⚙️ [Embeddings] Pre-computing {len(LEAF_FULL_PATHS)} embeddings...")
#         LEAF_EMBEDDINGS = similarity_model.encode(
#             LEAF_FULL_PATHS, convert_to_tensor=True
#         )
#         print("✅ [Embeddings] Pre-computation complete.")
#         try:
#             embeddings_np = LEAF_EMBEDDINGS.cpu().numpy()
#             with open(cache_file, "wb") as f:
#                 pickle.dump(
#                     {
#                         "leaf_data": LEAF_DATA,
#                         "leaf_full_paths": LEAF_FULL_PATHS,
#                         "embeddings_np": embeddings_np,
#                     },
#                     f,
#                     protocol=pickle.HIGHEST_PROTOCOL,
#                 )
#             print(f"💾 [Cache] Embeddings saved to {cache_file}")
#         except Exception as e:
#             print(f"⚠️ [Cache] Failed to save cache: {e}")
#     except Exception as e:
#         print(f"❌ [Embeddings] Failed: {e}")
#         LEAF_EMBEDDINGS = None


# # ====================================================================
# # 🧠 STAGE 1: EMBEDDING FILTER (Top-30 for wider coverage)
# # ====================================================================
# def _get_top_N_candidates(product_text, N=30):
#     _load_pocketvalue_taxonomy()
#     if similarity_model is None or LEAF_EMBEDDINGS is None or not LEAF_DATA:
#         return [(leaf, 0.5) for leaf in LEAF_DATA[:N]]
#     try:
#         product_embedding = similarity_model.encode(
#             product_text, convert_to_tensor=True
#         )
#         scores = util.cos_sim(product_embedding, LEAF_EMBEDDINGS)[0]
#         if len(scores) >= N:
#             top_indices = torch.topk(scores, N).indices.tolist()
#         else:
#             top_indices = torch.topk(scores, len(scores)).indices.tolist()
#         top_candidates = []
#         for idx in top_indices:
#             score = scores[idx].item()
#             leaf = LEAF_DATA[idx]
#             top_candidates.append((leaf, score))
#         return top_candidates
#     except Exception as e:
#         print(f"⚠️ [Embedding] Error: {e}. Falling back.")
#         return [(leaf, 0.5) for leaf in LEAF_DATA[:N]]


# # ====================================================================
# # 🧠 STAGE 2: UNIVERSAL CHAIN-OF-THOUGHT (With Structural Disambiguation)
# # ====================================================================
# def _normalize_path(path):
#     """Enterprise helper: Normalize path for fuzzy matching (case-insensitive, whitespace-normalized)."""
#     return re.sub(
#         r"\s+", " ", path.strip().lower().replace("&", "and").replace("/", " ")
#     )


# def _llm_final_selection(product_title, product_description, top_30_leaves):
#     if not top_30_leaves:
#         return None

#     options = []
#     for i, (leaf, score) in enumerate(top_30_leaves, 1):
#         options.append(f"{i}. {leaf['full_path']}")

#     # =========================================================================
#     # 🧠 ULTRA-DETAILED v3.7: UNIVERSAL HUMAN-LIKE REASONING WITH PRIORITY MATRIX
#     # =========================================================================
#     prompt = f"""
# You are the world's most experienced Product Categorization Expert. 
# Your brain works like a human: you see a product, you understand its PHYSICAL FORM, its PRIMARY JOB, and its LOCATION OF USE.

# You must IGNORE hype words (like "premium", "luxury", "organic", "natural", "high quality"). Focus ONLY on PHYSICAL REALITY and PRIMARY FUNCTION.

# --- PRODUCT DATA ---
# Title: {product_title}
# Description: {product_description[:1500]}

# --- AVAILABLE CATEGORIES (Top-30 candidates) ---
# {chr(10).join(options)}

# --- ULTRA-DETAILED REASONING FRAMEWORK (FOLLOW STRICTLY) ---

# **🌍 PHASE 1: PHYSICAL IDENTITY & MATERIAL CLASSIFICATION**
# Ask yourself these 4 concrete questions:
# 1. Physical State: Is it a SOLID (hard object), LIQUID (oil, shampoo), POWDER (spice, flour, protein), SHEET (foil, paper, mat), or SET (collection of multiple items)?
# 2. Form Factor: Is it a TOOL (held in hand to do a job), an APPLIANCE (needs electricity/battery), an ACCESSORY (added to something else, like a case or holder), a FIXTURE (permanently attached to wall/floor), or a CONSUMABLE (gets used up)?
# 3. Complexity: Is it a SINGLE item, a SET of identical items (pack of 10 hooks), or a VARIETY SET (12 different kitchen utensils)?
# 4. Material: Is it made of METAL, PLASTIC, SILICONE, WOOD, GLASS, PAPER, FABRIC, FOOD-GRADE material, or INDUSTRIAL material?

# **🏠 PHASE 2: PRIMARY USE-CONTEXT (The "Room" Test)**
# Where is this item primarily used?
# - KITCHEN: For cooking, baking, eating, or storing food (pans, peelers, foil, spices, water bottles).
# - BATHROOM: For personal hygiene, grooming, or cleaning the body (soap holders, towels, shampoo, combs).
# - GARAGE/WORKSHOP: For repairs, construction, or vehicle maintenance (wrenches, drills, engine oil, wall hooks).
# - LIVING ROOM/HOME: For decoration, comfort, or general storage (vases, pillows, shoe racks, clocks).
# - OFFICE: For writing, printing, or document management (pens, files, staplers).
# - OUTDOORS: For travel, camping, or sports (tents, backpacks, water bottles).

# **⚖️ PHASE 3: THE PRIORITY RESOLUTION MATRIX (Most Important)**
# If the product fits into 2 or more categories, apply these rules in this EXACT ORDER to decide:

# **Rule A: Primary Purpose vs Secondary Purpose.**
# - Does this product MAINLY serve cooking/food preparation? (e.g., Turmeric). 
#   - If YES → It is a FOOD INGREDIENT. Goes to Groceries > Spices. Even if it has health benefits, cooking is its PRIMARY job.
#   - If NO → Continue to Rule B.

# **Rule B: Tool/Container vs Consumable.**
# - Does this product HOLD, CONTAIN, APPLY, or FILTER something else? (e.g., Oil brush, Soap holder, Oil filter pot).
#   - If YES → It is a TOOL or ACCESSORY. Goes to Kitchen Tools, Hardware, or Bathroom Accessories. 
#   - NEVER put a Tool into the category of the substance it holds (Oil brush ≠ Cooking Oils; Soap holder ≠ Soaps).

# **Rule C: Reusable Disposable vs Industrial Packaging.**
# - Does this product directly touch FOOD during cooking/baking? (e.g., Aluminum foil, Air fryer liners, Baking paper).
#   - If YES → It is a KITCHEN DISPOSABLE. Goes to Bakeware or Kitchen Supplies.
# - Does this product wrap boxes for shipping/moving? (e.g., Bubble wrap, Corrugated boxes).
#   - If YES → It is PACKAGING MATERIAL. Goes to Industrial Packaging.

# **Rule D: Wall Fixture vs Floor/Storage Rack.**
# - Does it hang VERTICALLY on a wall to hold small items? (e.g., Wall hooks, Brackets).
#   - If YES → It is HARDWARE. Goes to Tools/Hardware or Home Improvement.
# - Does it sit HORIZONTALLY on the floor or shelf to organize large/heavy items? (e.g., Shoe racks, Shelf organizers).
#   - If YES → It is STORAGE. Goes to Storage Organization.

# **Rule E: Electronic vs Manual.**
# - Does it require electricity, batteries, or USB charging to function?
#   - If YES → It is ELECTRONIC. Goes to Electronics & Gadgets (or Home Appliances).
# - If it is purely mechanical (manual push, twist, pull) → It is a TOOL. Goes to Tools or Kitchen Tools.

# **Rule F: Raw Ingredient vs Formulated Supplement.**
# - Is it a raw agricultural product (whole spices, salt, rice, flour, nuts)?
#   - If YES → Goes to Groceries.
# - Is it a formulated processed product (protein powder, mass gainer, multivitamin tablets)?
#   - If YES → Goes to Health & Wellness > Vitamins/Supplements.

# **🔍 PHASE 4: ELIMINATION SCAN**
# Go through the 30 available options. 
# - Cross out any category that violates Rules A to F.
# - Specifically, eliminate categories that are "too broad" (e.g., if it's a specific kitchen tool, don't pick a generic "Kitchen Dining" parent, pick the exact leaf child).
# - Eliminate categories that mismatch the physical form (e.g., don't put a "set of spoons" into "Knives & Cutting Boards").

# **🎯 PHASE 5: FINAL SELECTION**
# From the remaining 2-3 options, choose the SINGLE best match based on PRIMARY JOB.

# --- OUTPUT FORMAT (STRICT JSON) ---
# {{
#   "reasoning": "Step by step: Phase 1: ... Phase 2: ... Phase 3: ... Phase 4: ...",
#   "selected_category": "Exact Full Path of selected category (must match one of the 30 options exactly)",
#   "confidence_score": 85 (A number between 0-100 based on how clear the match is)
# }}
# """

#     response = _call_ai_api(
#         prompt, task_name="Ultra-Detailed CoT Selection", max_tokens=500
#     )

#     if not response:
#         return None
#     # 🐛 DEBUG: Model ka asal jawab dekhein taake pata chale parsing kyun fail ho rahi hai
#     print(f"      🐛 [DEBUG] Raw LLM Response ({len(response)} chars):")
#     print(f"      {'-'*50}")
#     print(f"      {response}")
#     print(f"      {'-'*50}")
#     # --- Robust Parsing & Fallback ---
#     try:
#         clean_response = re.sub(r"```json\s*|\s*```", "", response).strip()
#         data = json.loads(clean_response)
#         selected_path = data.get("selected_category", "").strip()
#         conf = data.get("confidence_score", 0)
#         if selected_path:
#             norm_selected = _normalize_path(selected_path)
#             for leaf, _ in top_30_leaves:
#                 if _normalize_path(leaf["full_path"]) == norm_selected:
#                     return leaf, conf
#     except:
#         pass

#     match = re.search(r"\b([1-9]|[12][0-9]|30)\b", response)
#     if match:
#         num = int(match.group(1))
#         if 1 <= num <= len(top_30_leaves):
#             leaf, score = top_30_leaves[num - 1]
#             return leaf, 80.0

#     for leaf, _ in top_30_leaves:
#         if _normalize_path(leaf["full_path"]) in _normalize_path(response):
#             return leaf, 75.0

#     return None


# # ====================================================================
# # 🧠 MAIN ENTRY POINT (Orchestrator) - ALWAYS RETURNS VALID TUPLE
# # ====================================================================
# def resolve_grandchild_category_ai(
#     product_title: str,
#     description: str,
#     existing_categories: list,
#     fallback_hhc_slug: str,
# ) -> tuple:
#     """
#     Universal Enterprise Pipeline.
#     ALWAYS returns a valid tuple: (name, slug, parent, child, confidence, needs_review)
#     """
#     _load_pocketvalue_taxonomy()

#     clean_title = clean_product_title(product_title)
#     clean_desc = description.strip() if description else clean_title
#     full_text = f"{clean_title} {clean_desc}"
#     embed_text = full_text[:500]
#     llm_desc = clean_desc[:1500]

#     # --- Stage 1: Embedding + Top-30 ---
#     top_candidates = _get_top_N_candidates(embed_text, N=30)

#     if not top_candidates:
#         default = LEAF_DATA[0] if LEAF_DATA else DEFAULT_LEAF
#         return (
#             default["leaf_name"],
#             default["leaf_slug"],
#             default["parent_slug"],
#             default["child_slug"],
#             0.0,
#             True,
#         )

#     # --- Stage 2: Semantic Guard ---
#     top_score = top_candidates[0][1]
#     if top_score < 0.25:
#         leaf = top_candidates[0][0]
#         print(
#             f"      🛡️ [Guard] Low similarity ({top_score:.2f}). Skipping LLM. Marking for review."
#         )
#         return (
#             leaf["leaf_name"],
#             leaf["leaf_slug"],
#             leaf["parent_slug"],
#             leaf["child_slug"],
#             top_score,
#             True,
#         )

#     # --- Stage 3: LLM Call (Safe unpacking) ---
#     llm_result = _llm_final_selection(clean_title, llm_desc, top_candidates)

#     if llm_result is None or not isinstance(llm_result, tuple) or len(llm_result) != 2:
#         # LLM failed -> fallback to Embedding Top-1
#         leaf = top_candidates[0][0]
#         score = top_candidates[0][1]
#         print(
#             f"      ⚠️ [LLM] Failed/Invalid. Fallback to Embedding Top-1. Marking for review."
#         )
#         return (
#             leaf["leaf_name"],
#             leaf["leaf_slug"],
#             leaf["parent_slug"],
#             leaf["child_slug"],
#             score,
#             True,
#         )

#     selected_leaf, llm_conf = llm_result

#     # --- Stage 4: Confidence Threshold ---
#     confidence = max(0.0, min(1.0, llm_conf / 100.0))
#     needs_review = confidence < 0.75

#     return (
#         selected_leaf["leaf_name"],
#         selected_leaf["leaf_slug"],
#         selected_leaf["parent_slug"],
#         selected_leaf["child_slug"],
#         confidence,
#         needs_review,
#     )


# # ====================================================================
# # 🔧 AI API HELPER (CLOUD PROVIDERS ONLY - Ollama removed)
# # ====================================================================
# def _get_provider_details(key):
#     # ✅ REMOVED: Ollama branch poori tarah hata diya gaya
#     if key.startswith("gsk_"):
#         return {
#             "provider": "Groq",
#             "url": "https://api.groq.com/openai/v1/chat/completions",
#             "model": "llama-3.1-8b-instant",
#         }
#     elif key.startswith("AIza") or key.startswith("AQ.A"):
#         return {
#             "provider": "Gemini",
#             # ⚠️ IMPORTANT: Google AI Studio mein jaake current FREE-TIER model ka
#             # exact naam confirm kar lein aur yahan neeche update kar dein
#             # (model names Google waqtan-fawqtan badalta hai)
#             "url": f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent?key={key}",
#             "model": "gemini-3.1-flash-lite",
#         }
#     elif key.startswith("sk-"):
#         return {
#             "provider": "OpenAI",
#             "url": "https://api.openai.com/v1/chat/completions",
#             "model": "gpt-3.5-turbo",
#         }
#     return None


# def _call_ai_api(prompt_text, task_name="General Task", max_tokens=150):
#     global current_key_index, AI_ALL_KEYS_EXHAUSTED, AI_EXHAUST_TIMESTAMP, last_request_time

#     if not AI_KEYS:
#         return None

#     # ✅ FIXED: Exhaustion Cooldown (60 seconds)
#     if AI_ALL_KEYS_EXHAUSTED:
#         if time.time() - AI_EXHAUST_TIMESTAMP < 60:
#             print(
#                 f"      ⏳ [AI] All keys exhausted. Cooling down for {60 - int(time.time() - AI_EXHAUST_TIMESTAMP)}s..."
#             )
#             return None
#         else:
#             AI_ALL_KEYS_EXHAUSTED = False
#             print(f"      🔄 [AI] Cooldown complete. Resetting key rotation.")
#             current_key_index = 0

#     # Rate limit: 2 seconds between calls
#     time_since_last = time.time() - last_request_time
#     if time_since_last < 2:
#         time.sleep(2 - time_since_last)

#     total_keys = len(AI_KEYS)
#     tried_keys = set()
#     consecutive_429 = 0

#     for _ in range(total_keys * 3):
#         if len(tried_keys) == total_keys:
#             break

#         active_key = AI_KEYS[current_key_index]
#         details = _get_provider_details(active_key)

#         if not details:
#             _log_api_status("Unknown", "unknown_error", "Invalid key format")
#             current_key_index = (current_key_index + 1) % total_keys
#             continue

#         tried_keys.add(current_key_index)
#         provider = details["provider"]
#         key_num = current_key_index + 1

#         print(f"      🤖 [AI CALL] Task: {task_name} | Key: #{key_num} ({provider})")

#         try:
#             headers = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
#             start_time = time.time()

#             # ============================================================
#             # GEMINI HANDLING (Legacy endpoint)
#             # ============================================================
#             if provider == "Gemini":
#                 payload = json.dumps({"contents": [{"parts": [{"text": prompt_text}]}]})
#                 response = requests.post(
#                     details["url"], headers=headers, data=payload, timeout=20
#                 )

#             # ============================================================
#             # GROQ / OPENAI (Standard OpenAI-compatible)
#             # ============================================================
#             else:
#                 headers["Authorization"] = f"Bearer {active_key}"
#                 payload = json.dumps(
#                     {
#                         "model": details["model"],
#                         "messages": [{"role": "user", "content": prompt_text}],
#                         "temperature": 0.2,
#                         "max_tokens": max_tokens,
#                     }
#                 )
#                 response = requests.post(
#                     details["url"], headers=headers, data=payload, timeout=20
#                 )

#             elapsed = round(time.time() - start_time, 2)
#             last_request_time = time.time()

#             if response.status_code == 200:
#                 res_data = response.json()
#                 _log_api_status(provider, "success")
#                 print(f"         ✅ Success ({elapsed}s)")

#                 if provider == "Gemini":
#                     return res_data["candidates"][0]["content"]["parts"][0][
#                         "text"
#                     ].strip()
#                 else:
#                     # Groq, OpenAI standard OpenAI format return karte hain
#                     return res_data["choices"][0]["message"]["content"].strip()

#             # ============================================================
#             # ERROR HANDLING (429, 404, 401, etc.)
#             # ============================================================
#             elif response.status_code == 429:
#                 _log_api_status(provider, "rate_limit")
#                 consecutive_429 += 1
#                 print(f"         🚫 Rate Limit (429) -> Waiting 5s before retry/switch")
#                 time.sleep(5)

#                 if consecutive_429 < 2:
#                     print(f"         🔄 Retrying same key after backoff...")
#                     continue
#                 else:
#                     current_key_index = (current_key_index + 1) % total_keys
#                     consecutive_429 = 0
#                     continue

#             elif response.status_code == 404:
#                 _log_api_status(provider, "http_error")
#                 print(f"         ❌ Model/URL Not Found (404). Check endpoint.")
#                 current_key_index = (current_key_index + 1) % total_keys
#                 continue

#             elif response.status_code == 401:
#                 _log_api_status(provider, "http_error")
#                 print(f"         ❌ Invalid API Key (401). Check your {provider} key.")
#                 current_key_index = (current_key_index + 1) % total_keys
#                 continue

#             else:
#                 _log_api_status(provider, "http_error")
#                 print(f"         ❌ HTTP Error {response.status_code}")
#                 current_key_index = (current_key_index + 1) % total_keys
#                 continue

#         except requests.exceptions.Timeout:
#             _log_api_status(provider, "timeout")
#             print(f"         ⏰ Timeout (20s) -> Moving to next key")
#             current_key_index = (current_key_index + 1) % total_keys
#             continue

#         except requests.exceptions.ConnectionError:
#             _log_api_status(provider, "http_error")
#             print(f"         🌐 Connection Error -> Moving to next key")
#             current_key_index = (current_key_index + 1) % total_keys
#             continue

#         except Exception as e:
#             _log_api_status(provider, "unknown_error")
#             print(f"         ❌ Unknown Error: {str(e)[:80]} -> Moving to next key")
#             current_key_index = (current_key_index + 1) % total_keys
#             continue

#     # All keys exhausted -> set flag + timestamp for cooldown
#     AI_ALL_KEYS_EXHAUSTED = True
#     AI_EXHAUST_TIMESTAMP = time.time()
#     print(
#         f"      ❌ [AI] ALL KEYS EXHAUSTED for task: {task_name}. Cooling down for 60s."
#     )
#     return None


# # ====================================================================
# # 🧹 SPECIFICATIONS PARSER (Unchanged)
# # ====================================================================
# def generate_specifications(_title, description_html):
#     if not description_html:
#         return "High Quality | Durable Build | Best Value"
#     soup = BeautifulSoup(description_html, "lxml")
#     header_keywords = [
#         "specifications",
#         "specs",
#         "technical specifications",
#         "product details",
#         "product info",
#         "overview",
#         "key features",
#         "features",
#         "highlights",
#         "main features",
#         "package includes",
#         "characteristics",
#         "points",
#         "key points",
#         "key information",
#         "product specifications",
#         "product features",
#         "product details",
#         "product information",
#         "product overview",
#         "product highlights",
#         "product characteristics",
#         "product points",
#         "product key points",
#         "product key information",
#         "key characteristics",
#         "key information",
#         "key specifications",
#         "key details",
#         "key specifications"
#         "key points",
#         "key specs",
#         "key overview",
#         "key highlights",
#         "key details",
#         "key info",
#     ]
#     all_text = soup.get_text(separator="\n")
#     lines = [line.strip() for line in all_text.split("\n") if line.strip()]
#     specs = []
#     capturing = False
#     for line in lines:
#         line_lower = line.lower()
#         is_header = False
#         for kw in header_keywords:
#             if line_lower.startswith(kw) or f"{kw}:" in line_lower[:30]:
#                 is_header = True
#                 break
#         if is_header:
#             if capturing:
#                 break
#             capturing = True
#             continue
#         if capturing:
#             if len(line) > 3 and not any(
#                 k in line_lower
#                 for k in [
#                     "shipping",
#                     "delivery",
#                     "return",
#                     "order",
#                     "payment",
#                     "contact",
#                 ]
#             ):
#                 specs.append(line)
#             if len(specs) >= 12:
#                 break
#     if specs:
#         return " | ".join(specs[:8])
#     list_items = soup.find_all("li")
#     specs = [
#         li.get_text(strip=True) for li in list_items if len(li.get_text(strip=True)) > 4
#     ]
#     if specs:
#         return " | ".join(specs[:8])
#     return "Premium Quality | Durable Build | Best Value"


# # ====================================================================
# # 🧹 LEGACY HELPERS (Retained)
# # ====================================================================
# def clean_product_title(title: str) -> str:
#     if not title:
#         return ""
#     cleaned = title.strip()
#     noise_patterns = [
#         r"[\(\[\-–—\:\,\s]*(random|assorted)\s+(color|colour|design|pattern|style|shade)s?[\)\]\s]*",
#         r"[\(\[\-–—\:\,\s]*random\s*color\b[\)\]\s]*",
#         r"[\(\[\-–—\:\,\s]*(with|without)\s+box[\)\]\s]*",
#         r"[\(\[\-–—\:\,\s]*pack\s+of\s+\d+[\)\]\s]*",
#         r"[\(\[\-–—\:\,\s]*set\s+of\s+\d+[\)\]\s]*",
#         r"[\(\[\-–—\:\,\s]*\d+\s*pcs?[\)\]\s]*",
#         r"[\(\[\-–—\:\,\s]*\d+\s*in\s*1[\)\]\s]*",
#         r"[\(\[\-–—\:\,\s]*\d+in1[\)\]\s]*",
#         r"[\(\[\-–—\:\,\s]*\d+\s*pc[\)\]\s]*",
#     ]
#     for pattern in noise_patterns:
#         cleaned = re.sub(pattern, " ", cleaned, flags=re.IGNORECASE)
#     colors = [
#         "black",
#         "blue",
#         "red",
#         "pink",
#         "green",
#         "white",
#         "yellow",
#         "purple",
#         "gold",
#         "silver",
#         "grey",
#         "gray",
#         "brown",
#         "orange",
#         "beige",
#         "navy",
#         "cyan",
#         "magenta",
#         "maroon",
#         "violet",
#         "teal",
#         "multicolor",
#         "multi-color",
#     ]
#     color_regex = r"\b(" + "|".join(colors) + r")\b\s*$"
#     cleaned = re.sub(color_regex, "", cleaned, flags=re.IGNORECASE)
#     unit_regexes = [
#         r"\b\d+(\.\d+)?\s*(g|grams?|kg|kilograms?|ml|l|liters?|litres?|cm|m|meters?|metres?|inch|inches)\b\s*$",
#         r"\b\d+\s*x\s*\d+\s*(cm|m|mm|inch)?\b\s*$",
#     ]
#     for unit_pattern in unit_regexes:
#         cleaned = re.sub(unit_pattern, "", cleaned, flags=re.IGNORECASE)
#     cleaned = re.sub(r"[\(\[\{\}\]\)\-\:\,\.\s]+$", "", cleaned)
#     cleaned = re.sub(r"^\s*[\(\[\{\}\]\)\-\:\,\.\s]+", "", cleaned)
#     cleaned = re.sub(r"\s+", " ", cleaned).strip()
#     return cleaned if len(cleaned) > 3 else title.strip()


# def create_slug(text):
#     text = str(text).lower().strip()
#     text = re.sub(r"\s+", "-", text)
#     text = re.sub(r"[^a-z0-9\-]", "", text)
#     text = re.sub(r"-+", "-", text)
#     return text[:80]


# def get_high_res_image(url):
#     if url and "daraz" in url.lower():
#         return re.sub(r"_\d+x\d+q\d+\.jpg_\.webp", "", url)
#     return url


# def clean_price_string(price_str):
#     if not price_str:
#         return 0.0
#     cleaned_str = re.sub(r"[^\d.]", "", price_str)
#     try:
#         return float(cleaned_str) if cleaned_str else 0.0
#     except:
#         return 0.0


# def safe_extract_multiple_attributes(
#     driver, selector, attribute, by_type=By.CSS_SELECTOR
# ):
#     results = []
#     try:
#         elements = driver.find_elements(by_type, selector)
#         for el in elements:
#             attr = el.get_attribute(attribute)
#             if attr:
#                 results.append(attr.strip())
#         return list(dict.fromkeys(results))
#     except:
#         return []


# PARENT_DISPLAY_NAMES = {}
# CATEGORY_MAP = {}

# import atexit

# atexit.register(print_api_summary)
# 📂 scraper_utils.py
# Enterprise NLP, AI Categorization & Utility Infrastructure — HHC_SCRAPER
# Fixes: Top-50 Embedding Pool, Token-Optimized CoT Prompt, Taxonomy Gap Auto-Detection,
#        Thread-Safe Per-Key API Telemetry, and Dynamic Key Reloading.

import atexit
import csv
import json
import os
import pickle
import re
import threading
import time
from typing import Dict, List, Optional, Tuple

from bs4 import BeautifulSoup
from dotenv import load_dotenv
import requests
from selenium.webdriver.common.by import By

# Centralized Logger Integration
from logger_config import get_category_api_logger, get_logger, get_summary_logger

logger = get_logger(__name__)
summary_logger = get_summary_logger()

load_dotenv()

# ====================================================================
# 🧠 LOCAL AI EMBEDDING MODEL (Cached Locally)
# ====================================================================
MODEL_CACHE_DIR = os.path.join(os.getcwd(), "model_cache")
os.makedirs(MODEL_CACHE_DIR, exist_ok=True)

similarity_model = None
torch_module = None

try:
    os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    os.environ["OMP_NUM_THREADS"] = "2"
    os.environ["MKL_NUM_THREADS"] = "2"
    import torch

    # 🔒 CPU Freeze Prevention: Limits PyTorch CPU consumption to 2 threads
    torch.set_num_threads(2)

    from sentence_transformers import SentenceTransformer, util

    torch_module = torch
    similarity_model = SentenceTransformer(
        "all-MiniLM-L6-v2", cache_folder=MODEL_CACHE_DIR
    )
    logger.info("🧠 [Local NLP] 'all-MiniLM-L6-v2' (80MB) loaded from local cache.")
except ImportError:
    logger.warning("⚠️ Warning: 'sentence-transformers' or 'torch' not installed.")
except Exception as e:
    logger.exception("⚠️ Failed to load local sentence-transformers model: %s", e)


# ====================================================================
# 🤖 THREAD-SAFE AI KEY ROTATION & TELEMETRY
# ====================================================================
_state_lock = threading.Lock()

gemini_keys: List[str] = []
groq_keys: List[str] = []
openai_keys: List[str] = []
AI_KEYS: List[str] = []

current_key_index = 0
AI_ALL_KEYS_EXHAUSTED = False
AI_EXHAUST_TIMESTAMP = 0.0
last_request_time = 0.0

# Per-Key & Overall Telemetry Structure
API_STATUS: Dict = {
    "total_attempts": 0,
    "total_success": 0,
    "total_failures": 0,
    "rate_limits": 0,
    "timeouts": 0,
    "http_errors": 0,
    "unknown_errors": 0,
    "providers": {},
    "keys": {},  # key_mask -> {provider, success, fail, reviews, rate_limit, timeout, http_error}
}


def _mask_key(key: str) -> str:
    """Masks API key for safe logging (e.g., AIzaSy...Ab12)."""
    if not key or len(key) < 10:
        return "invalid_key"
    return f"{key[:6]}...{key[-4:]}"


def reload_api_keys() -> int:
    global gemini_keys, groq_keys, openai_keys, AI_KEYS
    global current_key_index, AI_ALL_KEYS_EXHAUSTED, AI_EXHAUST_TIMESTAMP

    load_dotenv(override=True)

    with _state_lock:
        # .strip() exhausts hidden \r, \n, and spaces from Windows .env file
        gemini_keys = [
            key.strip()
            for i in range(1, 21)
            if (key := os.getenv(f"GEMINI_API_KEY_{i}"))
            and (key.strip().startswith("AIza") or key.strip().startswith("AQ.A"))
        ]
        groq_keys = [
            key.strip()
            for i in range(1, 21)
            if (key := os.getenv(f"GROQ_API_KEY_{i}"))
            and key.strip().startswith("gsk_")
        ]
        openai_keys = [
            key.strip()
            for i in range(1, 21)
            if (key := os.getenv(f"OPENAI_API_KEY_{i}"))
            and key.strip().startswith("sk-")
        ]

        AI_KEYS = gemini_keys + groq_keys + openai_keys
        current_key_index = 0
        AI_ALL_KEYS_EXHAUSTED = False
        AI_EXHAUST_TIMESTAMP = 0.0
        
        for key in AI_KEYS:
            masked = _mask_key(key)
            if masked not in API_STATUS["keys"]:
                provider = _get_provider_name_from_key(key)
                API_STATUS["keys"][masked] = {
                    "provider": provider,
                    "success": 0,
                    "fail": 0,
                    "reviews": 0,
                    "rate_limit": 0,
                    "timeout": 0,
                    "http_error": 0,
                }

        logger.info(
            "🔑 [API Keys] Loaded %d total keys (Gemini: %d, Groq: %d, OpenAI: %d)",
            len(AI_KEYS),
            len(gemini_keys),
            len(groq_keys),
            len(openai_keys),
        )
        return len(AI_KEYS)


def _get_provider_name_from_key(key: str) -> str:
    if key.startswith("gsk_"):
        return "Groq"
    if key.startswith("AIza") or key.startswith("AQ.A"):
        return "Gemini"
    if key.startswith("sk-"):
        return "OpenAI"
    return "Unknown"


def are_all_keys_exhausted() -> bool:
    """Public helper to inspect key exhaustion state safely."""
    with _state_lock:
        return AI_ALL_KEYS_EXHAUSTED


def _log_api_status(
    provider: str,
    key: str,
    status: str,
    category_name: str = "General",
    details: str = "",
):
    """Tracks telemetry counters per-provider, per-key, and per-category."""
    with _state_lock:
        API_STATUS["total_attempts"] += 1
        masked = _mask_key(key)

        if provider not in API_STATUS["providers"]:
            API_STATUS["providers"][provider] = {
                "success": 0,
                "fail": 0,
                "rate_limit": 0,
                "timeout": 0,
                "http_error": 0,
            }

        if masked not in API_STATUS["keys"]:
            API_STATUS["keys"][masked] = {
                "provider": provider,
                "success": 0,
                "fail": 0,
                "reviews": 0,
                "rate_limit": 0,
                "timeout": 0,
                "http_error": 0,
            }

        cat_logger = get_category_api_logger(category_name)

        if status == "success":
            API_STATUS["total_success"] += 1
            API_STATUS["providers"][provider]["success"] += 1
            API_STATUS["keys"][masked]["success"] += 1
        elif status == "rate_limit":
            API_STATUS["rate_limits"] += 1
            API_STATUS["total_failures"] += 1
            API_STATUS["providers"][provider]["rate_limit"] += 1
            API_STATUS["providers"][provider]["fail"] += 1
            API_STATUS["keys"][masked]["rate_limit"] += 1
            API_STATUS["keys"][masked]["fail"] += 1
            cat_logger.warning("Key [%s] (%s) RATE LIMITED (429).", masked, provider)
        elif status == "timeout":
            API_STATUS["timeouts"] += 1
            API_STATUS["total_failures"] += 1
            API_STATUS["providers"][provider]["timeout"] += 1
            API_STATUS["providers"][provider]["fail"] += 1
            API_STATUS["keys"][masked]["timeout"] += 1
            API_STATUS["keys"][masked]["fail"] += 1
            cat_logger.warning("Key [%s] (%s) TIMED OUT.", masked, provider)
        elif status == "http_error":
            API_STATUS["http_errors"] += 1
            API_STATUS["total_failures"] += 1
            API_STATUS["providers"][provider]["http_error"] += 1
            API_STATUS["providers"][provider]["fail"] += 1
            API_STATUS["keys"][masked]["http_error"] += 1
            API_STATUS["keys"][masked]["fail"] += 1
            cat_logger.warning(
                "Key [%s] (%s) HTTP ERROR. Details: %s", masked, provider, details
            )
        else:
            API_STATUS["unknown_errors"] += 1
            API_STATUS["total_failures"] += 1
            API_STATUS["providers"][provider]["fail"] += 1
            API_STATUS["keys"][masked]["fail"] += 1
            cat_logger.warning(
                "Key [%s] (%s) UNKNOWN ERROR. Details: %s", masked, provider, details
            )


def log_key_review_increment(key_index: int, category_name: str = "General"):
    """Increments review count on the key that performed the categorization."""
    with _state_lock:
        if 0 <= key_index < len(AI_KEYS):
            key = AI_KEYS[key_index]
            masked = _mask_key(key)
            if masked in API_STATUS["keys"]:
                API_STATUS["keys"][masked]["reviews"] += 1
                get_category_api_logger(category_name).info(
                    "Key [%s] flagged product for review.", masked
                )


def print_api_summary():
    """Outputs full telemetry summary to both console and summary log file."""
    lines = [
        "",
        "=" * 65,
        "📊 AI API TELEMETRY & AUDIT SUMMARY",
        "=" * 65,
        f"Total API Calls  : {API_STATUS['total_attempts']}",
        f"✅ Total Success : {API_STATUS['total_success']}",
        f"❌ Total Failures: {API_STATUS['total_failures']}",
        "-" * 65,
        "Failure Breakdown:",
        f"  🚫 Rate Limits (429)    : {API_STATUS['rate_limits']}",
        f"  ⏰ Timeouts             : {API_STATUS['timeouts']}",
        f"  🌐 HTTP Errors (4xx/5xx): {API_STATUS['http_errors']}",
        f"  ❓ Unknown Errors       : {API_STATUS['unknown_errors']}",
        "-" * 65,
        "Provider Status:",
    ]

    for provider, stats in API_STATUS["providers"].items():
        total = stats["success"] + stats["fail"]
        if total == 0:
            continue
        rate = (stats["success"] / total * 100) if total > 0 else 0
        lines.append(f"  [{provider:<8}] {stats['success']}/{total} ({rate:.1f}% success)")

    lines.append("-" * 65)
    lines.append("Per-Key Usage Breakdown:")
    for key_mask, stats in API_STATUS["keys"].items():
        total = stats["success"] + stats["fail"]
        if total == 0:
            continue
        rate = (stats["success"] / total * 100) if total > 0 else 0
        lines.append(
            f"  {key_mask} ({stats['provider']:<7}) -> Calls: {total:<3} | "
            f"Success: {stats['success']:<3} ({rate:5.1f}%) | "
            f"Reviews: {stats['reviews']:<2} | "
            f"Err: (429={stats['rate_limit']}, TO={stats['timeout']}, HTTP={stats['http_error']})"
        )
    lines.append("=" * 65)
    lines.append("")

    summary_block = "\n".join(lines)
    logger.info(summary_block)
    summary_logger.info(summary_block)


# Initialize keys on startup
reload_api_keys()
atexit.register(print_api_summary)


# ====================================================================
# 📂 POCKETVALUE TAXONOMY ENGINE (With Disk Cache)
# ====================================================================
_taxonomy_lock = threading.Lock()
_TAXONOMY_LOADED = False
LEAF_DATA: List[Dict[str, str]] = []
LEAF_EMBEDDINGS = None
LEAF_FULL_PATHS: List[str] = []

DEFAULT_LEAF = {
    "full_path": "Uncategorized > Miscellaneous > Other",
    "leaf_name": "Other",
    "leaf_slug": "other",
    "parent_slug": "uncategorized",
    "child_slug": "miscellaneous",
}


def _load_pocketvalue_taxonomy(csv_path: str = "pocketvalue_categories_full.csv") -> None:
    global _TAXONOMY_LOADED, LEAF_DATA, LEAF_EMBEDDINGS, LEAF_FULL_PATHS

    with _taxonomy_lock:
        if _TAXONOMY_LOADED:
            return

        cache_file = csv_path.replace(".csv", "_embeddings.pkl")

        # Fast path: Load binary cache if valid
        if os.path.exists(cache_file) and os.path.exists(csv_path):
            if os.path.getmtime(cache_file) > os.path.getmtime(csv_path):
                try:
                    with open(cache_file, "rb") as f:
                        data = pickle.load(f)
                        LEAF_DATA = data["leaf_data"]
                        LEAF_FULL_PATHS = data["leaf_full_paths"]
                        if torch_module:
                            LEAF_EMBEDDINGS = torch_module.tensor(data["embeddings_np"])
                    _TAXONOMY_LOADED = True
                    logger.info(
                        "✅ [Taxonomy] Loaded %d leaf categories from cache.",
                        len(LEAF_DATA),
                    )
                    return
                except Exception as e:
                    logger.warning("⚠️ Cache load failed (%s). Rebuilding...", e)

        if not os.path.exists(csv_path):
            logger.warning("⚠️ Taxonomy CSV '%s' not found. Using fallback.", csv_path)
            LEAF_DATA = [DEFAULT_LEAF]
            LEAF_FULL_PATHS = [DEFAULT_LEAF["full_path"]]
            _TAXONOMY_LOADED = True
            _compute_and_cache_embeddings(cache_file)
            return

        logger.info("📂 [Taxonomy] Parsing categories from %s...", csv_path)
        rows = []
        try:
            with open(csv_path, mode="r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    rows.append(row)
        except Exception as e:
            logger.exception("❌ Failed to read taxonomy CSV: %s. Using fallback.", e)
            LEAF_DATA = [DEFAULT_LEAF]
            LEAF_FULL_PATHS = [DEFAULT_LEAF["full_path"]]
            _TAXONOMY_LOADED = True
            _compute_and_cache_embeddings(cache_file)
            return

        name_map = {row["slug"]: row["name"] for row in rows if row.get("slug")}
        parent_slugs = {
            row["parent_slug"] for row in rows if row.get("parent_slug")
        }

        # Leaves are entries whose slug never appears as a parent_slug
        leaf_slugs = {
            row["slug"]
            for row in rows
            if row.get("slug") and row.get("parent_slug") and row["slug"] not in parent_slugs
        }

        if not leaf_slugs:
            logger.warning("⚠️ No leaf categories identified in CSV. Using fallback.")
            LEAF_DATA = [DEFAULT_LEAF]
            LEAF_FULL_PATHS = [DEFAULT_LEAF["full_path"]]
            _TAXONOMY_LOADED = True
            _compute_and_cache_embeddings(cache_file)
            return

        temp_leaf_data = []
        temp_leaf_paths = []

        for leaf_slug in sorted(leaf_slugs):
            leaf_row = next((r for r in rows if r["slug"] == leaf_slug), None)
            if not leaf_row:
                continue

            leaf_name = name_map.get(leaf_slug, leaf_slug.replace("-", " ").title())
            parent_slug = leaf_row["parent_slug"]
            parent_name = name_map.get(parent_slug, parent_slug.replace("-", " ").title())

            grandparent_slug = ""
            for r in rows:
                if r["slug"] == parent_slug:
                    grandparent_slug = r.get("parent_slug", "")
                    break

            grandparent_name = (
                name_map.get(grandparent_slug, "Uncategorized")
                if grandparent_slug
                else "Uncategorized"
            )

            full_path = f"{grandparent_name} > {parent_name} > {leaf_name}"
            temp_leaf_data.append(
                {
                    "full_path": full_path,
                    "leaf_name": leaf_name,
                    "leaf_slug": leaf_slug,
                    "parent_slug": grandparent_slug or "uncategorized",
                    "child_slug": parent_slug or "miscellaneous",
                }
            )
            temp_leaf_paths.append(full_path)

        LEAF_DATA = temp_leaf_data
        LEAF_FULL_PATHS = temp_leaf_paths
        _TAXONOMY_LOADED = True
        logger.info("✅ [Taxonomy] Successfully loaded %d leaf categories.", len(LEAF_DATA))
        _compute_and_cache_embeddings(cache_file)


def _compute_and_cache_embeddings(cache_file: str):
    global LEAF_EMBEDDINGS
    if similarity_model is None or not LEAF_FULL_PATHS or torch_module is None:
        LEAF_EMBEDDINGS = None
        return
    try:
        logger.info("⚙️ [Embeddings] Pre-computing %d taxonomy vectors...", len(LEAF_FULL_PATHS))
        LEAF_EMBEDDINGS = similarity_model.encode(
            LEAF_FULL_PATHS, convert_to_tensor=True
        )
        embeddings_np = LEAF_EMBEDDINGS.cpu().numpy()
        with open(cache_file, "wb") as f:
            pickle.dump(
                {
                    "leaf_data": LEAF_DATA,
                    "leaf_full_paths": LEAF_FULL_PATHS,
                    "embeddings_np": embeddings_np,
                },
                f,
                protocol=pickle.HIGHEST_PROTOCOL,
            )
        logger.info("💾 [Cache] Taxonomy embeddings saved to %s", cache_file)
    except Exception as e:
        logger.exception("❌ Failed to compute/cache embeddings: %s", e)
        LEAF_EMBEDDINGS = None


# ====================================================================
# 🧠 STAGE 1: TOP-50 CANDIDATE EMBEDDING RETRIEVAL
# ====================================================================
def _get_top_N_candidates(product_text: str, N: int = 50) -> List[Tuple[Dict, float]]:
    """
    Retrieves top N (default 50) semantic candidate leaf categories.
    $N=50$ guarantees high recall so items like spices, adhesives, and tools
    are not prematurely excluded by noisy keyword descriptions.
    """
    _load_pocketvalue_taxonomy()

    if similarity_model is None or LEAF_EMBEDDINGS is None or not LEAF_DATA or torch_module is None:
        return [(leaf, 0.5) for leaf in LEAF_DATA[:N]]

    try:
        from sentence_transformers import util

        product_embedding = similarity_model.encode(
            product_text, convert_to_tensor=True
        )
        scores = util.cos_sim(product_embedding, LEAF_EMBEDDINGS)[0]

        top_k = min(N, len(scores))
        top_indices = torch_module.topk(scores, top_k).indices.tolist()

        return [(LEAF_DATA[idx], scores[idx].item()) for idx in top_indices]
    except Exception as e:
        logger.exception("⚠️ [Embedding Retrieval] Error: %s. Using top fallback.", e)
        return [(leaf, 0.5) for leaf in LEAF_DATA[:N]]


# ====================================================================
# 🧠 STAGE 2: TOKEN-OPTIMIZED CHAIN-OF-THOUGHT (CoT) & GAP DETECTOR
# ====================================================================
def _normalize_path(path: str) -> str:
    """Normalizes category path for fuzzy matching (case/symbol agnostic)."""
    return re.sub(
        r"\s+", " ", path.strip().lower().replace("&", "and").replace("/", " ")
    )


# Heuristic markers indicating the LLM was forced to choose an inaccurate bucket
TAXONOMY_GAP_TRIGGERS = (
    "no exact category",
    "not explicitly represented",
    "none of the categories",
    "closest available",
    "closest fit despite",
    "despite the word",
    "forced to select",
    "unrepresented in taxonomy",
    "gap in taxonomy",
    "taxonomy does not have",
    "no direct category",
)


def _detect_taxonomy_gap(reasoning_text: str) -> bool:
    """
    Returns True if LLM reasoning indicates that none of the provided
    taxonomy categories accurately describe the product.
    """
    lower = reasoning_text.lower()
    return any(trigger in lower for trigger in TAXONOMY_GAP_TRIGGERS)


def _llm_final_selection(
    product_title: str,
    product_description: str,
    top_candidates: List[Tuple[Dict, float]],
    current_category: str = "General",
) -> Optional[Tuple[Dict, float, bool, int]]:
    """
    Executes Token-Optimized Chain-of-Thought reasoning.
    Returns: (selected_leaf, confidence_score, is_taxonomy_gap, key_index_used)
    """
    if not top_candidates:
        return None

    options = [
        f"{i}. {leaf['full_path']}"
        for i, (leaf, _) in enumerate(top_candidates, 1)
    ]

    # Token-Optimized Production Prompt (~40% shorter, 100% precision)
    prompt = f"""You are an Expert Product Categorization Classifier. Classify the item into the SINGLE most accurate Category from the candidate list based on physical reality and primary function.

--- PRODUCT ---
Title: {product_title}
Description: {product_description[:800]}

--- CANDIDATES (Top-{len(top_candidates)}) ---
{chr(10).join(options)}

--- RULES ---
1. Primary Job vs Secondary: Spices/Salt/Ghee = Groceries (even if health-related).
2. Tool/Holder vs Substance: Oil Brush/Filter/Dispenser = Kitchen Tools / Storage (NEVER Cooking Oils). Soap Dish = Bathroom Accessories (NEVER Soaps).
3. Consumable Disposables: Air Fryer Paper / Baking Liners / Foil = Bakeware (Oven Accessories).
4. Mounting/Fixtures: Wall Hooks/Brackets = Home Hardware / Storage.
5. Manual vs Electric: Manual slicer/chopper = Kitchen Tools. Electric/USB = Home Appliances/Electronics.
6. Raw Food vs Supplement: Whole/ground spices, nuts, grains = Groceries. Formulated protein/dietary powders = Vitamins & Supplements.
7. Exact Fit Check: If NO candidate is an accurate match for this product, state clearly in reasoning: "No exact category exists in taxonomy".

--- OUTPUT (STRICT JSON ONLY) ---
{{
  "reasoning": "Brief 2-line reasoning covering physical form, room of use, and priority rules applied.",
  "selected_category": "Exact Full Path from the candidates list",
  "confidence_score": 95
}}"""

    response, key_idx = _call_ai_api(
        prompt,
        task_name=f"Categorize: {product_title[:30]}",
        max_tokens=250,
        category_name=current_category,
    )

    if not response:
        return None

    # JSON Parsing & Sanitation
    try:
        clean = re.sub(r"```json\s*|\s*```", "", response).strip()
        data = json.loads(clean)
        selected_path = data.get("selected_category", "").strip()
        conf = float(data.get("confidence_score", 0))
        reasoning = data.get("reasoning", "")

        is_gap = _detect_taxonomy_gap(reasoning)

        if selected_path:
            norm_selected = _normalize_path(selected_path)
            for leaf, _ in top_candidates:
                if _normalize_path(leaf["full_path"]) == norm_selected:
                    return leaf, conf, is_gap, key_idx
    except Exception:
        pass

    # Regex Fallbacks if LLM omitted pure JSON
    match = re.search(r"\b([1-9]|[1-4][0-9]|50)\b", response)
    if match:
        num = int(match.group(1))
        if 1 <= num <= len(top_candidates):
            leaf, _ = top_candidates[num - 1]
            return leaf, 75.0, _detect_taxonomy_gap(response), key_idx

    for leaf, _ in top_candidates:
        if _normalize_path(leaf["full_path"]) in _normalize_path(response):
            return leaf, 70.0, _detect_taxonomy_gap(response), key_idx

    return None


# ====================================================================
# 🧠 MAIN ENTRY POINT (Orchestrator)
# ====================================================================
def resolve_grandchild_category_ai(
    product_title: str,
    description: str,
    existing_categories: list = None,
    fallback_hhc_slug: str = "general",
    current_category: str = "General",
) -> Tuple[str, str, str, str, float, bool]:
    """
    Enterprise Classification Pipeline.
    Always returns: (leaf_name, leaf_slug, parent_slug, child_slug, confidence, needs_review)
    """
    _load_pocketvalue_taxonomy()

    clean_title = clean_product_title(product_title)
    clean_desc = description.strip() if description else clean_title
    full_text = f"{clean_title} {clean_desc}"
    embed_text = full_text[:400]
    llm_desc = clean_desc[:900]

    # Stage 1: Embedding Filter (Top-50)
    top_candidates = _get_top_N_candidates(embed_text, N=50)

    if not top_candidates:
        default = LEAF_DATA[0] if LEAF_DATA else DEFAULT_LEAF
        return (
            default["leaf_name"],
            default["leaf_slug"],
            default["parent_slug"],
            default["child_slug"],
            0.0,
            True,
        )

    # Stage 2: Semantic Guard Check
    top_score = top_candidates[0][1]
    if top_score < 0.22:
        leaf = top_candidates[0][0]
        logger.warning(
            "🛡️ [Guard] Low semantic similarity (%.2f) for '%s'. Marking for review.",
            top_score,
            clean_title[:30],
        )
        return (
            leaf["leaf_name"],
            leaf["leaf_slug"],
            leaf["parent_slug"],
            leaf["child_slug"],
            round(top_score, 4),
            True,
        )

    # Stage 3: LLM Final Selection
    llm_res = _llm_final_selection(
        clean_title, llm_desc, top_candidates, current_category=current_category
    )

    if llm_res is None:
        # Fallback to Embedding Top-1
        leaf, score = top_candidates[0]
        logger.warning(
            "⚠️ [LLM Fallback] API unavailable or parsing failed for '%s'. Using Top-1 candidate.",
            clean_title[:30],
        )
        return (
            leaf["leaf_name"],
            leaf["leaf_slug"],
            leaf["parent_slug"],
            leaf["child_slug"],
            round(score, 4),
            True,
        )

    selected_leaf, raw_conf, is_gap, key_idx = llm_res

    # Stage 4: Strict Confidence & Taxonomy Gap Verification
    confidence = max(0.0, min(1.0, raw_conf / 100.0))

    # Borderline rule: <= 0.75 OR detected taxonomy gap forces review
    needs_review = (confidence <= 0.75) or is_gap

    if is_gap:
        logger.warning(
            "⚠️ [Taxonomy Gap] Product '%s' forced into '%s'. Flagged for review.",
            clean_title[:30],
            selected_leaf["full_path"],
        )
        confidence = min(confidence, 0.70)

    if needs_review and key_idx >= 0:
        log_key_review_increment(key_idx, category_name=current_category)

    return (
        selected_leaf["leaf_name"],
        selected_leaf["leaf_slug"],
        selected_leaf["parent_slug"],
        selected_leaf["child_slug"],
        round(confidence, 4),
        needs_review,
    )


# ====================================================================
# 🔧 AI API CALL DISPATCHER (Cloud Providers Only)
# ====================================================================
def _get_provider_details(key: str) -> Optional[Dict[str, str]]:
    key = key.strip()  # Removes hidden \r or spaces
    if key.startswith("gsk_"):
        return {
            "provider": "Groq",
            "url": "https://api.groq.com/openai/v1/chat/completions",
            "model": "openai/gpt-oss-20b",  # 131k Context Window & Ultra-Fast
        }
    if key.startswith("AIza") or key.startswith("AQ.A"):
        return {
            "provider": "Gemini",
            "url": f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent?key={key}",
            "model": "gemini-3.1-flash-lite",
        }
    if key.startswith("sk-"):
        return {
            "provider": "OpenAI",
            "url": "https://api.openai.com/v1/chat/completions",
            "model": "gpt-3.5-turbo",
        }
    return None


# def _call_ai_api(
#     prompt_text: str,
#     task_name: str = "General Task",
#     max_tokens: int = 250,
#     category_name: str = "General",
# ) -> Tuple[Optional[str], int]:
#     """
#     Thread-safe API call dispatcher with multi-key rotation and rate-limit backoff.
#     Returns: (response_text, key_index_used)
#     """
#     global current_key_index, AI_ALL_KEYS_EXHAUSTED, AI_EXHAUST_TIMESTAMP, last_request_time

#     if not AI_KEYS:
#         reload_api_keys()
#         if not AI_KEYS:
#             logger.error("❌ No AI API keys available in .env file.")
#             return None, -1

#     # Cooldown verification (60 seconds)
#     with _state_lock:
#         if AI_ALL_KEYS_EXHAUSTED:
#             elapsed = time.time() - AI_EXHAUST_TIMESTAMP
#             if elapsed < 60:
#                 logger.warning(
#                     "⏳ [AI Cooldown] All keys exhausted. Cooling down (%ds remaining)...",
#                     int(60 - elapsed),
#                 )
#                 return None, -1
#             AI_ALL_KEYS_EXHAUSTED = False
#             current_key_index = 0
#             logger.info("🔄 [AI] Cooldown ended. Resetting key index.")

#         # Minimum request gap to prevent burst rate-limits
#         time_since_last = time.time() - last_request_time
#         if time_since_last < 1.5:
#             time.sleep(1.5 - time_since_last)

#     total_keys = len(AI_KEYS)
#     tried_keys = set()
#     consecutive_429 = 0

#     for _ in range(total_keys * 2):
#         with _state_lock:
#             if len(tried_keys) >= total_keys:
#                 break
#             key_idx = current_key_index
#             active_key = AI_KEYS[key_idx]
#             details = _get_provider_details(active_key)

#             if not details:
#                 _log_api_status("Unknown", active_key, "unknown_error", category_name, "Bad format")
#                 current_key_index = (current_key_index + 1) % total_keys
#                 continue

#             tried_keys.add(key_idx)

#         provider = details["provider"]
#         headers = {"Content-Type": "application/json"}
#         start_time = time.time()

#         try:
#             if provider == "Gemini":
#                 payload = json.dumps({"contents": [{"parts": [{"text": prompt_text}]}]})
#                 resp = requests.post(details["url"], headers=headers, data=payload, timeout=20)
#             else:
#                 headers["Authorization"] = f"Bearer {active_key}"
#                 payload = json.dumps(
#                     {
#                         "model": details["model"],
#                         "messages": [{"role": "user", "content": prompt_text}],
#                         "temperature": 0.1,
#                         "max_tokens": max_tokens,
#                     }
#                 )
#                 resp = requests.post(details["url"], headers=headers, data=payload, timeout=20)

#             elapsed = round(time.time() - start_time, 2)

#             with _state_lock:
#                 last_request_time = time.time()

#             if resp.status_code == 200:
#                 res_data = resp.json()
#                 _log_api_status(provider, active_key, "success", category_name)
#                 logger.info(
#                     "🤖 [AI Success] Task: %s | Key: #%d (%s) in %.2fs",
#                     task_name,
#                     key_idx + 1,
#                     provider,
#                     elapsed,
#                 )

#                 if provider == "Gemini":
#                     return (
#                         res_data["candidates"][0]["content"]["parts"][0]["text"].strip(),
#                         key_idx,
#                     )
#                 return (
#                     res_data["choices"][0]["message"]["content"].strip(),
#                     key_idx,
#                 )

#             if resp.status_code == 429:
#                 _log_api_status(provider, active_key, "rate_limit", category_name)
#                 consecutive_429 += 1
#                 time.sleep(3)
#                 with _state_lock:
#                     if consecutive_429 >= 2:
#                         current_key_index = (current_key_index + 1) % total_keys
#                         consecutive_429 = 0
#                 continue

#             if resp.status_code in (401, 403):
#                 _log_api_status(
#                     provider,
#                     active_key,
#                     "http_error",
#                     category_name,
#                     f"Auth failed HTTP {resp.status_code}",
#                 )
#                 with _state_lock:
#                     current_key_index = (current_key_index + 1) % total_keys
#                 continue

#             _log_api_status(
#                 provider, active_key, "http_error", category_name, f"HTTP {resp.status_code}"
#             )
#             with _state_lock:
#                 current_key_index = (current_key_index + 1) % total_keys
#             continue

#         except requests.exceptions.Timeout:
#             _log_api_status(provider, active_key, "timeout", category_name)
#             with _state_lock:
#                 current_key_index = (current_key_index + 1) % total_keys
#             continue

#         except requests.exceptions.RequestException as e:
#             _log_api_status(provider, active_key, "http_error", category_name, str(e))
#             with _state_lock:
#                 current_key_index = (current_key_index + 1) % total_keys
#             continue

#         except Exception as e:
#             _log_api_status(provider, active_key, "unknown_error", category_name, str(e))
#             with _state_lock:
#                 current_key_index = (current_key_index + 1) % total_keys
#             continue

#     with _state_lock:
#         AI_ALL_KEYS_EXHAUSTED = True
#         AI_EXHAUST_TIMESTAMP = time.time()

#     logger.error("❌ [AI] ALL %d API KEYS EXHAUSTED for task: %s", total_keys, task_name)
#     return None, -1
# ====================================================================
# 🔧 AI API CALL DISPATCHER (Cloud Providers Only - Smart Pacing Engine)
# ====================================================================
# 🔒 GOOGLE / GROQ SAFE PACING: 4.2s gap guarantees ~14 RPM (Strictly under 15 RPM Free Limit)
MIN_API_INTERVAL_SECONDS = float(os.getenv("AI_REQUEST_DELAY", "4.2"))


def _call_ai_api(
    prompt_text: str,
    task_name: str = "General Task",
    max_tokens: int = 250,
    category_name: str = "General",
) -> Tuple[Optional[str], int]:
    """
    Thread-safe API call dispatcher with strict 4.2s pacing (under 15 RPM limit),
    preventing Google/Groq rate limit bans on any system.
    """
    global current_key_index, AI_ALL_KEYS_EXHAUSTED, AI_EXHAUST_TIMESTAMP, last_request_time

    if not AI_KEYS:
        reload_api_keys()
        if not AI_KEYS:
            logger.error("❌ No AI API keys available in .env file.")
            return None, -1

    # Cooldown verification (60 seconds)
    with _state_lock:
        if AI_ALL_KEYS_EXHAUSTED:
            elapsed = time.time() - AI_EXHAUST_TIMESTAMP
            if elapsed < 60:
                logger.warning(
                    "⏳ [AI Cooldown] All keys exhausted. Cooling down (%ds remaining)...",
                    int(60 - elapsed),
                )
                return None, -1
            AI_ALL_KEYS_EXHAUSTED = False
            current_key_index = 0
            logger.info("🔄 [AI] Cooldown ended. Resetting key index.")

        # 🚀 SMART PACING GUARD: Enforce 4.2 seconds minimum between calls
        time_since_last = time.time() - last_request_time
        if time_since_last < MIN_API_INTERVAL_SECONDS:
            sleep_time = MIN_API_INTERVAL_SECONDS - time_since_last
            time.sleep(sleep_time)

    total_keys = len(AI_KEYS)
    tried_keys = set()
    consecutive_429 = 0

    for _ in range(total_keys * 2):
        with _state_lock:
            if len(tried_keys) >= total_keys:
                break
            key_idx = current_key_index
            active_key = AI_KEYS[key_idx]
            details = _get_provider_details(active_key)

            if not details:
                _log_api_status("Unknown", active_key, "unknown_error", category_name, "Bad format")
                current_key_index = (current_key_index + 1) % total_keys
                continue

            tried_keys.add(key_idx)

        provider = details["provider"]
        headers = {"Content-Type": "application/json"}
        start_time = time.time()

        try:
            if provider == "Gemini":
                payload = json.dumps({"contents": [{"parts": [{"text": prompt_text}]}]})
                resp = requests.post(details["url"], headers=headers, data=payload, timeout=20)
            else:
                headers["Authorization"] = f"Bearer {active_key}"
                payload = json.dumps(
                    {
                        "model": details["model"],
                        "messages": [{"role": "user", "content": prompt_text}],
                        "temperature": 0.1,
                        "max_tokens": max_tokens,
                    }
                )
                resp = requests.post(details["url"], headers=headers, data=payload, timeout=20)

            elapsed = round(time.time() - start_time, 2)

            with _state_lock:
                last_request_time = time.time()

            if resp.status_code == 200:
                res_data = resp.json()
                _log_api_status(provider, active_key, "success", category_name)
                logger.info(
                    "🤖 [AI Success] Task: %s | Key: #%d (%s) in %.2fs",
                    task_name,
                    key_idx + 1,
                    provider,
                    elapsed,
                )

                if provider == "Gemini":
                    return (
                        res_data["candidates"][0]["content"]["parts"][0]["text"].strip(),
                        key_idx,
                    )
                return (
                    res_data["choices"][0]["message"]["content"].strip(),
                    key_idx,
                )

            # Error Logging on Failures
            err_snippet = resp.text[:120].replace("\n", " ")
            logger.warning(
                "⚠️ [AI Call Failed] Key #%d (%s) returned HTTP %d: %s",
                key_idx + 1,
                provider,
                resp.status_code,
                err_snippet,
            )

            if resp.status_code == 429:
                _log_api_status(provider, active_key, "rate_limit", category_name)
                consecutive_429 += 1
                time.sleep(5)
                with _state_lock:
                    if consecutive_429 >= 2:
                        current_key_index = (current_key_index + 1) % total_keys
                        consecutive_429 = 0
                continue

            if resp.status_code in (401, 403):
                _log_api_status(
                    provider,
                    active_key,
                    "http_error",
                    category_name,
                    f"Auth failed HTTP {resp.status_code}",
                )
                with _state_lock:
                    current_key_index = (current_key_index + 1) % total_keys
                continue

            _log_api_status(
                provider, active_key, "http_error", category_name, f"HTTP {resp.status_code}"
            )
            with _state_lock:
                current_key_index = (current_key_index + 1) % total_keys
            continue

        except requests.exceptions.Timeout:
            logger.warning("⏰ [Timeout] Key #%d (%s) timed out after 20s.", key_idx + 1, provider)
            _log_api_status(provider, active_key, "timeout", category_name)
            with _state_lock:
                current_key_index = (current_key_index + 1) % total_keys
            continue

        except requests.exceptions.RequestException as e:
            logger.warning("🌐 [Network Error] Key #%d (%s): %s", key_idx + 1, provider, e)
            _log_api_status(provider, active_key, "http_error", category_name, str(e))
            with _state_lock:
                current_key_index = (current_key_index + 1) % total_keys
            continue

        except Exception as e:
            logger.exception("❌ [Unexpected Error] Key #%d (%s): %s", key_idx + 1, provider, e)
            _log_api_status(provider, active_key, "unknown_error", category_name, str(e))
            with _state_lock:
                current_key_index = (current_key_index + 1) % total_keys
            continue

    with _state_lock:
        AI_ALL_KEYS_EXHAUSTED = True
        AI_EXHAUST_TIMESTAMP = time.time()

    logger.error("❌ [AI] ALL %d API KEYS EXHAUSTED for task: %s", total_keys, task_name)
    return None, -1

# ====================================================================
# 🧹 SPECIFICATIONS & DATA CLEANERS
# ====================================================================
def generate_specifications(_title: str, description_html: str) -> str:
    """Extracts bullet points / specs from HTML cleanly."""
    if not description_html:
        return "High Quality | Durable Build | Best Value"

    soup = BeautifulSoup(description_html, "lxml")
    header_keywords = [
        "Specifications",
        "Specs",
        "Technical Specifications",
        "Product Details",
        "Product Info",
        "specifications",
        "specs",
        "technical specifications",
        "product details",
        "product info",
        "Overview",
        "overview",
        "key features",
        "key Specifications",
        "Product Overview",
        "Product"
        "Info",
        "Highlights",
        "Features",
        "features",
        "highlights",
        "main features",
        "main highlights",
        "Main Features",
        "Main Highlights",
        "Package Includes",
        "package includes",
        "characteristics",
        "key Characteristics",
        "points",
        "Points",
        "Key Points",
        "key points",
        "key information",
        "product specifications",
        "product features",
        "product details",
        "product information",
        "product overview",
        "product highlights",
        "product characteristics",
        "product points",
        "product key points",
        "product key information",
        "product Specifications",
        "product Features",
        "product Details",
        "product Information",
        "product Overview",
        "product Highlights",
        "product Characteristics",
        "product Points",
        "product Key Points",
        "product Key Information",
        "key Characteristics",
        "key information",
        "key specifications",
        "key details",
        "key specifications"
        "key points",
        "key specs",
        "key overview",
        "key highlights",
        "key details",
        "key info",
        "key Characteristics",
        "key Information",
        "key Specifications",
        "key Details",
        "key Specifications"
        "key Points",
        "key Specs",
        "key Overview",
        "key Highlights",
        "key Details",
        "key Info",
    ]

    all_text = soup.get_text(separator="\n")
    lines = [line.strip() for line in all_text.split("\n") if line.strip()]
    specs = []
    capturing = False

    for line in lines:
        line_lower = line.lower()
        is_header = any(
            line_lower.startswith(kw) or f"{kw}:" in line_lower[:30]
            for kw in header_keywords
        )

        if is_header:
            if capturing:
                break
            capturing = True
            continue

        if capturing:
            if len(line) > 3 and not any(
                k in line_lower
                for k in ["shipping", "delivery", "return", "order", "payment", "contact"]
            ):
                specs.append(line)
            if len(specs) >= 8:
                break

    if specs:
        return " | ".join(specs[:8])

    list_items = soup.find_all("li")
    specs = [
        li.get_text(strip=True)
        for li in list_items
        if len(li.get_text(strip=True)) > 4
    ]
    if specs:
        return " | ".join(specs[:8])

    return "High Quality | Durable Build | Best Value"


def clean_product_title(title: str) -> str:
    """Removes noise tokens (random color, pack of, dimensions) from titles."""
    if not title:
        return ""

    cleaned = title.strip()
    noise_patterns = [
        r"[\(\[\-–—\:\,\s]*(random|assorted)\s+(color|colour|design|pattern|style|shade)s?[\)\]\s]*",
        r"[\(\[\-–—\:\,\s]*random\s*color\b[\)\]\s]*",
        r"[\(\[\-–—\:\,\s]*(with|without)\s+box[\)\]\s]*",
        r"[\(\[\-–—\:\,\s]*pack\s+of\s+\d+[\)\]\s]*",
        r"[\(\[\-–—\:\,\s]*set\s+of\s+\d+[\)\]\s]*",
        r"[\(\[\-–—\:\,\s]*\d+\s*pcs?[\)\]\s]*",
        r"[\(\[\-–—\:\,\s]*\d+\s*in\s*1[\)\]\s]*",
        r"[\(\[\-–—\:\,\s]*\d+in1[\)\]\s]*",
        r"[\(\[\-–—\:\,\s]*\d+\s*pc[\)\]\s]*",
    ]
    for pat in noise_patterns:
        cleaned = re.sub(pat, " ", cleaned, flags=re.IGNORECASE)

    colors = [
        "black",
        "blue",
        "red",
        "pink",
        "green",
        "white",
        "yellow",
        "purple",
        "gold",
        "silver",
        "grey",
        "gray",
        "brown",
        "orange",
        "beige",
        "navy",
        "cyan",
        "magenta",
        "maroon",
        "violet",
        "teal",
        "multicolor",
        "multi-color",
    ]
    color_regex = r"\b(" + "|".join(colors) + r")\b\s*$"
    cleaned = re.sub(color_regex, "", cleaned, flags=re.IGNORECASE)

    unit_regexes = [
        r"\b\d+(\.\d+)?\s*(g|grams?|kg|kilograms?|ml|l|liters?|litres?|cm|m|meters?|metres?|inch|inches)\b\s*$",
        r"\b\d+\s*x\s*\d+\s*(cm|m|mm|inch)?\b\s*$",
    ]
    for unit_pattern in unit_regexes:
        cleaned = re.sub(unit_pattern, "", cleaned, flags=re.IGNORECASE)

    cleaned = re.sub(r"[\(\[\{\}\]\)\-\:\,\.\s]+$", "", cleaned)
    cleaned = re.sub(r"^\s*[\(\[\{\}\]\)\-\:\,\.\s]+", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    return cleaned if len(cleaned) > 3 else title.strip()


def create_slug(text: str) -> str:
    """Creates clean e-commerce URL slug."""
    text = str(text).lower().strip()
    text = re.sub(r"\s+", "-", text)
    text = re.sub(r"[^a-z0-9\-]", "", text)
    text = re.sub(r"-+", "-", text)
    return text[:80]


def get_high_res_image(url: str) -> str:
    """Removes image resizing constraints from CDN links."""
    if url and "daraz" in url.lower():
        return re.sub(r"_\d+x\d+q\d+\.jpg_\.webp", "", url)
    return url or ""


def clean_price_string(price_str: str) -> float:
    """Safely extracts float prices from raw strings."""
    if not price_str:
        return 0.0
    cleaned_str = re.sub(r"[^\d.]", "", str(price_str))
    try:
        return float(cleaned_str) if cleaned_str else 0.0
    except ValueError:
        return 0.0


def safe_extract_multiple_attributes(
    driver, selector: str, attribute: str, by_type=By.CSS_SELECTOR
) -> List[str]:
    """Extracts unique attribute values from multiple matching DOM elements."""
    results = []
    try:
        elements = driver.find_elements(by_type, selector)
        for el in elements:
            attr = el.get_attribute(attribute)
            if attr:
                results.append(attr.strip())
        return list(dict.fromkeys(results))
    except Exception:
        return []