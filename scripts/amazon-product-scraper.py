#!/usr/bin/env python3
"""
Professional Amazon Product Scraper
Uses advanced techniques for reliable product scraping with parallel processing
"""

import requests
from bs4 import BeautifulSoup
import time
import random
import re
from urllib.parse import urljoin
import json
import os
import concurrent.futures
import threading
import sys
from datetime import datetime

# Set cache directory to data folder
os.environ['PYTHONPYCACHEPREFIX'] = os.path.join(os.getcwd(), 'data', '__pycache__')

# Fix Windows console encoding issues
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass

def safe_print(message):
    """Print message with Unicode characters replaced for Windows compatibility"""
    if sys.platform == "win32":
        replacements = {
            '✅': '[OK]',
            '❌': '[ERROR]',
            '⚠️': '[WARNING]',
            '🔄': '[RETRY]',
            '🔍': '[SEARCH]',
            '📊': '[STATS]',
            '🎯': '[TARGET]',
            '💾': '[SAVE]',
            '🚀': '[START]',
            '🏷️': '[CATEGORY]',
            '📄': '[PAGE]',
            '⭐': '[RATING]',
            '💰': '[PRICE]',
            '🎉': '[SUCCESS]'
        }
        for unicode_char, replacement in replacements.items():
            message = message.replace(unicode_char, replacement)
    print(message)

class AmazonScraper:
    def __init__(self, market='fr'):
        # Load market configuration
        self.market = market
        self.config = self.load_market_config(market)
        
        # Balanced parallel processing settings for reliability
        self.max_workers = 4  # Balanced between speed and reliability
        
        # MODIFIED: Scrape all categories (flat structure, no subcategories)
        # All categories are main categories and need products
        self.scrape_only_subcategories = False
        
        # Quality filters (disabled - scrape all products)
        self.min_rating = 0    # No minimum rating filter - scrape all products
        self.min_price = 0     # No minimum price filter - get prices from product pages
        
        # Track unique products (thread-safe)
        self.used_asins = set()
        self.used_urls = set()
        self.asins_lock = threading.Lock()
        
        # Results storage
        self.all_products = {}
        
        # Progress tracking
        self.products_saved_count = 0
        self.products_saved_lock = threading.Lock()
        
        # Cache system for better performance
        self.product_cache = {}
        self.search_cache = {}
        self.cache_lock = threading.Lock()
        self.cache_hits = 0
        self.cache_misses = 0
        
        # Rate limiting delays tuned for safer scraping
        self.current_delay = (1.5, 3.0)  # Balanced delay range
        
        
        # Simple rate limiting tracking
        self.consecutive_503_errors = 0
        
        # Session rotation system - balanced for reliability
        self.request_count = 0
        self.max_requests_per_session = random.randint(10, 15)  # Balanced range
        self.session_rotation_lock = threading.Lock()
        self.last_rotation_time = time.time()
        
        # Progress tracking and resumption
        self.progress_file = f"data/scraping_progress_{self.market}.json"
        self.completed_categories = set()
        self.load_progress()
        
        # Setup advanced session
        self.session = self.setup_advanced_session()
        
        # Load categories
        self.categories = self.load_categories()
        
        # User agents for rotation (more diverse)
        self.user_agents = [
            # Windows Chrome
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
            # Mac Chrome
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            # Firefox
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:109.0) Gecko/20100101 Firefox/121.0',
            # Safari
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
            # Edge
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0',
            # Mobile
            'Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Mobile/15E148 Safari/604.1',
            'Mozilla/5.0 (Linux; Android 14; SM-G998B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36'
        ]
        
    def setup_advanced_session(self):
        """Setup session with advanced stealth features"""
        session = requests.Session()
        
        # Advanced headers with proper language for current market
        language_header = self.get_language_header()
        
        # Start with a realistic browser-like base
        session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': language_header,
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
            'sec-ch-ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
        })
        
        # Add realistic cookies for current market
        market_cookies = self.get_market_cookies()
        session.cookies.update(market_cookies)
        
        # Add additional realistic cookies like the working scraper
        session.cookies.update({
            'session-id': '262-1234567-1234567',
            'ubid-acbde': '262-1234567-1234567',
            'i18n-prefs': 'EUR',
            'sp-cdn': f'L5Z9:{self.market.upper()}',
        })
        
        return session
    
    def rotate_session(self):
        """Rotate browser session to avoid detection"""
        with self.session_rotation_lock:
            
            # Close current session
            if hasattr(self.session, 'close'):
                self.session.close()
            
            # Wait a bit before creating new session - balanced wait time
            time.sleep(random.uniform(1.5, 3.0))  # Balanced wait time
            
            # Create new session with different fingerprint
            self.session = self.setup_advanced_session()
            
            # Reset request counter
            self.request_count = 0
            
            # Reset rate limiting counters
            self.consecutive_503_errors = 0
            self.last_rotation_time = time.time()
            
    
    def should_rotate_session(self):
        """Check if session should be rotated"""
        return self.request_count >= self.max_requests_per_session
    
    def simulate_human_behavior(self):
        """Simulate human-like browsing behavior - ULTRA OPTIMIZED FOR MAXIMUM SPEED"""
        # Random pause like a human reading - MINIMAL FOR MAXIMUM SPEED
        if random.random() < 0.30:  # 30% chance
            pause = random.uniform(1.5, 3.0)
            safe_print(f"  [HUMAN] Reading pause: {pause:.1f}s")
            time.sleep(pause)
        
        # Occasionally longer pause (like checking phone) - MINIMAL FREQUENCY
        if random.random() < 0.08:  # 8% chance
            pause = random.uniform(4, 7)
            safe_print(f"  [HUMAN] Extended pause: {pause:.1f}s")
            time.sleep(pause)
    
    def get_language_header(self):
        """Get appropriate language header for the current market"""
        language_map = {
            'es': 'es-ES,es;q=0.9,en;q=0.8',
            'fr': 'fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7',
            'de': 'de-DE,de;q=0.9,en;q=0.8',
            'it': 'it-IT,it;q=0.9,en;q=0.8',
            'nl': 'nl-NL,nl;q=0.9,en;q=0.8',
            'pl': 'pl-PL,pl;q=0.9,en;q=0.8',
            'se': 'sv-SE,sv;q=0.9,en;q=0.8',
            'com': 'en-US,en;q=0.9'
        }
        return language_map.get(self.market, 'es-ES,es;q=0.9,en;q=0.8')
    
    def get_market_cookies(self):
        """Get appropriate cookies for the current market"""
        session_id = f'262-{random.randint(1000000, 9999999)}-{random.randint(1000000, 9999999)}'
        ubid_suffix = {
            'es': 'acbes', 'fr': 'acbfr', 'de': 'acbde', 'it': 'acbit', 
            'nl': 'acbnl', 'pl': 'acbpl', 'se': 'acbse', 'com': 'acbcom'
        }.get(self.market, 'acbes')
        
        locale_map = {
            'es': 'es_ES', 'fr': 'fr_FR', 'de': 'de_DE', 'it': 'it_IT',
            'nl': 'nl_NL', 'pl': 'pl_PL', 'se': 'sv_SE', 'com': 'en_US'
        }
        
        country_code = {
            'es': 'ES', 'fr': 'FR', 'de': 'DE', 'it': 'IT',
            'nl': 'NL', 'pl': 'PL', 'se': 'SE', 'com': 'US'
        }.get(self.market, 'ES')
        
        return {
            'session-id': session_id,
            f'ubid-{ubid_suffix}': f'262-{random.randint(1000000, 9999999)}-{random.randint(1000000, 9999999)}',
            'i18n-prefs': self.config['currency'],
            f'lc-{ubid_suffix}': locale_map.get(self.market, 'es_ES'),
            'sp-cdn': f'L5Z9:{country_code}',
        }
    
    def get_cache_key(self, cache_type, identifier):
        """Generate cache key for different types of data"""
        return f"{cache_type}_{self.market}_{identifier}"
    
    def get_cached_data(self, cache_key):
        """Get data from cache"""
        with self.cache_lock:
            if cache_key in self.product_cache:
                self.cache_hits += 1
                return self.product_cache[cache_key]
            elif cache_key in self.search_cache:
                self.cache_hits += 1
                return self.search_cache[cache_key]
            else:
                self.cache_misses += 1
                return None
    
    def cache_data(self, cache_key, data, cache_type='product'):
        """Cache data with thread safety"""
        with self.cache_lock:
            if cache_type == 'product':
                self.product_cache[cache_key] = data
            elif cache_type == 'search':
                self.search_cache[cache_key] = data
            
            # Limit cache size to prevent memory issues - ULTRA OPTIMIZED FOR MAXIMUM PERFORMANCE
            if len(self.product_cache) > 3000:  # Increased from 2000
                # Remove oldest entries
                oldest_keys = list(self.product_cache.keys())[:300]  # Increased from 200
                for key in oldest_keys:
                    del self.product_cache[key]
            
            if len(self.search_cache) > 1500:  # Increased from 1000
                # Remove oldest entries
                oldest_keys = list(self.search_cache.keys())[:150]  # Increased from 100
                for key in oldest_keys:
                    del self.search_cache[key]
    
    def load_progress(self):
        """Load scraping progress from file"""
        try:
            if os.path.exists(self.progress_file):
                with open(self.progress_file, 'r', encoding='utf-8') as f:
                    progress_data = json.load(f)
                    self.completed_categories = set(progress_data.get('completed_categories', []))
                    safe_print(f"[PROGRESS] Loaded progress: {len(self.completed_categories)} categories completed")
            else:
                safe_print("[PROGRESS] No previous progress found, starting fresh")
        except Exception as e:
            safe_print(f"[WARNING] Could not load progress: {e}")
            self.completed_categories = set()
    
    def save_progress(self):
        """Save scraping progress to file"""
        try:
            progress_data = {
                'completed_categories': list(self.completed_categories),
                'last_updated': datetime.now().isoformat(),
                'market': self.market,
                'total_products_saved': self.products_saved_count
            }
            with open(self.progress_file, 'w', encoding='utf-8') as f:
                json.dump(progress_data, f, indent=2, ensure_ascii=False)
            safe_print(f"[PROGRESS] Saved progress: {len(self.completed_categories)} categories completed")
        except Exception as e:
            safe_print(f"[WARNING] Could not save progress: {e}")
    
    def handle_rate_limiting(self, response_status):
        """Simple rate limiting handling"""
        if response_status == 503:
            self.consecutive_503_errors += 1
            safe_print(f"[RATE_LIMIT] Consecutive 503 errors: {self.consecutive_503_errors}")
            
            # Force session rotation after 3 consecutive 503s (reduced from 8)
            if self.consecutive_503_errors >= 3:
                safe_print(f"[RATE_LIMIT] Forcing session rotation after {self.consecutive_503_errors} consecutive 503s")
                self.rotate_session()
        else:
            # Reset on successful requests
            if self.consecutive_503_errors > 0:
                safe_print(f"[RATE_LIMIT] Request successful, resetting error count")
                self.consecutive_503_errors = 0
    
    def get_random_headers(self):
        """Get randomized headers for each request"""
        headers = {
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': self.get_language_header(),
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cache-Control': 'max-age=0',
        }
        
        # Randomly add optional headers
        if random.random() > 0.5:
            headers['DNT'] = '1'
        if random.random() > 0.7:
            headers['Sec-GPC'] = '1'
            
        return headers
    
    def make_request(self, url, retries=2):
        """Make HTTP request with adaptive retry logic and CAPTCHA detection"""
        # Global delay before any request - balanced for reliability
        global_delay = random.uniform(0.5, 1.5)  # Balanced delay
        time.sleep(global_delay)
        
        for attempt in range(retries):
            try:
                # Check if we need to rotate session
                if self.should_rotate_session():
                    self.rotate_session()
                
                # Adaptive delays based on attempt number - balanced
                if attempt == 0:
                    delay = random.uniform(1.5, 3.0)  # Balanced delay
                else:
                    # Moderate delays for retries
                    delay = random.uniform(4, 7) + (attempt * 1.5)  # Balanced retry delay
                
                time.sleep(delay)
                
                # Simulate human behavior (less frequently)
                if random.random() < 0.5:  # Only 50% of requests get human behavior
                    self.simulate_human_behavior()
                
                # Use random headers for this request
                headers = self.get_random_headers()
                
                # Increment request counter
                self.request_count += 1
                
                # Adaptive timeout based on attempt - slightly reduced
                timeout = 12 + (attempt * 4)  # Reduced from 15+5s
                
                response = self.session.get(url, headers=headers, timeout=timeout)
                
                # Handle rate limiting
                self.handle_rate_limiting(response.status_code)
                
                # Check for various blocking scenarios - improved like working scraper
                if response.status_code == 503:
                    safe_print(f"  [RETRY] Status 503 on attempt {attempt + 1}, retrying...")
                    if attempt < retries - 1:
                        time.sleep(random.uniform(5, 10))
                        continue
                elif response.status_code == 429:
                    safe_print(f"  [RETRY] Too many requests (429) on attempt {attempt + 1}, backing off...")
                    if attempt < retries - 1:
                        time.sleep(random.uniform(8, 15))
                        continue
                elif response.status_code == 500:
                    safe_print(f"  [RETRY] Server error (500) on attempt {attempt + 1}, retrying...")
                    if attempt < retries - 1:
                        time.sleep(random.uniform(3, 6))
                        continue
                elif response.status_code == 502:
                    safe_print(f"  [RETRY] Bad gateway (502) on attempt {attempt + 1}, retrying...")
                    if attempt < retries - 1:
                        time.sleep(random.uniform(4, 8))
                        continue
                elif response.status_code == 504:
                    safe_print(f"  [RETRY] Gateway timeout (504) on attempt {attempt + 1}, retrying...")
                    if attempt < retries - 1:
                        time.sleep(random.uniform(6, 12))
                        continue
                elif 'validateCaptcha' in response.text or 'Continuer les achats' in response.text:
                    safe_print(f"  [RETRY] CAPTCHA detected on attempt {attempt + 1}")
                    if attempt < retries - 1:
                        safe_print("  [RETRY] Waiting longer before retry...")
                        time.sleep(random.uniform(10, 15))
                        continue
                    else:
                        safe_print("  [ERROR] All attempts failed due to CAPTCHA")
                        return None
                
                response.raise_for_status()
                return response
                
            except requests.exceptions.Timeout as e:
                safe_print(f"  [RETRY] Timeout on attempt {attempt + 1}: {str(e)}")
                if attempt < retries - 1:
                    safe_print(f"  [RETRY] Retrying with longer timeout...")
                    time.sleep(random.uniform(2, 5))
                    continue
                else:
                    safe_print(f"  [ERROR] All attempts failed due to timeout")
                    
            except requests.exceptions.ConnectionError as e:
                safe_print(f"  [RETRY] Connection error on attempt {attempt + 1}: {str(e)}")
                if attempt < retries - 1:
                    safe_print(f"  [RETRY] Retrying connection...")
                    time.sleep(random.uniform(3, 8))
                    continue
                else:
                    safe_print(f"  [ERROR] All attempts failed due to connection error")
                    
            except requests.exceptions.RequestException as e:
                safe_print(f"  [RETRY] Request error on attempt {attempt + 1}: {str(e)}")
                if attempt < retries - 1:
                    safe_print(f"  [RETRY] Retrying request...")
                    time.sleep(random.uniform(2, 6))
                    continue
                else:
                    safe_print(f"  [ERROR] All attempts failed: {str(e)}")
                    
        safe_print(f"  [ERROR] Failed to make request after {retries} attempts")
        return None
    
    def load_base_keyword(self):
        """Load base keyword from keyword_structure.json or common.json"""
        try:
            # Try keyword_structure.json first
            keyword_structure_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'keyword_structure.json')
            if os.path.exists(keyword_structure_path):
                with open(keyword_structure_path, 'r', encoding='utf-8') as f:
                    keyword_data = json.load(f)
                    if 'base_keyword' in keyword_data:
                        return keyword_data['base_keyword']
            
            # Fallback to common.json
            common_path = os.path.join(os.path.dirname(__file__), '..', 'locales', 'common.json')
            if os.path.exists(common_path):
                with open(common_path, 'r', encoding='utf-8') as f:
                    common_data = json.load(f)
                    # Get defaultProductCategory and convert to singular (e.g., "perceuses" -> "perceuse")
                    default_category = common_data.get('defaultProductCategory')
                    if default_category:
                        # Simple plural to singular conversion (remove 's' at the end)
                        if default_category.endswith('s') and len(default_category) > 1:
                            return default_category[:-1]
                        return default_category
            
            # No fallback - raise error if not found
            raise ValueError("Base keyword not found in keyword_structure.json or common.json")
        except Exception as e:
            safe_print(f"[ERROR] Could not load base keyword: {e}")
            raise
    
    def load_categories(self):
        """Load hierarchical category structure from data/categories.json"""
        try:
            # Load base keyword first
            self.base_keyword = self.load_base_keyword()
            safe_print(f"[INFO] Base keyword loaded: '{self.base_keyword}'")
            
            categories_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'categories.json')
            with open(categories_path, 'r', encoding='utf-8') as f:
                categories_data = json.load(f)
            
            # Transform hierarchical structure to flat list for scraping
            categories = []
            category_id_counter = 1
            
            for main_category in categories_data:
                # Create main category (organizational only - NO products)
                main_cat = {
                    'categoryId': category_id_counter,
                    'name': main_category['name'],
                    'slug': main_category['slug'],
                    'level': 0,
                    'parentId': None,
                    'targetKeywords': [main_category['name'], f"{main_category['name']} amazon"],
                    'needs_products': False,  # Main categories are organizational only - no products
                    'recommended_products': 0,  # No products for main categories
                    'description': main_category['description']
                }
                categories.append(main_cat)
                category_id_counter += 1
                
                # Create subcategories if they exist
                if 'subcategories' in main_category and main_category['subcategories']:
                    for subcat in main_category['subcategories']:
                        # For price categories (par-prix, op-prijs, etc.), use only the base keyword instead of full category name
                        # Check if this is a price category by checking the main category slug and if subcategory has priceRange
                        # Price category slugs in different languages:
                        # These slugs are generated from category names using create_slug() which:
                        # - Converts to lowercase
                        # - Normalizes accents (á→a, é→e, etc.)
                        # - Removes special characters (ł, ę, etc. are removed or normalized)
                        # - Replaces spaces with hyphens
                        # - French: "Par Prix" → "par-prix"
                        # - Dutch: "Op Prijs" → "op-prijs"
                        # - English: "By Price" → "by-price"
                        # - German: "Nach Preis" → "nach-preis"
                        # - Spanish: "Por Precio" → "por-precio"
                        # - Italian: "Per Prezzo" → "per-prezzo"
                        # - Polish: "Według Ceny" → "wedlug-ceny" (ł→l, ę→e)
                        main_slug = main_category.get('slug', '').lower()
                        price_category_slugs = [
                            'par-prix',      # French: "Par Prix"
                            'op-prijs',      # Dutch: "Op Prijs"
                            'by-price',      # English: "By Price"
                            'nach-preis',    # German: "Nach Preis"
                            'por-precio',    # Spanish: "Por Precio"
                            'per-prezzo',    # Italian: "Per Prezzo"
                            'wedlug-ceny'    # Polish: "Według Ceny" (ł→l, ę→e)
                        ]
                        is_price_category = main_slug in price_category_slugs and 'priceRange' in subcat
                        
                        if is_price_category:
                            # Use the base keyword from configuration (loaded from keyword_structure.json or common.json)
                            # Use lowercase base keyword for search (Amazon searches are case-insensitive but lowercase is standard)
                            base_keyword = self.base_keyword.lower()
                            # Use just the base keyword for price categories (price filter will be applied separately via URL params)
                            target_keywords = [base_keyword, f"{base_keyword} amazon"]
                            safe_print(f"[PRICE] Using base keyword '{base_keyword}' for price category '{subcat['name']}' (price filter will be applied via URL params)")
                        else:
                            # For non-price categories, use the full category name
                            target_keywords = [subcat['name'], f"{subcat['name']} amazon", f"{main_category['name']} {subcat['name']}"]
                        
                        subcategory = {
                            'categoryId': category_id_counter,
                            'name': subcat['name'],
                            'slug': f"{main_category['slug']}/{subcat['slug']}",  # Hierarchical slug
                            'level': 1,
                            'parentId': main_cat['categoryId'],
                            'targetKeywords': target_keywords,
                            'needs_products': True,
                            'recommended_products': 12,  # 12 products per subcategory
                            'description': subcat['description']
                        }
                        
                        # Add priceRange if it exists in the subcategory (for price subcategories)
                        if 'priceRange' in subcat:
                            subcategory['priceRange'] = subcat['priceRange']
                            low_price = subcat['priceRange'].get('lowPrice', 0) / 100
                            high_price = subcat['priceRange'].get('highPrice')
                            high_price_display = high_price / 100 if high_price else '∞'
                            safe_print(f"[PRICE] Loaded price range for '{subcat['name']}': {low_price}€ - {high_price_display}€")
                        
                        categories.append(subcategory)
                        category_id_counter += 1
            
            subcategories_only = [c for c in categories if c['level'] == 1]
            safe_print(f"[OK] Loaded {len(categories)} categories:")
            safe_print(f"  - {len([c for c in categories if c['level'] == 0])} main categories (organizational only - NO products)")
            safe_print(f"  - {len(subcategories_only)} subcategories (12 products each)")
            safe_print(f"[INFO] Only subcategories will be scraped for products")
            return categories
            
        except Exception as e:
            safe_print(f"[ERROR] Error loading categories: {e}")
            return []
    
    def search_products(self, keyword, page=1, fallback_mode=False, price_range=None):
        """Search for products with advanced filtering and smart fallback
        Args:
            keyword: Search keyword
            page: Page number
            fallback_mode: Use fallback search mode
            price_range: Dict with 'lowPrice' and 'highPrice' in cents (e.g., {'lowPrice': 10000, 'highPrice': 20000})
        """
        # Check cache first (include price range in cache key)
        price_key = ""
        if price_range:
            price_key = f"_price_{price_range.get('lowPrice', 0)}_{price_range.get('highPrice', 'none')}"
        cache_key = self.get_cache_key('search', f"{keyword}_{page}_{fallback_mode}{price_key}")
        cached_result = self.get_cached_data(cache_key)
        if cached_result:
            safe_print(f"[CACHE] Using cached search results for '{keyword}' page {page}")
            return cached_result
        
        # Build search URL matching Amazon's default search (relevance sort, not salesrank)
        # This matches what users see when searching manually on Amazon
        domain = self.config.get('amazon_domain', f"amazon{self.config['amazon_tld']}")
            
        # Base URL with keyword - using default relevance sort (same as manual search)
        # Removed s=salesrank to match manual search results
        keyword_encoded = keyword.replace(' ', '+')
        search_url = f"https://{domain}/s?k={keyword_encoded}&ref=sr_pg_{page}"
        
        # Add price filters if price_range is provided
        if price_range:
            low_price_cents = price_range.get('lowPrice', 0)
            high_price_cents = price_range.get('highPrice')
            
            # Amazon price filter format varies by market:
            # - Some markets use: &low-price=50&high-price=100 (in euros)
            # - Some markets use: &rh=p_36:5000- (in cents, minimum only)
            # - Some markets use: &rh=p_36:5000-10000 (in cents, range)
            # 
            # For Amazon.nl, we use the rh=p_36 format (price filter in cents)
            # Format: &rh=p_36:15000-25000 (for 150€ to 250€)
            # For minimum only: &rh=p_36:15000- (for 150€ and above)
            
            if high_price_cents:
                # Price range: use rh=p_36 format with both min and max in cents
                # Format: &rh=p_36:15000-25000 (URL encoded as p_36%3A15000-25000)
                price_filter = f"p_36:{int(low_price_cents)}-{int(high_price_cents)}"
                search_url += f"&rh={price_filter}"
            else:
                # Minimum only: use rh=p_36 format with only min in cents
                # Format: &rh=p_36:15000- (URL encoded as p_36%3A15000-)
                price_filter = f"p_36:{int(low_price_cents)}-"
                search_url += f"&rh={price_filter}"
            
            safe_print(f"[PRICE FILTER] Using Amazon price filter: {low_price_cents/100}€ - {high_price_cents/100 if high_price_cents else '∞'}€")
            safe_print(f"[PRICE FILTER] URL param: rh={price_filter}")
        
        safe_print(f"\n{'='*80}")
        safe_print(f"[SEARCH URL] Page {page}:")
        safe_print(f"{search_url}")
        safe_print(f"{'='*80}\n")
        
        response = self.make_request(search_url, retries=2)
        if not response:
            safe_print("[ERROR] Failed to get search results")
            return []
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find product containers with multiple selectors
        containers = soup.find_all('div', {'data-component-type': 's-search-result'})
        if not containers:
            containers = soup.find_all('div', class_=re.compile(r's-result-item'))
        if not containers:
            containers = soup.find_all('div', attrs={'data-asin': re.compile(r'^[A-Z0-9]{10}$')})
        
        safe_print(f"[OK] Found {len(containers)} product containers on search page")
        
        # First pass: Filter out sponsored products and extract all non-sponsored products in order
        non_sponsored_products = []
        for container in containers:
            # Quick check for sponsored products before full extraction
            if container.find('span', string=re.compile(r'Sponsorisé|Sponsored|Gesponsert', re.I)):
                continue  # Skip sponsored products immediately
            
            product = self.extract_product_info(container)
            if product:
                non_sponsored_products.append(product)
                # Only print first 3 search results to reduce verbosity
                if len(non_sponsored_products) <= 3:
                    title_short = product['title'][:40] + "..." if len(product['title']) > 40 else product['title']
                    safe_print(f"  [SEARCH] Found (non-sponsored): {title_short}")
        
        if len(non_sponsored_products) > 3:
            safe_print(f"  [SEARCH] ... and {len(non_sponsored_products) - 3} more non-sponsored products on this page (will process first 5)")
        
        # Cache the results
        self.cache_data(cache_key, non_sponsored_products, 'search')
        
        # Return products in order (first non-sponsored products from the page)
        return non_sponsored_products
    
    def extract_product_info(self, container):
        """Extract comprehensive product information with improved parsing and quality filtering"""
        try:
            # Skip sponsored products
            if container.find('span', string=re.compile(r'Sponsorisé|Sponsored|Gesponsert', re.I)):
                return None
            
            product = {}
            
            # Extract ASIN with multiple methods
            asin = container.get('data-asin')
            if not asin:
                # Try to find ASIN in various attributes
                asin_attrs = ['data-asin', 'data-item-id', 'id']
                for attr in asin_attrs:
                    asin = container.get(attr)
                    if asin and re.match(r'^[A-Z0-9]{10}$', asin):
                        break
                
                # Try to extract from links
                if not asin:
                    links = container.find_all('a', href=True)
                    for link in links:
                        href = link.get('href', '')
                        asin_match = re.search(r'/dp/([A-Z0-9]{10})', href)
                        if asin_match:
                            asin = asin_match.group(1)
                            break
            
            # If still no ASIN, try to extract from the container HTML
            if not asin:
                container_html = str(container)
                asin_match = re.search(r'/dp/([A-Z0-9]{10})', container_html)
                if asin_match:
                    asin = asin_match.group(1)
            
            # If still no ASIN, generate a temporary one for testing
            if not asin:
                # Create a temporary identifier for products without ASIN
                temp_id = f"TEMP_{hash(str(container)) % 1000000:06d}"
                safe_print(f"  [WARNING] No ASIN found, using temp ID: {temp_id}")
                asin = temp_id
            
            # Thread-safe ASIN check (only for real ASINs)
            if re.match(r'^[A-Z0-9]{10}$', asin):
                with self.asins_lock:
                    if asin in self.used_asins:
                        return None
                    self.used_asins.add(asin)
            
            product['asin'] = asin
            
            # Title and URL extraction with improved methods
            title_elem = None
            link = None
            title_text = ""
            
            # Method 1: H2 elements with links
            h2_elements = container.find_all('h2')
            for h2 in h2_elements:
                link_elem = h2.find('a')
                if link_elem and link_elem.get('href'):
                    title_text = link_elem.get_text().strip()
                    if title_text and len(title_text) > 5:
                        title_elem = h2
                        link = link_elem
                        break
            
            # Method 2: Any link with /dp/ in href
            if not title_elem:
                links = container.find_all('a', href=re.compile(r'/dp/'))
                for potential_link in links:
                    text = potential_link.get_text().strip()
                    if text and len(text) > 5:
                        title_text = text
                        title_elem = potential_link
                        link = potential_link
                        break
            
            # Method 3: Look for any text that looks like a product title
            if not title_elem:
                # Try to find spans or divs with product-like text
                text_elements = container.find_all(['span', 'div', 'h3'], string=re.compile(r'.{10,}'))
                for elem in text_elements:
                    text = elem.get_text().strip()
                    if text and len(text) > 10 and not re.match(r'^\d+[,\.]\d*', text):
                        title_text = text
                        # Find the closest link
                        link = elem.find_parent().find('a', href=re.compile(r'/dp/'))
                        if link:
                            title_elem = elem
                            break
            
            # If still no title, try to extract from any text in the container
            if not title_text:
                all_text = container.get_text()
                lines = [line.strip() for line in all_text.split('\n') if line.strip()]
                for line in lines:
                    if len(line) > 10 and not re.match(r'^\d+[,\.]\d*', line) and not re.match(r'^\d+$', line):
                        title_text = line
                        break
            
            if not title_text or len(title_text) < 5:
                safe_print(f"  [WARNING] No valid title found for ASIN: {asin}")
                return None
            
            product['title'] = title_text
            
            # URL extraction
            if link and link.get('href'):
                href = link.get('href')
                domain = self.config.get('amazon_domain', f"amazon{self.config['amazon_tld']}")
                if href.startswith('/'):
                    product['url'] = f"https://{domain}{href}"
                else:
                    product['url'] = href
            else:
                # Fallback URL construction
                domain = self.config.get('amazon_domain', f"amazon{self.config['amazon_tld']}")
                product['url'] = f"https://{domain}/dp/{asin}"
            
            # Price extraction with multiple methods
            price_text = ""
            price_value = 0
            
            # Method 1: Complete price structure
            price_range = container.find('span', class_='a-price-range')
            if price_range:
                price_text = price_range.get_text().strip()
            
            # Method 2: Combine price parts (handle French format with spaces as thousand separators)
            if not price_text:
                whole_elem = container.find('span', class_='a-price-whole')
                decimal_elem = container.find('span', class_='a-price-decimal')
                fraction_elem = container.find('span', class_='a-price-fraction')
                currency_elem = container.find('span', class_='a-price-symbol')
                
                if whole_elem:
                    # Get whole part (may contain spaces as thousand separators, e.g., "1 149")
                    whole_text = whole_elem.get_text().strip()
                    price_text = whole_text
                    
                    # Add decimal separator if present
                    if decimal_elem:
                        price_text += decimal_elem.get_text().strip()
                    
                    # Add fraction part (decimal digits)
                    if fraction_elem:
                        price_text += fraction_elem.get_text().strip()
                    
                    # Add currency symbol if present
                    if currency_elem:
                        price_text += currency_elem.get_text().strip()
            
            # Method 3: Offscreen price
            if not price_text:
                offscreen_elem = container.find('span', class_='a-offscreen')
                if offscreen_elem:
                    price_text = offscreen_elem.get_text().strip()
            
            # Method 4: Look for any price-like text in the container
            if not price_text:
                all_text = container.get_text()
                price_patterns = [
                    r'(\d+[,\.]\d*)\s*€',
                    r'€\s*(\d+[,\.]\d*)',
                    r'(\d+[,\.]\d*)\s*EUR',
                    r'EUR\s*(\d+[,\.]\d*)',
                    r'(\d+[,\.]\d*)\s*euros',
                    r'euros\s*(\d+[,\.]\d*)'
                ]
                for pattern in price_patterns:
                    match = re.search(pattern, all_text)
                    if match:
                        price_text = match.group(0)
                        break
            
            # Extract numeric price value (handle French format: spaces as thousand separators, comma as decimal)
            if price_text:
                # Remove currency symbols
                price_clean = price_text.replace('€', '').replace('EUR', '').replace('euros', '').strip()
                
                # Handle French format: "1 149,00" -> 1149.00
                # Remove spaces (thousand separators) and replace comma with dot
                price_clean = price_clean.replace(' ', '').replace(',', '.')
                
                # Extract number
                price_match = re.search(r'(\d+\.?\d*)', price_clean)
                if price_match:
                    try:
                        price_value = float(price_match.group(1))
                        # Format as French price: "1149,00€"
                        product['price'] = f"{price_value:.2f}€".replace('.', ',')
                    except:
                        product['price'] = price_text
                else:
                    product['price'] = price_text
            else:
                product['price'] = "Price not available"
                price_value = 0
            
            # Rating extraction with multiple methods
            rating = 0
            rating_elem = container.find('span', class_='a-icon-alt')
            if rating_elem:
                rating_text = rating_elem.get_text()
                rating_match = re.search(r'(\d+[,\.]\d*)', rating_text)
                if rating_match:
                    rating = float(rating_match.group(1).replace(',', '.'))
            
            # Alternative rating extraction
            if rating == 0:
                # Look for star ratings in various formats
                star_elements = container.find_all(['span', 'div'], class_=re.compile(r'star|rating'))
                for elem in star_elements:
                    text = elem.get_text()
                    rating_match = re.search(r'(\d+[,\.]\d*)', text)
                    if rating_match:
                        rating = float(rating_match.group(1).replace(',', '.'))
                        break
            
            # If still no rating, look for any text with rating pattern
            if rating == 0:
                all_text = container.get_text()
                rating_match = re.search(r'(\d+[,\.]\d*)\s*de\s*5|(\d+[,\.]\d*)\s*out\s*of\s*5|(\d+[,\.]\d*)\s*/\s*5', all_text)
                if rating_match:
                    rating = float((rating_match.group(1) or rating_match.group(2) or rating_match.group(3)).replace(',', '.'))
            
            product['rating'] = rating
            
            # Review count extraction (improved with multiple methods)
            review_count = 0
            
            # Method 1: Look for review count in span with a-size-base class
            review_elems = container.find_all('span', class_='a-size-base')
            for elem in review_elems:
                text = elem.get_text()
                if '(' in text and ')' in text:
                    # Match patterns like "(1,234)" or "(1 234)" or "(1234)" or "(2 k)"
                    review_match = re.search(r'\(([\d\s,.]+k?)\)', text, re.I)
                    if review_match:
                        count_text = review_match.group(1).strip()
                        review_count = self.parse_review_count(count_text)
                        if review_count > 0:
                            break
            
            # Method 2: Look for review count in aria-label attributes
            if review_count == 0:
                aria_labels = container.find_all(attrs={'aria-label': re.compile(r'ratings?|reviews?|avis', re.I)})
                for elem in aria_labels:
                    aria_label = elem.get('aria-label', '')
                    if aria_label:
                        review_count = self.parse_review_count(aria_label)
                        if review_count > 0:
                            break
            
            # Method 3: Look for review count in text content with patterns
            if review_count == 0:
                all_text = container.get_text()
                # Match patterns like "1,234 avis" or "1,234 reviews" or "2 k avis" or "(2 k)"
                review_patterns = [
                    r'([\d.,\s]+k?)\s*(?:avis|reviews?|ratings?)',  # Handles "2 k avis"
                    r'\(([\d.,\s]+k?)\)',  # Handles "(2 k)"
                ]
                for pattern in review_patterns:
                    review_match = re.search(pattern, all_text, re.I)
                    if review_match:
                        count_text = review_match.group(1).strip()
                        review_count = self.parse_review_count(count_text)
                        if review_count > 0:
                            break
            
            product['review_count'] = review_count
            
            # QUALITY FILTERING: Skip products with placeholder images (indicates broken/unavailable product)
            if product.get('image') and 'grey-pixel.gif' in product['image']:
                safe_print(f"  [SKIP] Placeholder image detected: '{title_text[:30]}...'")
                return None
            
            # Quality filtering (disabled - accept all products)
            # Price will be extracted from product detail page, so no filtering here
            
            # Main image
            img_elem = container.find('img', class_='s-image')
            if not img_elem:
                img_elem = container.find('img')
            if img_elem:
                src = img_elem.get('src') or img_elem.get('data-src')
                if src:
                    product['main_image'] = src
            
            # Brand extraction from title
            product['brand'] = self.extract_brand_from_title(title_text)
            
            # Extract ASIN from URL
            asin = self.extract_asin_from_url(product['url'])
            product['asin'] = asin
            
            # Generate affiliate URL
            product['amazon_url'] = product['url']
            if asin:
                # Create clean affiliate URL with ASIN
                domain = self.config.get('amazon_domain', f"amazon{self.config['amazon_tld']}")
                product['affiliate_url'] = f"https://{domain}/dp/{asin}/?tag={self.config['affiliate_tag']}"
            else:
                # Fallback: add tag to existing URL
                separator = '&' if '?' in product['url'] else '?'
                product['affiliate_url'] = f"{product['url']}{separator}tag={self.config['affiliate_tag']}"
            
            product['scraped_at'] = datetime.now().isoformat()
            product['country'] = self.market
            product['currency'] = self.config['currency']
            
            return product
            
        except Exception as e:
            safe_print(f"[ERROR] Error extracting product: {str(e)}")
            return None
    
    def extract_asin_from_url(self, url):
        """Extract ASIN from Amazon URL"""
        try:
            # Common ASIN patterns in Amazon URLs
            patterns = [
                r'/dp/([A-Z0-9]{10})',
                r'/product/([A-Z0-9]{10})',
                r'/gp/product/([A-Z0-9]{10})',
                r'asin=([A-Z0-9]{10})',
                r'/([A-Z0-9]{10})/'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, url)
                if match:
                    return match.group(1)
            
            return None
        except Exception:
            return None
    
    def extract_brand_from_title(self, title):
        """Extract brand name from product title"""
        # Generic brands for various product categories
        brands = [
            'Samsung', 'Apple', 'iPhone', 'Xiaomi', 'Huawei', 'Nokia', 'Oppo', 'Realme', 
            'OnePlus', 'Motorola', 'LG', 'Sony', 'Google', 'Pixel', 'Honor', 'Vivo',
            'Alcatel', 'TCL', 'Blackview', 'Doogee', 'Ulefone', 'Cubot', 'Oukitel',
            'Cat', 'Caterpillar', 'Gigaset', 'Panasonic', 'Philips', 'Siemens',
            'Ninja', 'SEB', 'Moulinex', 'Tefal', 'Delonghi', 'Cosori', 'Cecotec',
            'Bosch', 'KitchenAid', 'Kenwood', 'Braun', 'Dyson', 'Shark', 'iRobot',
            'JBL', 'Sony', 'Bose', 'Sennheiser', 'Audio-Technica', 'Marshall',
            'Nike', 'Adidas', 'Puma', 'Reebok', 'Under Armour', 'New Balance'
        ]
        
        title_upper = title.upper()
        for brand in brands:
            if brand.upper() in title_upper:
                return brand
        
        # Fallback: first word
        words = title.split()
        return words[0] if words else "Unknown"
    
    def create_search_terms(self, category_name, level):
        """Create search terms based on category name and level"""
        category_lower = category_name.lower()
        search_terms = []
        
        if level == 0:  # Main categories
            search_terms = [category_lower, f"{category_lower} amazon"]
        
        elif level == 1:  # Brand subcategories
            brand_name = category_name.lower()
            search_terms = [f"{brand_name} {category_lower}", f"{brand_name} amazon"]
        
        elif level == 2:  # Specific models
            model_name = category_name.lower()
            search_terms = [model_name, f"{model_name} amazon"]
        
        else:
            # Fallback
            search_terms = [category_lower, f"{category_lower} amazon"]
        
        return search_terms
    
    def load_market_config(self, market):
        """Load market configuration from country-config.json"""
        try:
            config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'country-config.json')
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
            
            if market not in config_data['countries']:
                safe_print(f"[WARNING] Country '{market}' not found, using default '{config_data['default_country']}'")
                market = config_data['default_country']
            
            country_config = config_data['countries'][market]
            
            # Convert to expected format for backward compatibility
            return {
                "name": country_config["name"],
                "amazon_tld": f".{country_config['domain'].split('.')[1]}",  # Extract TLD from domain
                "amazon_domain": country_config["domain"],
                "affiliate_tag": country_config["affiliate_tag"],
                "language": country_config["language"],
                "currency": country_config["currency"],
                "currency_symbol": "€" if country_config["currency"] == "EUR" else "$"
            }
        except Exception as e:
            safe_print(f"[ERROR] Could not load country config: {e}")
            # Fallback to Spanish market
            return {
                "name": "Spain",
                "amazon_tld": ".es",
                "amazon_domain": "amazon.es",
                "affiliate_tag": "clickclickh02-21",
                "language": "es-ES",
                "currency": "EUR",
                "currency_symbol": "€"
            }
    
    def extract_all_media(self, response_text, soup):
        """Extract up to 5 images and videos from Amazon product page"""
        carousel_images = []
        carousel_videos = []
        
        # Method 1: Extract multiple images using regex patterns
        try:
            # Extract hiRes images (highest quality)
            hires_images = re.findall(r'"hiRes":"([^"]+)"', response_text)
            
            for img_url in hires_images[:5]:  # Limit to 5 images
                clean_url = img_url.replace('\\/', '/')
                if clean_url.startswith('http') and clean_url not in carousel_images:
                    carousel_images.append(clean_url)
            
            # If we don't have 5 images yet, get large images
            if len(carousel_images) < 5:
                large_images = re.findall(r'"large":"([^"]+)"', response_text)
                
                for img_url in large_images:
                    if len(carousel_images) >= 5:
                        break
                    clean_url = img_url.replace('\\/', '/')
                    if clean_url.startswith('http') and clean_url not in carousel_images:
                        carousel_images.append(clean_url)
            
            # If still not enough, get main images
            if len(carousel_images) < 5:
                main_images = re.findall(r'"main":"([^"]+)"', response_text)
                
                for img_url in main_images:
                    if len(carousel_images) >= 5:
                        break
                    clean_url = img_url.replace('\\/', '/')
                    if clean_url.startswith('http') and clean_url not in carousel_images:
                        carousel_images.append(clean_url)
                        
        except Exception as e:
            safe_print(f"  [WARNING] Image extraction failed: {e}")
        
        # Method 2: Fallback to carousel JSON if regex didn't work
        if len(carousel_images) < 5:
            try:
                carousel_pattern = r'"colorImages":\s*{\s*"initial":\s*(\[.*?\])'
                carousel_match = re.search(carousel_pattern, response_text, re.DOTALL)
                
                if carousel_match:
                    carousel_data = json.loads(carousel_match.group(1))
                    safe_print(f"  [DEBUG] Found carousel JSON with {len(carousel_data)} items")
                    
                    for item in carousel_data:
                        if len(carousel_images) >= 5:
                            break
                        if isinstance(item, dict):
                            img_url = item.get('hiRes') or item.get('large') or item.get('main')
                            if img_url and img_url.startswith('http') and img_url not in carousel_images:
                                carousel_images.append(img_url)
                                
            except Exception as e:
                safe_print(f"  [WARNING] Carousel JSON extraction failed: {e}")
        
        # Method 3: Extract videos
        try:
            video_urls = re.findall(r'"videoUrl":"([^"]+)"', response_text)
            for video_url in video_urls[:2]:  # Limit to 2 videos
                clean_url = video_url.replace('\\/', '/')
                if clean_url.startswith('http') and clean_url not in carousel_videos:
                    carousel_videos.append(clean_url)
        except Exception as e:
            safe_print(f"  [WARNING] Video extraction failed: {e}")
        
        # Log final image count
        safe_print(f"  [OK] Extracted {len(carousel_images)} carousel images and {len(carousel_videos)} videos")
        
        # Enhance image quality by upgrading Amazon's size parameters
        enhanced_images = []
        for img_url in carousel_images:
            try:
                enhanced_url = img_url
                
                # Upgrade to highest quality (1500px)
                size_upgrades = {
                    '._SL75_': '._SL1500_',
                    '._SL160_': '._SL1500_',
                    '._SL300_': '._SL1500_',
                    '._SL500_': '._SL1500_',
                    '._AC_SL75_': '._AC_SL1500_',
                    '._AC_SL160_': '._AC_SL1500_',
                    '._AC_SL300_': '._AC_SL1500_',
                    '._AC_SL500_': '._AC_SL1500_',
                }
                
                for old_size, new_size in size_upgrades.items():
                    enhanced_url = enhanced_url.replace(old_size, new_size)
                
                enhanced_images.append(enhanced_url)
                
            except Exception:
                enhanced_images.append(img_url)
        
        # Remove duplicates while preserving order and limit to 5 images
        final_images = []
        seen = set()
        for img in enhanced_images:
            if img not in seen and len(img) > 30 and len(final_images) < 5:
                seen.add(img)
                final_images.append(img)
        
        # Remove duplicates from videos
        final_videos = []
        seen_videos = set()
        for video in carousel_videos:
            if video not in seen_videos and len(video) > 30:
                seen_videos.add(video)
                final_videos.append(video)
        
        safe_print(f"  [OK] Extracted {len(final_images)} carousel images and {len(final_videos)} videos")
        return final_images, final_videos
    
    def parse_review_count(self, text):
        """
        Parse review count from text, handling 'k' notation (thousands) and spaces
        Examples: "2 k" -> 2000, "2,0 k" -> 2000, "2 000" -> 2000, "1,234" -> 1234
        """
        if not text:
            return 0
        
        text_original = text.strip()
        text_lower = text_original.lower()
        
        # Handle "k" notation (thousands) - e.g., "2 k", "2,0 k", "2.0k", "2,0k"
        k_pattern = r'([\d.,\s]+)\s*k\b'
        k_match = re.search(k_pattern, text_lower)
        if k_match:
            try:
                # Extract number with comma or dot as decimal separator
                num_str = k_match.group(1).strip()
                # Remove all spaces (thousand separators)
                num_str = re.sub(r'\s+', '', num_str)
                # Replace comma with dot for decimal parsing (French format: "2,0" = 2.0)
                num_str = num_str.replace(',', '.')
                num_value = float(num_str)
                # Convert to integer (multiply by 1000 for "k")
                result = int(num_value * 1000)
                return result
            except Exception as e:
                safe_print(f"  [WARNING] Could not parse k notation '{text_original}': {e}")
        
        # Handle regular numbers (no "k") - e.g., "2 000", "2,000", "2000"
        # Remove all whitespace (including non-breaking spaces) and separators
        num_str = re.sub(r'\s+', '', text_original)  # Remove all whitespace
        # Try to extract number pattern
        num_match = re.search(r'([\d,]+)', num_str)
        if num_match:
            try:
                # Remove comma separators and convert to int
                count_str = num_match.group(1).replace(',', '').replace('.', '')
                if count_str:
                    result = int(count_str)
                    if result > 0:
                        return result
            except Exception as e:
                safe_print(f"  [WARNING] Could not parse number '{text_original}': {e}")
        
        safe_print(f"  [WARNING] Could not parse review count from '{text_original}'")
        return 0
    
    def extract_review_count_from_detail_page(self, soup, response_text):
        """Extract review count from Amazon product detail page with multiple methods"""
        review_count = 0
        
        # Method 1: Look for review count in span with id="acrCustomerReviewText"
        review_elem = soup.find('span', {'id': 'acrCustomerReviewText'})
        if review_elem:
            review_text = review_elem.get_text().strip()
            review_count = self.parse_review_count(review_text)
            if review_count > 0:
                return review_count
        
        # Method 2: Look for review count in various span classes
        review_spans = soup.find_all('span', class_=re.compile(r'review|rating|avis', re.I))
        for span in review_spans:
            text = span.get_text().strip()
            if not text:
                continue
            # Look for patterns like "(1,234)" or "1,234 avis" or "1,234 reviews" or "2 k avis"
            review_match = re.search(r'\(?([\d.,\s]+k?)\)?\s*(?:avis|reviews?|ratings?)', text, re.I)
            if review_match:
                count_text = review_match.group(1).strip()
                review_count = self.parse_review_count(count_text)
                if review_count > 0:
                    return review_count
        
        # Method 3: Extract from response text using regex patterns
        try:
            # Look for review count in JSON data
            review_patterns = [
                r'"totalReviews":\s*(\d+)',
                r'"reviewCount":\s*(\d+)',
                r'"numberOfReviews":\s*(\d+)',
                r'totalReviews["\']?\s*:\s*(\d+)',
            ]
            for pattern in review_patterns:
                match = re.search(pattern, response_text)
                if match:
                    try:
                        review_count = int(match.group(1))
                        if review_count > 0:
                            return review_count
                    except:
                        continue
        except:
            pass
        
        # Method 4: Look for review count in aria-label or data attributes
        review_links = soup.find_all('a', href=re.compile(r'#customerReviews|reviews'))
        for link in review_links:
            aria_label = link.get('aria-label', '')
            if aria_label:
                review_count = self.parse_review_count(aria_label)
                if review_count > 0:
                    return review_count
        
        return review_count
    
    def extract_price_from_detail_page(self, soup):
        """Extract price from Amazon product detail page with multiple methods
        Prioritizes main product price, not alternative seller prices
        """
        price_text = ""
        price_value = 0
        
        # Method 1: Main price display - look for the primary price (not alternative sellers)
        # The main price is usually in a div with id="corePriceDisplay_desktop_feature_div" or similar
        # or in a span with class="a-price" that's not inside "olp" (Other Listings Price) sections
        # Look for "Prix, page produit" text to identify the main price
        
        # Try to find the main price container first (avoid alternative sellers)
        # Look for text containing "Prix, page produit" or "price" to find main price section
        main_price_container = None
        all_divs = soup.find_all('div')
        for div in all_divs:
            div_text = div.get_text().lower()
            # Look for "prix, page produit" or similar main price indicators
            if 'prix, page produit' in div_text or ('prix' in div_text and 'page produit' in div_text):
                # Check if this div contains a price-whole element
                if div.find('span', class_='a-price-whole'):
                    main_price_container = div
                    break
        
        # Fallback to standard price containers
        if not main_price_container:
            main_price_container = soup.find('div', {'id': 'corePriceDisplay_desktop_feature_div'})
        if not main_price_container:
            main_price_container = soup.find('div', {'id': 'price'})
        if not main_price_container:
            main_price_container = soup.find('div', class_=re.compile(r'price', re.I))
        
        # If we found a main price container, extract from it
        if main_price_container:
            price_elem = main_price_container.find('span', class_='a-price-whole')
            if price_elem:
                # Get whole part (may contain spaces as thousand separators, e.g., "1 149")
                # Note: get_text() will include nested spans like a-price-decimal, so we get "1 149,"
                whole_text = price_elem.get_text().strip()
                
                # Build price text from parts
                price_text = whole_text
                
                # Check if decimal separator is already included (from nested a-price-decimal span)
                # If not, look for it separately
                if ',' not in price_text and '.' not in price_text:
                    decimal_elem = main_price_container.find('span', class_='a-price-decimal')
                    if decimal_elem:
                        decimal_text = decimal_elem.get_text().strip()
                        price_text += decimal_text
                
                # Look for fraction part (decimal digits)
                fraction_elem = main_price_container.find('span', class_='a-price-fraction')
                if fraction_elem:
                    fraction_text = fraction_elem.get_text().strip()
                    price_text += fraction_text
                
                # Look for currency symbol
                currency_elem = main_price_container.find('span', class_='a-price-symbol')
                if currency_elem:
                    currency_text = currency_elem.get_text().strip()
                    price_text += currency_text
        
        # Method 1b: If no main container found, try direct search but exclude "olp" (other listings)
        if not price_text:
            # Find all price-whole spans, but exclude those in "olp" sections (alternative sellers)
            all_price_wholes = soup.find_all('span', class_='a-price-whole')
            for price_elem in all_price_wholes:
                # Check if this price is NOT in an alternative seller section
                parent = price_elem.find_parent()
                if parent:
                    parent_text = parent.get_text().lower()
                    # Skip if it's in an "autres vendeurs" or "other sellers" section
                    if 'autres vendeurs' in parent_text or 'other sellers' in parent_text or 'olp' in str(parent.get('class', [])).lower():
                        continue
                    
                    # This looks like the main price
                    # Note: get_text() will include nested spans like a-price-decimal
                    price_text = price_elem.get_text().strip()
                    
                    # Check if decimal separator is already included (from nested a-price-decimal span)
                    # If not, look for it separately
                    if ',' not in price_text and '.' not in price_text:
                        decimal_elem = parent.find('span', class_='a-price-decimal')
                        if decimal_elem:
                            price_text += decimal_elem.get_text().strip()
                    
                    # Look for fraction part
                    fraction_elem = parent.find('span', class_='a-price-fraction')
                    if fraction_elem:
                        price_text += fraction_elem.get_text().strip()
                    
                    # Look for currency symbol
                    currency_elem = parent.find('span', class_='a-price-symbol')
                    if currency_elem:
                        price_text += currency_elem.get_text().strip()
                    
                    if price_text:
                        break
        
        # Method 2: Price range (for products with multiple options)
        if not price_text:
            price_range = soup.find('span', class_='a-price-range')
            if price_range:
                price_text = price_range.get_text().strip()
        
        # Method 3: Offscreen price (hidden price)
        if not price_text:
            offscreen_elem = soup.find('span', class_='a-offscreen')
            if offscreen_elem:
                price_text = offscreen_elem.get_text().strip()
        
        # Method 4: Deal price (for discounted items)
        if not price_text:
            deal_price = soup.find('span', {'id': 'priceblock_dealprice'})
            if deal_price:
                price_text = deal_price.get_text().strip()
        
        # Method 5: Regular price
        if not price_text:
            regular_price = soup.find('span', {'id': 'priceblock_ourprice'})
            if regular_price:
                price_text = regular_price.get_text().strip()
        
        # Method 6: Kindle price (for digital products)
        if not price_text:
            kindle_price = soup.find('span', {'id': 'priceblock_kindleprice'})
            if kindle_price:
                price_text = kindle_price.get_text().strip()
        
        # Method 7: Look for any price-like text in the page
        if not price_text:
            all_text = soup.get_text()
            price_patterns = [
                r'(\d+[,\.]\d*)\s*€',
                r'€\s*(\d+[,\.]\d*)',
                r'(\d+[,\.]\d*)\s*EUR',
                r'EUR\s*(\d+[,\.]\d*)',
                r'(\d+[,\.]\d*)\s*euros',
                r'euros\s*(\d+[,\.]\d*)',
                r'(\d+[,\.]\d*)\s*€\s*-\s*(\d+[,\.]\d*)\s*€',  # Price range
            ]
            for pattern in price_patterns:
                match = re.search(pattern, all_text)
                if match:
                    price_text = match.group(0)
                    break
        
        # Extract numeric price value (handle French format: spaces as thousand separators, comma as decimal)
        if price_text:
            # Handle price ranges (take the first price)
            if '-' in price_text:
                price_text = price_text.split('-')[0].strip()
            
            # Remove currency symbols
            price_clean = price_text.replace('€', '').replace('EUR', '').replace('euros', '').strip()
            
            # Fix double commas (can happen if decimal separator is included twice)
            price_clean = price_clean.replace(',,', ',').replace('..', '.')
            
            # Handle French format: "1 636,89" -> 1636.89
            # Remove ALL types of spaces (including non-breaking spaces U+00A0, thin spaces, etc.)
            # Use regex to remove all Unicode whitespace characters
            price_clean = re.sub(r'\s+', '', price_clean)  # Remove all whitespace characters
            # Replace comma with dot for decimal parsing
            price_clean = price_clean.replace(',', '.')
            
            # Extract number - match the FULL number (not just first digit)
            # Pattern: match all digits and decimal part
            price_match = re.search(r'(\d+\.?\d*)', price_clean)
            if price_match:
                matched_text = price_match.group(1)
                try:
                    price_value = float(matched_text)
                    # Format as French price: "1636,89€"
                    formatted_price = f"{price_value:.2f}€".replace('.', ',')
                    return formatted_price
                except Exception as e:
                    safe_print(f"  [WARNING] Could not convert price '{matched_text}' to float: {e}")
                    return price_text
            else:
                safe_print(f"  [WARNING] No number pattern found in price text: '{price_clean}' (original: '{price_text}')")
                return price_text
        
        safe_print(f"  [WARNING] No price text found in detail page")
        return None
    
    def get_detailed_product_info(self, product):
        """Get detailed product information from product page"""
        asin = product.get('asin')
        if not asin:
            safe_print(f"  [ERROR] No ASIN found for product")
            return None
        
        # Check cache first
        cache_key = self.get_cache_key('product', asin)
        cached_result = self.get_cached_data(cache_key)
        if cached_result:
            safe_print(f"  [CACHE] Using cached product details for ASIN: {asin}")
            return cached_result
        
        safe_print(f"  [SEARCH] Getting details for: {product['title'][:30]}...")
        
        response = self.make_request(product['url'])
        if not response:
            safe_print("  [ERROR] Failed to get product page")
            return None
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Enhanced media extraction from Amazon carousel
        all_images, videos = self.extract_all_media(response.text, soup)
        
        # Set main image and gallery (limit to 5 images)
        product['image'] = all_images[0] if all_images else product.get('main_image')
        product['images'] = all_images[:5]  # Limit to 5 images max
        product['videos'] = videos[:2]  # Limit to 2 videos max
        
        # Extract product description/features
        descriptions = []
        
        # Method 1: Feature bullets
        feature_bullets = soup.find('div', id='feature-bullets')
        if feature_bullets:
            bullets = feature_bullets.find_all('span', class_='a-list-item')
            for bullet in bullets[:8]:
                text = bullet.get_text(strip=True)
                if text and len(text) > 15 and not any(skip in text.lower() for skip in ['asin', 'dimensions', 'poids', 'fabricant']):
                    descriptions.append(text)
        
        # Method 2: About this item
        about_sections = soup.find_all(['h2', 'h3'], string=re.compile(r'À propos|About|Caractéristiques', re.I))
        for section in about_sections:
            feature_list = section.find_next_sibling('ul')
            if feature_list:
                items = feature_list.find_all('li')
                for item in items[:5]:
                    text = re.sub(r'\s+', ' ', item.get_text(strip=True))
                    if text and len(text) > 15:
                        descriptions.append(text)
        
        product['description'] = descriptions[:10]
        
        # Extract brand info
        brand_elem = soup.find('a', {'id': 'bylineInfo'})
        if brand_elem:
            product['brand'] = brand_elem.get_text(strip=True)
        
        # Extract price from product detail page (more accurate than search results)
        detail_price = self.extract_price_from_detail_page(soup)
        if detail_price:
            # Always use detail page price (it's more accurate)
            old_price = product.get('price', 'N/A')
            product['price'] = detail_price
            safe_print(f"  [PRICE] Updated price from product page: {old_price} -> {detail_price}")
        else:
            # If no price found on detail page, keep search result price but warn
            if product.get('price'):
                safe_print(f"  [WARNING] No price found on product detail page, using search result price: {product.get('price')}")
            else:
                safe_print(f"  [WARNING] No price found on product detail page or search results")
        
        # Extract review count from product detail page (more accurate than search results)
        detail_review_count = self.extract_review_count_from_detail_page(soup, response.text)
        if detail_review_count and detail_review_count > 0:
            product['review_count'] = detail_review_count
            safe_print(f"  [REVIEWS] Updated review count from product page: {detail_review_count}")
        elif not product.get('review_count') or product.get('review_count') == 0:
            safe_print(f"  [WARNING] No review count found on product detail page")
        
        # Ensure ASIN is properly set
        if not product.get('asin'):
            # Try to extract ASIN from URL
            asin = self.extract_asin_from_url(product['url'])
            if asin:
                product['asin'] = asin
                safe_print(f"  [FIX] Extracted ASIN from URL: {asin}")
            else:
                safe_print(f"  [WARNING] Could not extract ASIN for product")
                return None
        
        safe_print(f"  [OK] Extracted {len(product['description'])} description points")
        
        # Cache the detailed product info
        self.cache_data(cache_key, product, 'product')
        
        return product
    
    def scrape_category_products(self, category):
        """Scrape products for subcategories only (skip main categories)"""
        category_id = category['categoryId']
        category_name = category.get('name', category.get('categoryNameCanonical', 'Unknown'))
        level = category['level']
        
        # Skip main categories (level 0) - they are organizational only
        if level == 0 or not category.get('needs_products', False):
            safe_print(f"\n[SKIP] Main category (organizational only): {category_name}")
            return []
        
        # Skip if already completed
        if category_id in self.completed_categories:
            safe_print(f"\n[SKIP] Category already completed: {category_name}")
            return []
        
        safe_print(f"\n[CATEGORY] Scraping subcategory: {category_name} (Level {level})")
        
        # Use targetKeywords from the category structure
        target_keywords = category.get('targetKeywords', [])
        recommended_products = category.get('recommended_products', 12)  # Default: 12 products per subcategory
        
        # Get priceRange if this is a price subcategory
        price_range = category.get('priceRange')
        
        if not target_keywords:
            safe_print(f"[WARNING] No target keywords for {category_name}")
            return []
        
        safe_print(f"[TARGET] Keywords: {target_keywords}")
        safe_print(f"[TARGET] Recommended products: {recommended_products}")
        if price_range:
            low_price_display = price_range.get('lowPrice', 0) / 100
            high_price_display = price_range.get('highPrice') / 100 if price_range.get('highPrice') else '∞'
            safe_print(f"[PRICE] Price filter: {low_price_display}€ - {high_price_display}€")
        
        all_products = []
        
        try:
            # Search with target keywords from category structure
            for keyword_idx, search_term in enumerate(target_keywords):
                if len(all_products) >= recommended_products:
                    safe_print(f"[STOP] Already have {len(all_products)} products, skipping remaining keywords")
                    break
                    
                safe_print(f"[SEARCH] Keyword {keyword_idx + 1}/{len(target_keywords)}: '{search_term}' (have {len(all_products)}/{recommended_products} products)")
                
                # Search pages until we have enough products (smart stopping)
                for page in range(1, 5):  # Max 4 pages per keyword
                    if len(all_products) >= recommended_products:
                        safe_print(f"  [STOP] Reached target, stopping page search")
                        break
                        
                    safe_print(f"  [PAGE] Page {page} (need {recommended_products - len(all_products)} more products)...")
                    
                    # Try normal search with price range filter if available
                    products_on_page = self.search_products(search_term, page, fallback_mode=False, price_range=price_range)
                    
                    if not products_on_page:
                        safe_print(f"  [WARNING] No products found on page {page}")
                        break
                    
                    # IMPORTANT: Take only the FIRST products from the page (already filtered for non-sponsored)
                    # Process products in order to maintain page position priority
                    products_needed = recommended_products - len(all_products)
                    products_to_process = min(len(products_on_page), products_needed + 3)  # Process a few extra in case some fail
                    
                    # Take the FIRST products from the page (they're already in order, non-sponsored)
                    products_to_process_list = products_on_page[:products_to_process]
                    
                    safe_print(f"  [START] Processing first {len(products_to_process_list)} products from page (in order, need {products_needed} more)...")
                    
                    # Process in moderate batches for balanced performance
                    batch_size = min(4, products_needed + 2)  # Balanced batch size
                    
                    for batch_start in range(0, len(products_to_process_list), batch_size):
                        # Check if we already have enough products
                        if len(all_products) >= recommended_products:
                            safe_print(f"  [STOP] Reached target of {recommended_products} products, stopping early")
                            break
                        
                        # Take products in order from the list (first products from page)
                        batch_products = products_to_process_list[batch_start:batch_start + batch_size]
                        
                        # Process this small batch in parallel
                        with concurrent.futures.ThreadPoolExecutor(max_workers=min(batch_size, self.max_workers)) as executor:
                            future_to_product = {
                                executor.submit(self.get_detailed_product_info, product): product 
                                for product in batch_products
                            }
                            
                            for future in concurrent.futures.as_completed(future_to_product):
                                # Check if we have enough BEFORE processing result
                                current_count = len(all_products)
                                if current_count >= recommended_products:
                                    # Cancel remaining futures in this batch
                                    for f in future_to_product:
                                        if not f.done():
                                            f.cancel()
                                    safe_print(f"  [STOP] Already have {current_count} products, cancelling remaining batch")
                                    break
                                
                                try:
                                    detailed_product = future.result(timeout=20)  # Reduced from 30s to 20s
                                    if detailed_product:
                                        all_products.append(detailed_product)
                                        current_count = len(all_products)
                                        safe_print(f"  [OK] Product {current_count}/{recommended_products}: {detailed_product['title'][:30]}...")
                                        
                                        # Stop immediately if we reached the target
                                        if current_count >= recommended_products:
                                            safe_print(f"  [SUCCESS] Reached target of {recommended_products} products! Stopping immediately.")
                                            # Cancel remaining futures
                                            for f in future_to_product:
                                                if not f.done():
                                                    f.cancel()
                                            break
                                except concurrent.futures.TimeoutError:
                                    safe_print(f"  [TIMEOUT] Product processing timed out, skipping")
                                    continue
                                except Exception as exc:
                                    safe_print(f"  [ERROR] Product failed: {exc}")
                                    continue
                                
                                # Double-check after each product (in case of race condition)
                                if len(all_products) >= recommended_products:
                                    for f in future_to_product:
                                        if not f.done():
                                            f.cancel()
                                    break
                        
                        # Break out of batch loop if we have enough
                        if len(all_products) >= recommended_products:
                            break
                    
                    # If we have enough products, break out of page loop
                    if len(all_products) >= recommended_products:
                        break
                    
                    # Rate limiting between pages (adaptive)
                    page_delay = random.uniform(self.current_delay[0] * 1.2, self.current_delay[1] * 1.2)
                    time.sleep(page_delay)
                    
                    if len(products_on_page) < 5:  # Not many products left
                        break
            
            # Limit to target count and add category info
            final_products = all_products[:recommended_products]
            for product in final_products:
                product['category_id'] = category['categoryId']
                product['category_name'] = category_name
                product['category_level'] = level
                
                # Save individual product immediately
                self.save_individual_product(product, category)
            
            self.all_products[category['categoryId']] = final_products
            
            # Mark category as completed and save progress
            self.completed_categories.add(category_id)
            self.save_progress()
            
            safe_print(f"[SUCCESS] Final: {len(final_products)} products for {category_name}")
            safe_print(f"[PROGRESS] Category completed and saved to progress file")
            
            return final_products
            
        except Exception as e:
            safe_print(f"[ERROR] Failed to scrape category {category_name}: {e}")
            return []
    
    def scrape_sample_categories(self, max_categories=5):
        """Scrape a sample of subcategories for testing with parallel processing"""
        safe_print("[START] Starting Sample Product Scraping with Parallel Processing...")
        
        # Get sample subcategories only (skip main categories)
        subcategories = [cat for cat in self.categories if cat['level'] == 1 and cat.get('needs_products', True)]
        sample_categories = subcategories[:max_categories]
        
        safe_print(f"[STATS] Sample categories to process: {len(sample_categories)}")
        for cat in sample_categories:
            safe_print(f"  - {cat.get('name', cat.get('categoryNameCanonical', 'Unknown'))} (Level {cat['level']})")
        
        total_products = 0
        
        # Process categories in parallel - balanced for testing
        safe_print(f"[SPEED] Processing categories in parallel (4 at a time)...")
        batch_size = 4  # Balanced batch size
        total_batches = (len(sample_categories) + batch_size - 1) // batch_size
        
        for batch_num in range(total_batches):
            start_idx = batch_num * batch_size
            end_idx = min(start_idx + batch_size, len(sample_categories))
            batch_categories = sample_categories[start_idx:end_idx]
            
            safe_print(f"\n--- Batch {batch_num + 1}/{total_batches} ---")
            
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
                future_to_category = {
                    executor.submit(self.scrape_category_products, category): category 
                    for category in batch_categories
                }
                
                batch_products = 0
                for i, future in enumerate(concurrent.futures.as_completed(future_to_category), 1):
                    category = future_to_category[future]
                    category_name = category.get('name', category.get('categoryNameCanonical', 'Unknown'))
                    
                    try:
                        products = future.result()
                        batch_products += len(products)
                        total_products += len(products)
                        safe_print(f"[SUCCESS] Category {category_name}: {len(products)} products")
                    except Exception as e:
                        safe_print(f"[ERROR] Error with category {category_name}: {e}")
                
                safe_print(f"[BATCH] Completed batch {batch_num + 1}: {batch_products} products")
        
        safe_print(f"\n[SUCCESS] Sample Scraping Complete!")
        safe_print(f"[STATS] Total Products: {total_products}")
        safe_print(f"[CACHE] Cache hits: {self.cache_hits}, Cache misses: {self.cache_misses}")
        safe_print(f"[CACHE] Cache efficiency: {(self.cache_hits / (self.cache_hits + self.cache_misses) * 100):.1f}%" if (self.cache_hits + self.cache_misses) > 0 else "[CACHE] No cache activity")
    
    def scrape_all_categories(self):
        """Scrape only subcategories (skip main categories) with parallel processing"""
        safe_print("[START] Starting Full Product Scraping with Parallel Processing...")
        safe_print(f"[STATS] Total categories: {len(self.categories)}")
        safe_print(f"[PROGRESS] Already completed: {len(self.completed_categories)}")
        
        # Filter: Only subcategories (level 1) that need products
        subcategories = [cat for cat in self.categories if cat['level'] == 1 and cat.get('needs_products', True)]
        safe_print(f"[INFO] Main categories (level 0) are organizational only - skipping product scraping")
        safe_print(f"[STATS] Subcategories to scrape: {len(subcategories)}")
        
        # Filter out completed categories
        remaining_categories = [cat for cat in subcategories if cat['categoryId'] not in self.completed_categories]
        safe_print(f"[STATS] Remaining subcategories to process: {len(remaining_categories)}")
        safe_print(f"[SPEED] Processing 4 subcategories in parallel for optimized efficiency")
        
        if not remaining_categories:
            safe_print("[SUCCESS] All categories already completed!")
            return
        
        total_products = 0
        
        # Process categories in balanced batches
        batch_size = 6  # Balanced batch size
        total_batches = (len(remaining_categories) + batch_size - 1) // batch_size
        
        for batch_num in range(total_batches):
            start_idx = batch_num * batch_size
            end_idx = min(start_idx + batch_size, len(remaining_categories))
            batch_categories = remaining_categories[start_idx:end_idx]
            
            safe_print(f"\n--- Batch {batch_num + 1}/{total_batches} (Categories {start_idx + 1}-{end_idx}) ---")
            
            # Process batch in parallel with balanced workers
            with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
                future_to_category = {
                    executor.submit(self.scrape_category_products, category): category 
                    for category in batch_categories
                }
                
                batch_products = 0
                for i, future in enumerate(concurrent.futures.as_completed(future_to_category), 1):
                    category = future_to_category[future]
                    category_name = category.get('name', category.get('categoryNameCanonical', 'Unknown'))
                    
                    try:
                        products = future.result()
                        batch_products += len(products)
                        total_products += len(products)
                        safe_print(f"[SUCCESS] Category {category_name}: {len(products)} products")
                    except Exception as e:
                        safe_print(f"[ERROR] Error with category {category_name}: {e}")
                
                safe_print(f"[BATCH] Completed batch {batch_num + 1}: {batch_products} products")
            
            # Rest between batches - balanced rest time
            if batch_num < total_batches - 1:  # Don't rest after last batch
                safe_print(f"[REST] Resting between batches...")
                time.sleep(random.uniform(2, 3))  # Balanced rest time
        
        safe_print(f"\n[SUCCESS] Full Scraping Complete!")
        safe_print(f"[STATS] Total Products: {total_products}")
        safe_print(f"[CACHE] Cache hits: {self.cache_hits}, Cache misses: {self.cache_misses}")
        safe_print(f"[CACHE] Cache efficiency: {(self.cache_hits / (self.cache_hits + self.cache_misses) * 100):.1f}%" if (self.cache_hits + self.cache_misses) > 0 else "[CACHE] No cache activity")
        safe_print(f"[PROGRESS] All progress saved to {self.progress_file}")
    
    def get_category_folder_path(self, category):
        """Get the folder path for a category based on its slug"""
        category_slug = category.get('slug', '')
        if not category_slug:
            # Fallback: create slug from category name
            category_name = category.get('name', 'unknown')
            category_slug = self.create_slug(category_name)
        
        # Use the full category slug (includes main/subcategory hierarchy)
        # e.g., "par-type-et-usage/chaise-basse"
        return category_slug
    
    def save_individual_product(self, product, category):
        """Save individual product immediately to avoid data loss, organized by category"""
        try:
            asin = product.get('asin')
            if not asin:
                safe_print(f"[WARNING] No ASIN found for product, skipping save")
                return None
            
            # Validate price against category price range if this is a price category
            price_range = category.get('priceRange')
            if price_range:
                try:
                    # Get product price and parse it correctly (handle European format: "79,99" or "79.99" or "79,99€")
                    product_price_raw = product.get('price', '0')
                    if not product_price_raw:
                        product_price_raw = '0'
                    
                    # Clean and parse price: remove currency symbols, spaces, handle both comma and dot as decimal separator
                    product_price_str = str(product_price_raw).replace('€', '').replace('$', '').replace('£', '').replace(' ', '').strip()
                    
                    # Handle European decimal format (comma as decimal separator)
                    # Replace comma with dot for parsing, but be careful: "1.234,56" vs "1,234.56"
                    # Simple approach: if there's a comma and it's not the thousands separator, replace with dot
                    if ',' in product_price_str and '.' not in product_price_str:
                        # European format: "79,99" -> "79.99"
                        product_price_str = product_price_str.replace(',', '.')
                    elif ',' in product_price_str and '.' in product_price_str:
                        # Mixed format: determine which is decimal separator
                        # If comma comes after dot, comma is decimal: "1.234,56" -> "1234.56"
                        # If dot comes after comma, dot is decimal: "1,234.56" -> "1234.56"
                        comma_pos = product_price_str.rfind(',')
                        dot_pos = product_price_str.rfind('.')
                        if comma_pos > dot_pos:
                            # Comma is decimal separator: "1.234,56"
                            product_price_str = product_price_str.replace('.', '').replace(',', '.')
                        else:
                            # Dot is decimal separator: "1,234.56"
                            product_price_str = product_price_str.replace(',', '')
                    
                    # If price is 0 or not available, REJECT it for price categories
                    # (We need a valid price to verify it matches the range)
                    if not product_price_str or product_price_str == '0':
                        safe_print(f"[SKIP] Product {asin} has no price or price is 0, rejecting for price category '{category.get('name')}'")
                        return None
                    
                    # Try to parse the price
                    try:
                        product_price_float = float(product_price_str)
                    except ValueError:
                        safe_print(f"[SKIP] Product {asin} has invalid price format '{product_price_raw}', rejecting for price category '{category.get('name')}'")
                        return None
                    
                    # Convert to cents for comparison
                    product_price_cents = int(product_price_float * 100)
                    low_price_cents = price_range.get('lowPrice', 0)
                    high_price_cents = price_range.get('highPrice')
                    
                    # STRICT validation: product MUST be within price range (no tolerance for price categories)
                    # Amazon's price filter is not always reliable, so we enforce strict validation
                    price_valid = True
                    
                    # Check minimum price (strict: must be >= low_price_cents)
                    if product_price_cents < low_price_cents:
                        price_valid = False
                        safe_print(f"[PRICE CHECK] Product {asin} price {product_price_float}€ is BELOW minimum {low_price_cents/100}€")
                    
                    # Check maximum price (strict: must be <= high_price_cents if specified)
                    if high_price_cents and product_price_cents > high_price_cents:
                        price_valid = False
                        safe_print(f"[PRICE CHECK] Product {asin} price {product_price_float}€ is ABOVE maximum {high_price_cents/100}€")
                    
                    if not price_valid:
                        product_price_euros = product_price_float
                        low_price_euros = low_price_cents / 100
                        high_price_euros = high_price_cents / 100 if high_price_cents else '∞'
                        safe_print(f"[SKIP] Product {asin} price {product_price_euros}€ doesn't match category range {low_price_euros}€-{high_price_euros}€ for '{category.get('name')}'")
                        return None
                    else:
                        safe_print(f"[PRICE CHECK] Product {asin} price {product_price_float}€ is within range {low_price_cents/100}€-{high_price_cents/100 if high_price_cents else '∞'}€ - ACCEPTED")
                        
                except Exception as e:
                    safe_print(f"[ERROR] Could not validate price for product {asin}: {e}")
                    safe_print(f"[SKIP] Rejecting product {asin} due to price validation error")
                    return None
            
            # Convert to site format
            site_product = self.convert_to_site_format(product, category)
            
            # Create filename
            filename = f"{asin.lower()}.json"
            
            # Get category folder path
            category_folder = self.get_category_folder_path(category)
            
            # Determine path with category subfolder
            if os.path.basename(os.getcwd()) == 'scripts':
                filepath = os.path.join('..', 'data', 'products', category_folder, filename)
            else:
                filepath = os.path.join('data', 'products', category_folder, filename)
            
            # Create products directory and category subfolder if they don't exist
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            # Save the product
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(site_product, f, indent=2, ensure_ascii=False)
            
            # Update progress counter
            with self.products_saved_lock:
                self.products_saved_count += 1
                total_saved = self.products_saved_count
            
            safe_print(f"[SAVE] Product saved: {category_folder}/{filename} (Total: {total_saved})")
            return filepath
            
        except Exception as e:
            safe_print(f"[ERROR] Could not save individual product {product.get('asin', 'unknown')}: {str(e)}")
            return None
    
    def save_results(self, suffix=""):
        """Save scraping results"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Main results file
        results_file = f"amazon_products_{suffix}_{timestamp}.json"
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump({
                'products_by_category': self.all_products,
                'statistics': self.get_statistics(),
                'scraping_config': {
                    'tier_limits': self.tier_limits,
                    'min_rating': 'DISABLED - scraping all products',
                    'price_extraction': 'from_product_detail_pages'
                },
                'timestamp': datetime.now().isoformat()
            }, f, indent=2, ensure_ascii=False)
        
        safe_print(f"[SAVE] Results saved:")
        safe_print(f"  [OK] Main file: {results_file}")
        safe_print(f"  [OK] Individual products already saved progressively")
        
        self.print_summary()
    
    def convert_to_site_format(self, scraped_product, category=None):
        """Convert scraped product to site format"""
        return {
            "productId": scraped_product['asin'],
            "name": scraped_product['title'],
            "slug": self.create_slug(scraped_product['title']),
            "description": " | ".join(scraped_product.get('description', [])[:5]),
            "shortDescription": scraped_product['title'][:100],
            "price": scraped_product.get('price', 'Price not available').replace('€', '').strip(),
            "compareAtPrice": int(float(scraped_product.get('price', '100').replace('€', '').replace(',', '.')) * 1.15) if scraped_product.get('price', '').replace('€', '').replace(',', '.').replace('.', '').isdigit() else 100,
            "images": scraped_product.get('images', [scraped_product.get('image', '')]) if scraped_product.get('images') else [scraped_product.get('image', '')],
            "videos": scraped_product.get('videos', []),
            "category": scraped_product.get('category_name', 'Product'),
            "tags": [scraped_product.get('brand', '').lower(), scraped_product.get('category_name', '').lower()],
            "amazonUrl": scraped_product.get('affiliate_url', ''),
            "amazonASIN": scraped_product['asin'],
            "affiliateId": self.config['affiliate_tag'],
            "originalAmazonTitle": scraped_product['title'],
            "amazonPrice": scraped_product.get('price', 'Price not available'),
            "amazonRating": scraped_product.get('rating', 4.0),
            "amazonReviewCount": scraped_product.get('review_count', 0),
            "brand": scraped_product.get('brand', 'Unknown'),
            "seo": {
                "title": "",
                "description": "",
                "keywords": []
            },
            "reviews": {
                "averageRating": scraped_product.get('rating', 4.0),
                "totalReviews": scraped_product.get('review_count', 0),
                "breakdown": {"5": 60, "4": 25, "3": 10, "2": 3, "1": 2}
            }
        }
    
    def create_slug(self, title):
        """Create URL slug from title"""
        slug = title.lower()
        # Convert accented characters to their non-accented equivalents
        slug = re.sub(r'[áàäâã]', 'a', slug)
        slug = re.sub(r'[éèëê]', 'e', slug)
        slug = re.sub(r'[íìïî]', 'i', slug)
        slug = re.sub(r'[óòöôõ]', 'o', slug)
        slug = re.sub(r'[úùüû]', 'u', slug)
        slug = re.sub(r'[ñ]', 'n', slug)
        slug = re.sub(r'[ç]', 'c', slug)
        slug = re.sub(r'[^\w\s-]', '', slug)
        slug = re.sub(r'[-\s]+', '-', slug)
        return slug.strip('-')[:50]
    
    def get_statistics(self):
        """Get comprehensive statistics with hierarchical breakdown"""
        total_products = sum(len(prods) for prods in self.all_products.values())
        
        stats = {
            'total_products': total_products,
            'categories_processed': len(self.all_products),
            'unique_asins': len(self.used_asins),
            'products_by_level': {},
            'brands_distribution': {},
            'price_distribution': {'under_50': 0, '50_100': 0, '100_200': 0, 'over_200': 0},
            'hierarchical_summary': {}
        }
        
        # Calculate by level (0 = main categories, 1 = subcategories)
        for level in [0, 1]:
            level_products = 0
            level_categories = 0
            
            for products in self.all_products.values():
                if products and products[0].get('category_level') == level:
                    level_products += len(products)
                    level_categories += 1
            
            if level_categories > 0:
                level_name = "main_categories" if level == 0 else "subcategories"
                if level == 0:
                    expected_per_category = "0"  # Main categories have no products
                    target_total = 0
                else:
                    expected_per_category = "12"  # Subcategories have 12 products each
                    target_total = level_categories * 12
                stats['products_by_level'][level_name] = {
                    'total_products': level_products,
                    'categories': level_categories,
                    'avg_per_category': round(level_products / level_categories, 1),
                    'expected_per_category': expected_per_category,
                    'target_total': target_total
                }
        
        # Brand and price distribution
        for products in self.all_products.values():
            for product in products:
                # Brand distribution
                brand = product.get('brand', 'Unknown')
                stats['brands_distribution'][brand] = stats['brands_distribution'].get(brand, 0) + 1
                
                # Price distribution
                price_str = product.get('price', '0€')
                try:
                    price = float(re.search(r'(\d+[,.]?\d*)', price_str.replace(',', '.')).group(1))
                    if price < 50:
                        stats['price_distribution']['under_50'] += 1
                    elif price < 100:
                        stats['price_distribution']['50_100'] += 1
                    elif price < 200:
                        stats['price_distribution']['100_200'] += 1
                    else:
                        stats['price_distribution']['over_200'] += 1
                except:
                    pass
        
        # Hierarchical summary
        main_cats = stats['products_by_level'].get('main_categories', {})
        sub_cats = stats['products_by_level'].get('subcategories', {})
        
        stats['hierarchical_summary'] = {
            'main_categories': {
                'processed': main_cats.get('categories', 0),
                'products': main_cats.get('total_products', 0),
                'expected': main_cats.get('target_total', 0),
                'completion_rate': round((main_cats.get('total_products', 0) / main_cats.get('target_total', 1)) * 100, 1) if main_cats.get('target_total', 0) > 0 else 0
            },
            'subcategories': {
                'processed': sub_cats.get('categories', 0),
                'products': sub_cats.get('total_products', 0),
                'expected': sub_cats.get('target_total', 0),
                'completion_rate': round((sub_cats.get('total_products', 0) / sub_cats.get('target_total', 1)) * 100, 1) if sub_cats.get('target_total', 0) > 0 else 0
            }
        }
        
        return stats
    
    def create_product_preview_html(self, product, category_name):
        """Create an HTML preview of the product"""
        try:
            html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Product Preview - {product.get('title', 'Product')}</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .product-container {{
            background: white;
            border-radius: 8px;
            padding: 30px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .header {{
            background: #232f3e;
            color: white;
            padding: 20px;
            margin: -30px -30px 30px -30px;
            border-radius: 8px 8px 0 0;
        }}
        .category-badge {{
            background: #ff9900;
            color: black;
            padding: 5px 10px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: bold;
        }}
        .product-title {{
            font-size: 24px;
            font-weight: bold;
            margin: 20px 0;
            color: #0066cc;
        }}
        .product-meta {{
            display: flex;
            gap: 30px;
            margin: 20px 0;
        }}
        .meta-item {{
            text-align: center;
        }}
        .meta-label {{
            font-size: 12px;
            color: #666;
            text-transform: uppercase;
        }}
        .meta-value {{
            font-size: 18px;
            font-weight: bold;
            color: #333;
        }}
        .price {{
            color: #B12704;
            font-size: 24px;
        }}
        .rating {{
            color: #ff9900;
        }}
        .images-section {{
            margin: 30px 0;
        }}
        .images-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }}
        .image-item {{
            text-align: center;
        }}
        .image-item img {{
            max-width: 100%;
            height: 200px;
            object-fit: contain;
            border: 1px solid #ddd;
            border-radius: 4px;
            padding: 10px;
            background: white;
        }}
        .description-section {{
            margin: 30px 0;
        }}
        .features-list {{
            list-style: none;
            padding: 0;
        }}
        .features-list li {{
            padding: 8px 0;
            border-bottom: 1px solid #eee;
        }}
        .features-list li:before {{
            content: "✓";
            color: #00a652;
            font-weight: bold;
            margin-right: 10px;
        }}
        .affiliate-section {{
            background: #e7f3ff;
            border: 2px solid #0066cc;
            border-radius: 8px;
            padding: 20px;
            margin: 30px 0;
            text-align: center;
        }}
        .affiliate-button {{
            background: #ff9900;
            color: white;
            padding: 15px 30px;
            border: none;
            border-radius: 4px;
            font-size: 16px;
            font-weight: bold;
            text-decoration: none;
            display: inline-block;
            margin: 10px;
        }}
        .affiliate-button:hover {{
            background: #e68900;
        }}
        .tech-details {{
            background: #f8f8f8;
            border-radius: 4px;
            padding: 15px;
            margin: 20px 0;
        }}
        .asin {{
            font-family: monospace;
            background: #f0f0f0;
            padding: 2px 6px;
            border-radius: 3px;
        }}
    </style>
</head>
<body>
    <div class="product-container">
        <div class="header">
            <div class="category-badge">{category_name}</div>
            <h1>Product Preview - Amazon {self.config['name']}</h1>
            <p>Scraped from {self.config.get('amazon_domain', 'amazon.es')} with affiliate tag: {self.config['affiliate_tag']}</p>
        </div>

        <h2 class="product-title">{product.get('title', 'No title available')}</h2>

        <div class="product-meta">
            <div class="meta-item">
                <div class="meta-label">Price</div>
                <div class="meta-value price">{product.get('price', 'N/A')}€</div>
            </div>
            <div class="meta-item">
                <div class="meta-label">Rating</div>
                <div class="meta-value rating">{product.get('rating', 'N/A')} ⭐</div>
            </div>
            <div class="meta-item">
                <div class="meta-label">Reviews</div>
                <div class="meta-value">{product.get('review_count', 'N/A')}</div>
            </div>
            <div class="meta-item">
                <div class="meta-label">Brand</div>
                <div class="meta-value">{product.get('brand', 'N/A')}</div>
            </div>
            <div class="meta-item">
                <div class="meta-label">ASIN</div>
                <div class="meta-value asin">{product.get('asin', 'N/A')}</div>
            </div>
        </div>
"""

            # Add images section
            images = product.get('images', [])
            if images:
                html_content += f"""
        <div class="images-section">
            <h3>Product Images ({len(images)} images)</h3>
            <div class="images-grid">
"""
                for i, img_url in enumerate(images[:6]):  # Show max 6 images
                    html_content += f"""
                <div class="image-item">
                    <img src="{img_url}" alt="Product Image {i+1}" onerror="this.style.display='none'">
                    <p>Image {i+1}</p>
                </div>
"""
                html_content += """
            </div>
        </div>
"""

            # Add description and features
            description = product.get('description', '')
            features = product.get('features', [])
            
            html_content += f"""
        <div class="description-section">
            <h3>Product Description</h3>
            <p>{description[:500] + '...' if len(description) > 500 else description if description else 'No description available'}</p>
            
            <h3>Key Features</h3>
            <ul class="features-list">
"""
            
            if features:
                for feature in features[:8]:  # Show max 8 features
                    html_content += f"<li>{feature}</li>"
            else:
                html_content += "<li>No features available</li>"
            
            html_content += """
            </ul>
        </div>
"""

            # Add affiliate links section
            html_content += f"""
        <div class="affiliate-section">
            <h3>🛒 Purchase Links</h3>
            <p>These are affiliate links that will earn commission when used:</p>
            <a href="{product.get('affiliate_url', '#')}" class="affiliate-button" target="_blank">
                Buy on Amazon {self.config['name']} 
            </a>
            <a href="{product.get('amazon_url', '#')}" class="affiliate-button" target="_blank" style="background: #666;">
                View Original Product Page
            </a>
        </div>

        <div class="tech-details">
            <h3>Technical Details</h3>
            <p><strong>Country:</strong> {self.config['name']} ({self.market.upper()})</p>
            <p><strong>Currency:</strong> {product.get('currency', 'EUR')}</p>
            <p><strong>Availability:</strong> {product.get('availability', 'Check on Amazon')}</p>
            <p><strong>Shipping:</strong> {product.get('shipping_info', 'Standard shipping available')}</p>
            <p><strong>Scraped:</strong> {product.get('scraped_at', 'N/A')}</p>
        </div>
    </div>
</body>
</html>
"""

            # Save HTML file
            filename = f"product_preview_{product.get('asin', 'unknown')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            return filename
            
        except Exception as e:
            safe_print(f"[ERROR] Could not create HTML preview: {str(e)}")
            return None
    
    def save_product_in_site_format(self, product, category):
        """Save product in the format expected by your Next.js site"""
        try:
            asin = product.get('asin')
            if not asin:
                return None
            
            # Create slug from title
            import re
            title = product.get('title', '')
            slug = re.sub(r'[^a-zA-Z0-9\s-]', '', title.lower())
            slug = re.sub(r'\s+', '-', slug)[:50]  # Limit length
            
            # Generate SEO-optimized description with HTML
            features = product.get('features', [])
            description_html = self.generate_product_description_html(product, features)
            
            # Map to your site's structure
            site_product = {
                "productId": asin,
                "name": product.get('title', ''),
                "slug": slug,
                "description": description_html,
                "shortDescription": product.get('title', ''),
                "price": str(product.get('price', 0)).replace('€', '').strip(),
                "compareAtPrice": int(float(str(product.get('price', 0)).replace('€', '').strip()) * 1.2) if product.get('price') else 0,  # 20% higher for comparison
                "images": product.get('images', [product.get('image_url')] if product.get('image_url') else []),
                "category": category.get('name', ''),
                "tags": [
                    category.get('name', '').lower(),
                    product.get('brand', '').lower(),
                    "producto"
                ],
                "amazonUrl": product.get('affiliate_url', product.get('amazon_url', '')),
                "amazonASIN": asin,
                "affiliateId": self.config.get('affiliate_tag', ''),
                "originalAmazonTitle": product.get('title', ''),
                "amazonPrice": f"{product.get('price', 0)}€",
                "amazonRating": product.get('rating', 0),
                "amazonReviewCount": product.get('review_count', 0),
                "brand": product.get('brand', 'Unknown'),
                "seo": {
                    "title": f"{product.get('title', '')} - {self.config.get('name', 'Store')}",
                    "description": f"Découvrez {product.get('title', '')} sur Amazon. Note {product.get('rating', 'N/A')}/5 avec {product.get('review_count', 0)} avis.",
                    "keywords": [
                        "producto",
                        product.get('brand', '').lower(),
                        category.get('name', '').lower(),
                        "amazon",
                        "oferta"
                    ]
                },
                "specifications": {
                    "availability": product.get('availability', 'In stock'),
                    "shipping": product.get('shipping_info', 'Standard shipping'),
                    "country": self.market.upper(),
                    "currency": product.get('currency', 'EUR')
                },
                "features": features[:10] if features else [],
                "scrapedAt": product.get('scraped_at', datetime.now().isoformat()),
                "lastUpdated": datetime.now().isoformat()
            }
            
            # Save to individual product file, organized by category
            filename = f"{asin.lower()}.json"
            
            # Get category folder path
            category_folder = self.get_category_folder_path(category)
            
            # Fix path - check if we're in scripts directory or root
            if os.path.basename(os.getcwd()) == 'scripts':
                filepath = os.path.join('..', 'data', 'products', category_folder, filename)
            else:
                filepath = os.path.join('data', 'products', category_folder, filename)
            
            # Create products directory and category subfolder if they don't exist
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(site_product, f, indent=2, ensure_ascii=False)
            
            safe_print(f"[SAVE] Product saved: {category_folder}/{filename}")
            return filepath
            
        except Exception as e:
            safe_print(f"[ERROR] Could not save product {product.get('asin', 'unknown')}: {str(e)}")
            return None
    
    def generate_product_description_html(self, product, features):
        """Generate SEO-optimized HTML description in Spanish"""
        title = product.get('title', '')
        price = product.get('price', 0)
        rating = product.get('rating', 0)
        brand = product.get('brand', 'Desconocido')
        
        html = f"""```html
<h1>{title}</h1>

<p>Descubre el {title} - un producto de calidad de la marca {brand}. Disponible en Amazon con entrega rápida.</p>

<ul>
"""
        
        # Add features as bullet points
        if features:
            for feature in features[:5]:  # Max 5 features
                html += f"  <li><strong>{feature[:100]}...</strong></li>\n"
        else:
            html += f"  <li><strong>Producto de calidad superior</strong> de la marca {brand}</li>\n"
            html += f"  <li><strong>Disponible inmediatamente</strong> en Amazon</li>\n"
            html += f"  <li><strong>Entrega rápida</strong> y excelente servicio al cliente</li>\n"
        
        html += f"""</ul>

<p><strong>Ventajas:</strong></p>
<ul>
  <li><strong>Calidad garantizada:</strong> Valoración Amazon de {rating}/5 estrellas</li>
  <li><strong>Precio competitivo:</strong> Solo {price}€</li>
  <li><strong>Entrega rápida:</strong> Disponible con Amazon Prime</li>
</ul>

<p><strong>Precio: {price}€</strong></p>
<p><a href="#">Comprar ahora</a></p>
```"""
        
        return html
    
    def test_single_category(self):
        """Test scraping a single category"""
        if not self.categories:
            safe_print("[ERROR] No categories found!")
            return
        
        safe_print(f"\n[TEST] Available categories ({len(self.categories)} total):")
        
        # Show first 10 categories for selection
        display_count = min(10, len(self.categories))
        for i in range(display_count):
            cat = self.categories[i]
            safe_print(f"  {i+1}. {cat['name']} (ID: {cat['categoryId']})")
        
        if len(self.categories) > 10:
            safe_print(f"  ... and {len(self.categories) - 10} more")
        
        # Let user choose or default to first one
        try:
            choice = input(f"\nEnter number (1-{display_count}) or press Enter for first one: ").strip()
            if choice == "":
                selected_index = 0
            else:
                selected_index = int(choice) - 1
                if selected_index < 0 or selected_index >= display_count:
                    safe_print("[ERROR] Invalid choice, using first category")
                    selected_index = 0
        except ValueError:
            safe_print("[ERROR] Invalid input, using first category")
            selected_index = 0
        
        selected_category = self.categories[selected_index]
        
        safe_print(f"\n[TEST] Testing category: {selected_category['name']}")
        safe_print(f"[TEST] Category ID: {selected_category['categoryId']}")
        safe_print(f"[TEST] Target keywords: {selected_category.get('targetKeywords', [])}")
        
        # Use the first target keyword or the category name
        keywords = selected_category.get('targetKeywords', [selected_category['name']])
        test_keyword = keywords[0] if keywords else selected_category['name']
        
        safe_print(f"[TEST] Using search keyword: '{test_keyword}'")
        safe_print(f"[TEST] Target products: {selected_category.get('recommended_products', 5)}")
        
        # Start scraping
        safe_print("\n[TEST] Starting product search...")
        products = self.search_products(test_keyword, page=1)
        
        if products:
            safe_print(f"\n[SUCCESS] Found {len(products)} products!")
            
            # Get detailed info for first product (for display)
            first_product = products[0]
            safe_print("\n[PRODUCT] Basic product details:")
            safe_print(f"  Title: {first_product.get('title', 'N/A')[:80]}...")
            safe_print(f"  ASIN: {first_product.get('asin', 'N/A')}")
            safe_print(f"  Price: {first_product.get('price', 'N/A')} {first_product.get('currency', '')}")
            safe_print(f"  Brand: {first_product.get('brand', 'N/A')}")
            safe_print(f"  Rating: {first_product.get('rating', 'N/A')}")
            safe_print(f"  Review Count: {first_product.get('review_count', 'N/A')}")
            safe_print(f"  Amazon URL: {first_product.get('amazon_url', 'N/A')[:80]}...")
            safe_print(f"  Affiliate URL: {first_product.get('affiliate_url', 'N/A')[:80]}...")
            
            # Fetch detailed product information for first product (for display)
            safe_print("\n[DETAIL] Fetching detailed product information...")
            detailed_product = self.get_detailed_product_info(first_product)
            
            if detailed_product:
                safe_print("\n[PRODUCT] Detailed product information:")
                safe_print(f"  Full Title: {detailed_product.get('title', 'N/A')}")
                safe_print(f"  Description: {detailed_product.get('description', 'N/A')[:200]}...")
                safe_print(f"  Features: {len(detailed_product.get('features', []))} bullet points")
                if detailed_product.get('features'):
                    for i, feature in enumerate(detailed_product.get('features', [])[:3]):
                        safe_print(f"    • {feature[:100]}...")
                safe_print(f"  Images: {len(detailed_product.get('images', []))} images found")
                if detailed_product.get('images'):
                    for i, img in enumerate(detailed_product.get('images', [])[:5]):
                        safe_print(f"    {i+1}. {img}")
                safe_print(f"  Availability: {detailed_product.get('availability', 'N/A')}")
                safe_print(f"  Shipping: {detailed_product.get('shipping_info', 'N/A')}")
            else:
                safe_print("\n[WARNING] Could not fetch detailed product information")
            
            # Save individual product files in your site's format
            # Get detailed info for ALL products before saving
            products_saved = 0
            for i, product in enumerate(products[:3]):  # Save first 3 products for testing
                safe_print(f"\n[SAVE] Processing product {i+1}/3: {product.get('asin', 'N/A')}")
                
                # Get detailed info for each product
                if i == 0 and detailed_product:
                    # Use already fetched detailed info for first product
                    product.update(detailed_product)
                else:
                    # Fetch detailed info for other products
                    product_detailed = self.get_detailed_product_info(product)
                    if product_detailed:
                        product.update(product_detailed)
                        safe_print(f"[SAVE] Got {len(product_detailed.get('images', []))} images for {product.get('asin', 'N/A')}")
                    else:
                        safe_print(f"[SAVE] WARNING: No detailed info for {product.get('asin', 'N/A')}")
                
                # Save the product
                product_file = self.save_product_in_site_format(product, selected_category)
                if product_file:
                    products_saved += 1
                    safe_print(f"[SAVE] Product saved: {product_file}")
                else:
                    safe_print(f"[SAVE] Failed to save product: {product.get('asin', 'N/A')}")
            
            # Save test results summary
            test_results = {
                'test_category': selected_category,
                'search_keyword': test_keyword,
                'products_found': len(products),
                'products_saved': products_saved,
                'test_date': datetime.now().isoformat(),
                'country': self.market,
                'config': self.config
            }
            
            import json
            output_file = f"test_single_subcategory_{self.market}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(test_results, f, indent=2, ensure_ascii=False)
            
            safe_print(f"[SAVE] Saved {products_saved} individual product files for your site")
            
            safe_print(f"\n[SAVE] Test results saved to: {output_file}")
            safe_print(f"[INFO] You can now view this product data on your Next.js site!")
            safe_print(f"[SUCCESS] Single subcategory test completed successfully!")
            
        else:
            safe_print(f"\n[WARNING] No products found for '{test_keyword}'")
            safe_print("[INFO] This could be due to:")
            safe_print("  - Very specific search terms")
            safe_print("  - Amazon blocking requests")
            safe_print("  - No products matching quality filters")
    
    def print_summary(self):
        """Print comprehensive summary with hierarchical breakdown"""
        stats = self.get_statistics()
        
        safe_print(f"\n[STATS] SCRAPING SUMMARY - HIERARCHICAL STRUCTURE")
        safe_print("=" * 70)
        safe_print(f"Total Products: {stats['total_products']}")
        safe_print(f"Categories Processed: {stats['categories_processed']}")
        safe_print(f"Unique ASINs: {stats['unique_asins']}")
        
        # Hierarchical breakdown
        safe_print(f"\n[STATS] HIERARCHICAL BREAKDOWN:")
        hierarchical = stats['hierarchical_summary']
        
        main_stats = hierarchical['main_categories']
        sub_stats = hierarchical['subcategories']
        
        safe_print(f"  Main Categories:")
        safe_print(f"    Processed: {main_stats['processed']}")
        safe_print(f"    Products: {main_stats['products']} (expected: {main_stats['expected']})")
        safe_print(f"    Completion: {main_stats['completion_rate']}%")
        
        safe_print(f"  Subcategories:")
        safe_print(f"    Processed: {sub_stats['processed']}")
        safe_print(f"    Products: {sub_stats['products']} (expected: {sub_stats['expected']})")
        safe_print(f"    Completion: {sub_stats['completion_rate']}%")
        
        # Products by level
        safe_print(f"\n[STATS] PRODUCTS BY LEVEL:")
        for level_name, data in stats['products_by_level'].items():
            level_display = "Main Categories" if level_name == "main_categories" else "Subcategories"
            safe_print(f"  {level_display}: {data['total_products']} products in {data['categories']} categories")
            safe_print(f"    Average per category: {data['avg_per_category']} (target: {data['expected_per_category']})")
        
        safe_print(f"\n[STATS] TOP BRANDS:")
        top_brands = sorted(stats['brands_distribution'].items(), key=lambda x: x[1], reverse=True)[:10]
        for brand, count in top_brands:
            safe_print(f"  {brand}: {count} products")
        
        safe_print(f"\n[STATS] PRICE DISTRIBUTION:")
        for range_name, count in stats['price_distribution'].items():
            safe_print(f"  {range_name.replace('_', '-')}: {count} products")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Amazon Product Scraper with Multi-Market Support')
    parser.add_argument('--country', '-c', default='es', 
                       choices=['fr', 'de', 'es', 'it', 'nl', 'pl', 'se', 'com'],
                       help='Target country (default: es)')
    parser.add_argument('--test-single', '-t', action='store_true',
                       help='Test mode: scrape products from just one subcategory')
    parser.add_argument('--speed', '-s', default='normal',
                       choices=['normal', 'fast', 'turbo'],
                       help='Speed mode: normal (balanced), fast (faster), turbo (maximum speed)')
    parser.add_argument('--category', '-C',
                       help='Scrape only the category whose name or slug matches this value (case-insensitive)')
    
    args = parser.parse_args()
    
    safe_print("[START] Professional Amazon Product Scraper - OPTIMIZED VERSION")
    safe_print("=" * 60)
    safe_print(f"[MARKET] Target country: {args.country.upper()}")
    
    scraper = AmazonScraper(market=args.country)
    safe_print(f"[SPEED] Mode: BALANCED (Workers: {scraper.max_workers}, Batch: 8, Delays: 1.3-3.5s, Session: {scraper.max_requests_per_session} req)")
    safe_print(f"[PERFORMANCE] Processing categories in parallel with rate limiting for reliability")
    
    if not scraper.categories:
        safe_print("[ERROR] No categories found!")
        exit(1)
    
    safe_print(f"[OK] Loaded {len(scraper.categories)} categories")
    main_cats = len([c for c in scraper.categories if c['level'] == 0])
    sub_cats = len([c for c in scraper.categories if c['level'] == 1])
    safe_print(f"[HIERARCHICAL] Structure: {main_cats} main categories (organizational only - NO products) + {sub_cats} subcategories (12 products each)")
    safe_print(f"[TARGET] Quality filters: DISABLED - scraping all products regardless of rating/price")
    safe_print(f"[INFO] Only subcategories will be scraped - main categories are organizational only")
    
    # Calculate expected totals (only subcategories)
    expected_total = sub_cats * 12  # 12 products per subcategory
    safe_print(f"[TARGET] Expected total products: {expected_total} (from {sub_cats} subcategories only)")
    
    # Handle test single mode
    if args.test_single:
        safe_print("\n[TEST] Single category test mode")
        scraper.test_single_category()
        exit(0)

    # Handle single category scraping
    if args.category:
        search_term = args.category.strip()
        
        # Check if search_term is a numeric ID
        try:
            category_id = int(search_term)
            safe_print(f"\n[INFO] Searching for category by ID: {category_id}")
            target_category = next(
                (cat for cat in scraper.categories if cat.get('categoryId') == category_id),
                None
            )
        except ValueError:
            # Not a number, search by name/slug
            search_term_lower = search_term.lower()
            safe_print(f"\n[INFO] Searching for category matching: '{search_term_lower}'")
            target_category = next(
                (
                    cat for cat in scraper.categories
                    if cat.get('name', '').lower() == search_term_lower
                    or cat.get('categoryNameCanonical', '').lower() == search_term_lower
                    or cat.get('slug', '').lower() == search_term_lower
                ),
                None
            )

        if not target_category:
            safe_print(f"[ERROR] No category found matching '{args.category}'.")
            safe_print("[INFO] Try using:")
            safe_print("  - Category ID (e.g., --category 5)")
            safe_print("  - Exact subcategory name (e.g., --category 'Perceuse Bricolage')")
            safe_print("  - Category slug (e.g., --category 'perceuse-bricolage')")
            safe_print("[INFO] Check data/categories.json for available categories.")
            exit(1)

        safe_print(f"\n[START] Scraping single category: {target_category.get('name')} (ID {target_category.get('categoryId')})")
        products = scraper.scrape_category_products(target_category)
        safe_print(f"\n[SUCCESS] Scraped {len(products)} products for category '{target_category.get('name')}'.")
        safe_print("[INFO] Individual product files were saved to the corresponding category folder.")
        exit(0)
    
    # Automatically run full scraping
    safe_print(f"\n[START] Running FULL scraping ({len(scraper.categories)} categories)...")
    safe_print("[INFO] This will take several hours. Starting automatically...")
    scraper.scrape_all_categories() 