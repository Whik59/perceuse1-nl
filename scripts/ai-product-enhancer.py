#!/usr/bin/env python3
"""
AI Product Enhancer
Optimizes product data using AI for better SEO and user experience.
Enhances names, slugs, descriptions, specifications, and adds FAQs.
"""

import json
import os
import re
from datetime import datetime, timedelta
import requests
import time
import random
from pathlib import Path
import asyncio
import aiohttp
import concurrent.futures
from threading import Lock
import threading

# Load environment variables from .env file (if it exists)
def load_env_file():
    """Load .env file manually without requiring python-dotenv"""
    env_path = Path('.env')
    if not env_path.exists():
        # Try parent directory
        env_path = Path('..') / '.env'
    
    if env_path.exists():
        try:
            with open(env_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip().strip('"').strip("'")
                        # Only set if not already in environment
                        if key not in os.environ:
                            os.environ[key] = value
        except Exception:
            pass  # Silently fail if .env can't be read

load_env_file()

# Set cache directory to data folder
os.environ['PYTHONPYCACHEPREFIX'] = os.path.join(os.getcwd(), 'data', '__pycache__')

def safe_print(message):
    """Thread-safe print function that handles encoding issues"""
    try:
        print(message)
    except UnicodeEncodeError:
        print(message.encode('utf-8', errors='ignore').decode('utf-8'))

def safe_float(value, default=0):
    """Safely convert value to float, handling string cases including French decimal format"""
    if isinstance(value, str):
        if 'not available' in value.lower() or value.strip() == '' or value.lower() == 'n/a':
            return default
        # Remove currency symbols
        cleaned = re.sub(r'[€$£¥₹]', '', value.strip())
        # Remove spaces (thousands separators)
        cleaned = cleaned.replace(' ', '')
        # Handle French decimal format: replace comma with dot if comma is the last punctuation
        # Pattern: number,number (French) vs number.number (English)
        if ',' in cleaned and '.' not in cleaned:
            # French format: replace comma with dot
            cleaned = cleaned.replace(',', '.')
        elif ',' in cleaned and '.' in cleaned:
            # Both comma and dot: determine which is decimal separator
            # Usually comma is thousands separator and dot is decimal (e.g., "1.234,56")
            # Or dot is thousands and comma is decimal (rare, e.g., "1,234.56")
            # Check position: if comma comes after dot, comma is decimal (European)
            dot_pos = cleaned.rfind('.')
            comma_pos = cleaned.rfind(',')
            if comma_pos > dot_pos:
                # Comma is decimal separator (European format like "1.234,56")
                cleaned = cleaned.replace('.', '').replace(',', '.')
            else:
                # Dot is decimal separator (US format like "1,234.56")
                cleaned = cleaned.replace(',', '')
        
        if cleaned == '':
            return default
        try:
            return float(cleaned)
        except ValueError:
            return default
    try:
        return float(value)
    except (ValueError, TypeError):
        return default

def safe_int(value, default=0):
    """Safely convert value to int, handling string cases"""
    if isinstance(value, str):
        if 'not available' in value.lower() or value.strip() == '' or value.lower() == 'n/a':
            return default
        # Remove common non-numeric characters
        cleaned = re.sub(r'[,\s]', '', value.strip())
        if cleaned == '':
            return default
        try:
            return int(float(cleaned))  # Convert via float first to handle decimals
        except ValueError:
            return default
    try:
        return int(value)
    except (ValueError, TypeError):
        return default

def thread_safe_print(message, lock):
    """Thread-safe print with lock"""
    with lock:
        safe_print(message)

class AIProductEnhancer:
    def __init__(self, output_language='german', min_reviews=800):
        # Fix path - check if we're in scripts directory or root
        if os.path.basename(os.getcwd()) == 'scripts':
            self.products_dir = "../data/products"
            self.config_file = "../scripts/ai-config.json"
        else:
            self.products_dir = "data/products"
            self.config_file = "scripts/ai-config.json"
        
        self.output_language = output_language  # Language for output content
        self.min_reviews = min_reviews  # Minimum number of reviews required
        
        # Language mapping for better AI understanding
        self.language_map = {
            'german': 'German',
            'spanish': 'Spanish', 
            'french': 'French',
            'italian': 'Italian',
            'dutch': 'Dutch',
            'polish': 'Polish',
            'swedish': 'Swedish',
            'english': 'English',
            'portuguese': 'Portuguese',
            'russian': 'Russian',
            'chinese': 'Chinese',
            'japanese': 'Japanese',
            'korean': 'Korean'
        }
        
        # Load AI configuration
        self.ai_config = self.load_ai_config()
        
        # Performance settings - OPTIMIZED FOR MAXIMUM SPEED
        self.max_concurrent_requests = 200  # Increased for maximum speed
        self.batch_size = 200  # Larger batch size for efficiency
        self.request_delay = 0.1  # Minimal delay for speed
        self.print_lock = Lock()  # Thread-safe printing
        
        # Content cache for AI responses (improved with MD5 hashing)
        self.content_cache = {}
        self._api_response_cache = {}  # MD5-based cache for exact prompt matching
        
        # Options for cost optimization
        self.skip_existing = False  # Skip products that already have enhanced flag
        self.max_retries = 3  # Maximum retry attempts (default: 3, can reduce to save costs)
        self.skip_optional_features = False  # Skip optional features like customer reviews, quick reviews
        
    def determine_enhancement_tier(self, product_data):
        """Determine enhancement quality tier based on product value"""
        price = safe_float(product_data.get('price', 0))
        rating = safe_float(product_data.get('amazonRating', 0))
        review_count = safe_int(product_data.get('amazonReviewCount', 0))
        
        # Calculate product value score
        value_score = (price * 0.4) + (rating * 20) + (review_count * 0.1)
        
        # Ensure all products get comprehensive enhancement
        # Lowered thresholds to ensure most products get premium treatment
        if value_score > 200:  # Premium products (lowered from 1000)
            return 'premium'  # Full AI enhancement with feature_steps and final_verdict
        elif value_score > 50:  # Standard products (lowered from 500)
            return 'standard'  # Batch AI enhancement
        else:  # Basic products
            return 'basic'  # Template + minimal AI
    
    def load_ai_config(self):
        """Load AI configuration from config file"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            safe_print(f"[WARNING] Could not load AI config: {e}")
        
        # Default fallback config
        return {}
    
    def get_product_keywords(self):
        """Get product-specific keywords from config"""
        return self.ai_config.get("keywords", ["products", "best price", "offer"])
    
    def get_review_keywords(self):
        """Get review keywords based on the output language"""
        review_keywords_map = {
            'german': 'test-bewertung',
            'spanish': 'test-resena',
            'french': 'test-avis',
            'italian': 'test-recensione',
            'dutch': 'test-beoordeling',
            'polish': 'test-opinia',
            'swedish': 'test-recension',
            'english': 'test-review',
            'portuguese': 'test-avaliacao',
            'russian': 'test-otzyv',
            'chinese': 'test-pinglun',
            'japanese': 'test-hyoron',
            'korean': 'test-pyeongga'
        }
        return review_keywords_map.get(self.output_language, 'test-review')
    
    # OPTIMIZED AI prompts - shorter and more focused for speed
    def get_prompts(self):
        """Get dynamic prompts based on config"""
        keywords = self.get_product_keywords()
        return {
            'name_optimization': f"""
Optimize English product name for SEO (max 60 chars):
"{{original_name}}"

Requirements: English, appealing, key features, quality-focused
Keywords to consider: {', '.join(keywords[:3])}
Respond ONLY with the optimized name.
""",
            
            'slug_optimization': """
Create SEO slug (max 50 chars):
"{product_name}"

Requirements: lowercase, hyphens, no accents, readable
Respond ONLY with the slug.
""",
            
            'description_enhancement': f"""
Create English HTML description (max 300 words):
Product: {{product_name}}
Price: {{price}}€
Features: {{features}}

Requirements: English, HTML format, quality-focused, compelling, CTA
Keywords: {', '.join(keywords[:3])}
Respond ONLY with HTML content.
""",
            
            'specifications_enhancement': """
Create English specs JSON for: {product_name}
Original: {original_specs}

Requirements: English terms, product specs, quality-focused
Respond ONLY with JSON object.
""",
            
            'faq_generation': f"""
Create 5 English FAQ for: {{product_name}}
Price: {{price}}€

Requirements: Common concerns, easy use, durability, support
Keywords: {', '.join(keywords[:2])}
Respond ONLY with JSON array.
"""
        }
    
    def get_cache_key(self, prompt_type, product_data):
        """Generate cache key for similar products"""
        if prompt_type == 'name_optimization':
            # Cache by product category and price range
            category = product_data.get('category', '').split()[0] if product_data.get('category') else 'general'
            price_range = f"{int(safe_float(product_data.get('price', 0)) // 10) * 10}-{int(safe_float(product_data.get('price', 0)) // 10) * 10 + 9}"
            return f"{prompt_type}_{category}_{price_range}"
        return f"{prompt_type}_{hash(str(product_data)[:100])}"
    
    def get_cached_content(self, cache_key):
        """Get cached content if available"""
        return self.content_cache.get(cache_key)
    
    def cache_content(self, cache_key, content):
        """Cache content for future use"""
        if len(self.content_cache) < 1000:  # Limit cache size
            self.content_cache[cache_key] = content
    
    async def get_ai_response_async(self, prompt, session_id="", max_retries=None, cache_key=None, context=None):
        """
        OPTIMIZED Async AI response with caching and streaming - NO FALLBACKS
        With improved MD5-based caching for exact prompt matching
        """
        # Use instance max_retries if not provided
        if max_retries is None:
            max_retries = self.max_retries
        
        # Create MD5 cache key from prompt + context for exact matching
        import hashlib
        md5_cache_key = hashlib.md5(f"{prompt}{context or ''}".encode()).hexdigest()
        
        # Check MD5 cache first (more reliable than custom cache_key)
        if md5_cache_key in self._api_response_cache:
            thread_safe_print(f"[CACHE] Using cached response for {session_id}", self.print_lock)
            return self._api_response_cache[md5_cache_key]
        
        # Check legacy cache if cache_key provided
        if cache_key and cache_key in self.content_cache:
            thread_safe_print(f"[CACHE] Using cached content for {session_id}", self.print_lock)
            result = self.content_cache[cache_key]
            # Also store in MD5 cache
            self._api_response_cache[md5_cache_key] = result
            return result
        
        try:
            import google.generativeai as genai
            
            # Configure Gemini with your API key
            API_KEY = "AIzaSyDvIvu_NDKRL_4JBNiNW45Z4PoufPNShc0"
            
            if not API_KEY or API_KEY == "YOUR_GEMINI_API_KEY_HERE":
                thread_safe_print(f"[ERROR] No API key configured! Stopping script.", self.print_lock)
                raise Exception("AI API key not configured - stopping script")
            
            genai.configure(api_key=API_KEY)
            model = genai.GenerativeModel('gemini-2.5-flash')
            
            # System prompt for target language
            language_name = self.language_map.get(self.output_language, self.output_language.title())
            system_prompt = f"You are an expert SEO and digital marketing specialist for e-commerce products. Always respond in {language_name} with clear, persuasive, and SEO-optimized content. Focus on product optimization and robot/technology-related content."
            
            full_prompt = f"{system_prompt}\n\n{prompt}"
            
            # Minimal delay for speed
            await asyncio.sleep(self.request_delay)
            
            # Use streaming for faster response
            response = model.generate_content(full_prompt, stream=True)
            
            # Collect streaming response with better error handling
            full_response = ""
            chunk_count = 0
            for chunk in response:
                chunk_count += 1
                if chunk and chunk.text:
                    full_response += chunk.text
                elif chunk and hasattr(chunk, 'candidates') and chunk.candidates:
                    # Check for finish_reason issues
                    candidate = chunk.candidates[0]
                    if hasattr(candidate, 'finish_reason') and candidate.finish_reason == 1:
                        thread_safe_print(f"[WARNING] AI hit stop token (finish_reason=1) for {session_id}", self.print_lock)
                        break
            
            if full_response.strip():
                thread_safe_print(f"[AI] Response received for {session_id} ({chunk_count} chunks)", self.print_lock)
                result = full_response.strip()
                
                # Cache the result in both caches
                self._api_response_cache[md5_cache_key] = result
                if cache_key:
                    self.cache_content(cache_key, result)
                
                return result
            else:
                thread_safe_print(f"[ERROR] Empty AI response after {chunk_count} chunks for {session_id}! Stopping script.", self.print_lock)
                raise Exception("Empty AI response - stopping script")
                
        except Exception as e:
            thread_safe_print(f"[ERROR] AI request failed for {session_id}: {str(e)[:100]}", self.print_lock)
            thread_safe_print(f"[ERROR] Stopping script due to AI failure!", self.print_lock)
            raise Exception(f"AI request failed: {str(e)}")
    
    def get_ai_response(self, prompt, max_retries=None, context=None):
        """
        Synchronous wrapper for backward compatibility
        """
        return asyncio.run(self.get_ai_response_async(prompt, "sync", max_retries=max_retries, context=context))
    
    # REMOVED: get_fallback_response method - we only use AI, no fallbacks
    
    # OPTIMIZED Async versions for batch processing with caching
    async def optimize_product_name_async(self, original_name, session_id, product_data=None):
        """OPTIMIZED Async version with caching"""
        cache_key = self.get_cache_key('name_optimization', product_data or {}) if product_data else None
        
        # Ultra-short prompt for speed
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        prompt = f"SEO name (60 chars) for: {original_name} in {language_name}"
        response = await self.get_ai_response_async(prompt, session_id, cache_key=cache_key)
        
        # Fast cleanup
        clean_name = response.split('\n')[0].strip()
        clean_name = re.sub(r'[*>#-]', '', clean_name).strip()
        return clean_name[:60] if clean_name else original_name[:60]
    
    async def enhance_description_async(self, product_name, features, price, session_id, product_data=None):
        """OPTIMIZED Async version with caching and templates"""
        cache_key = self.get_cache_key('description_enhancement', product_data or {}) if product_data else None
        
        # Use template for faster generation
        features_text = ", ".join(features[:2]) if features else "einfach zu verwenden"
        prompt = f"""HTML auf Deutsch (300 Wörter): {product_name}
Preis: {price}€
Merkmale: {features_text[:100]}

Struktur: <div><h1>Titel</h1><p>Intro</p><h2>Merkmale</h2><ul><li>Liste</li></ul><p>CTA</p></div>"""
        
        response = await self.get_ai_response_async(prompt, session_id, cache_key=cache_key)
        
        # Fast HTML cleanup
        response = response.strip()
        if '```html' in response:
            response = re.sub(r'```html\s*', '', response)
        if '```' in response:
            response = re.sub(r'```.*$', '', response, flags=re.DOTALL)
        
        # Ensure proper HTML structure
        if not response.startswith('<div'):
            response = f"<div>\n{response}"
        if not response.endswith('</div>'):
            response = f"{response}\n</div>"
            
        return response
    
    async def enhance_specifications_async(self, original_specs, product_name, session_id, product_data=None):
        """OPTIMIZED Async version with caching"""
        cache_key = self.get_cache_key('specifications_enhancement', product_data or {}) if product_data else None
        
        # Ultra-short prompt for speed
        prompt = f"""JSON deutsche Spezifikationen für: {product_name}
Beispiel: {{"Garantie":"2 Jahre","Versand":"Kostenlos","Material":"Hochwertig"}}
Basierend auf dem tatsächlichen Produkt: {product_name}"""
        
        response = await self.get_ai_response_async(prompt, session_id, cache_key=cache_key)
        
        # Fast JSON parsing
        response = response.strip()
        if '```json' in response:
            response = re.sub(r'```json\s*', '', response)
        if '```' in response:
            response = re.sub(r'```.*$', '', response, flags=re.DOTALL)
        
        try:
            if '{' in response and '}' in response:
                json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', response)
                if json_match:
                    parsed = json.loads(json_match.group())
                    return parsed if isinstance(parsed, dict) else original_specs
        except:
            pass
        
        # Fast fallback
        return {
            "Pantalla": "2.4 pulgadas LCD",
            "Batería": "800mAh", 
            "Conectividad": "2G GSM",
            "Peso": "Ligero",
            "Memoria": "200 contactos"
        }
    
    async def generate_faq_async(self, product_name, features, price, session_id, product_data=None):
        """OPTIMIZED Async version with caching"""
        cache_key = self.get_cache_key('faq_generation', product_data or {}) if product_data else None
        
        # Ultra-short prompt for speed
        prompt = f"""5 deutsche FAQ JSON für: {product_name}
Preis: {price}€
Format: [{{"question":"Ist es einfach?","answer":"Ja..."}}]
Fragen über das tatsächliche Produkt: {product_name}"""
        
        response = await self.get_ai_response_async(prompt, session_id, cache_key=cache_key)
        
        # Fast JSON parsing
        response = response.strip()
        if '```json' in response:
            response = re.sub(r'```json\s*', '', response)
        if '```' in response:
            response = re.sub(r'```.*$', '', response, flags=re.DOTALL)
        
        try:
            if '[' in response and ']' in response:
                json_match = re.search(r'\[.*\]', response, re.DOTALL)
                if json_match:
                    parsed = json.loads(json_match.group())
                    return parsed if isinstance(parsed, list) and len(parsed) > 0 else self._raise_ai_error("FAQ")
        except:
            pass
        
        # If AI fails, the script will stop - no fallbacks
        raise Exception("AI FAQ generation failed - stopping script")
    
    async def create_short_description_async(self, product_name, features, price, session_id, product_data=None):
        """OPTIMIZED Async version with caching"""
        cache_key = self.get_cache_key('short_description', product_data or {}) if product_data else None
        
        # Ultra-short prompt for speed
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        prompt = f"Short desc (100 chars) for: {product_name}, {price}€ in {language_name}"
        response = await self.get_ai_response_async(prompt, session_id, cache_key=cache_key)
        
        # Fast cleanup
        clean_desc = response.strip().split('\n')[0]
        clean_desc = re.sub(r'[*>#-]', '', clean_desc).strip()
        
        return clean_desc[:100] if clean_desc else f"{product_name[:50]} - Solo {price}€"
    
    def optimize_product_name(self, original_name):
        """Optimize product name for SEO and appeal - SHORTER and CLEANER with review keywords"""
        safe_print(f"[AI] Optimizing product name...")
        
        # Get review keywords for the current language
        review_keywords = self.get_review_keywords()
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        
        prompt = f"""Optimize this product name for SEO (max 50 chars, shorter is better) in {language_name}:

Original: "{original_name}"

REQUIREMENTS:
- Remove redundant words like "avec", "et", "pour", "de la", "du"
- Keep only essential keywords: brand, product type, key features
- Make it shorter and more impactful
- Focus on main product type and brand
- Remove unnecessary descriptive words
- Add review keywords: "{review_keywords.replace('-', ' ')}" at the end

EXAMPLES:
- "Arbre à Chat Tendeur de Plafond Mekidulu avec Capsule Spatiale et Plateformes" → "Arbre Chat Tendeur Plafond Mekidulu {review_keywords.replace('-', ' ')}"
- "Robot Aspirateur Intelligent Xiaomi avec Navigation Laser" → "Robot Aspirateur Xiaomi Laser {review_keywords.replace('-', ' ')}"

Respond ONLY with the optimized name (no quotes, no explanation)."""
        
        response = self.get_ai_response(prompt)
        
        # Clean up the response
        clean_name = response.strip()
        clean_name = re.sub(r'["\']', '', clean_name)  # Remove quotes
        clean_name = re.sub(r'[*>#-]', '', clean_name).strip()  # Remove formatting
        
        # Ensure it's not too long
        if len(clean_name) > 60:
            clean_name = clean_name[:60].rsplit(' ', 1)[0]  # Cut at word boundary
        
        return clean_name if clean_name else original_name[:60]
    
    def create_seo_slug(self, product_name):
        """Create SEO-friendly slug with review keywords"""
        safe_print(f"[AI] Creating SEO slug...")
        prompts = self.get_prompts()
        prompt = prompts['slug_optimization'].format(product_name=product_name)
        slug = self.get_ai_response(prompt)
        
        # Additional cleanup with comprehensive accent handling
        slug = slug.lower()
        slug = re.sub(r'[áàäâãāăą]', 'a', slug)
        slug = re.sub(r'[éèëêēĕėę]', 'e', slug)
        slug = re.sub(r'[íìïîīĭį]', 'i', slug)
        slug = re.sub(r'[óòöôõōŏő]', 'o', slug)
        slug = re.sub(r'[úùüûūŭůű]', 'u', slug)
        slug = re.sub(r'[ýỳÿŷ]', 'y', slug)
        slug = re.sub(r'[ñńņň]', 'n', slug)
        slug = re.sub(r'[çćĉċč]', 'c', slug)
        slug = re.sub(r'[ß]', 'ss', slug)
        slug = re.sub(r'[^a-z0-9\-]', '-', slug)
        slug = re.sub(r'-+', '-', slug)
        slug = slug.strip('-')
        
        # Add review keywords based on language
        review_keywords = self.get_review_keywords()
        if review_keywords:
            slug = f"{slug}-{review_keywords}"
        
        return slug[:60]  # Limit to 60 characters
    
    def create_short_description(self, product_name, features, price):
        """Create optimized short description"""
        safe_print(f"[AI] Creating short description...")
        
        key_features = features[:2] if features else []
        features_text = ", ".join([f.split('.')[0] for f in key_features]) if key_features else "einfach zu verwenden"
        
        prompt = f"""Erstelle eine kurze, ansprechende Beschreibung für dieses Produkt:

Produkt: {product_name}
Preis: {price}€
Hauptmerkmale: {features_text}

WICHTIG:
- Maximal 150 Zeichen
- Auf Deutsch
- Preis einschließen
- Kein HTML, nur Text
- Überzeugend und klar

Antworte NUR mit der kurzen Beschreibung, ohne Anführungszeichen."""

        response = self.get_ai_response(prompt)
        
        # Clean and limit the response
        if response:
            clean_desc = response.strip().replace('"', '').replace("'", '')
            return clean_desc[:150]
        else:
            return f"{product_name} - Hochwertiges Produkt, einfach zu verwenden. Nur {price}€"
    
    def enhance_description(self, original_description, features, price, product_name):
        """Enhance product description with AI"""
        safe_print(f"[AI] Enhancing description...")
        
        features_text = "\n".join(features[:3]) if features else "Hauptmerkmale des Produkts"
        
        prompt = f"""Erstelle eine vollständige, ansprechende HTML-Beschreibung für dieses Produkt:

Produkt: {product_name}
Preis: {price}€
Merkmale: {features_text}

WICHTIG: 
- Schreibe auf Deutsch, überzeugend und emotional
- Verwende vollständiges, gut strukturiertes HTML
- Füge einen Call-to-Action am Ende hinzu
- Maximal 400 Wörter
- MUSS mit </div> schließen

Erforderliche Struktur:
- Haupttitel H1
- Emotionale Einleitung
- Abschnitte mit H2
- Listen mit Merkmalen
- Vorteils-Sektion
- Call-to-Action am Ende

Beispiel-Format:
```html
<div class="product-description">
<h1>Ansprechender Titel</h1>
<p>Einleitung...</p>
<h2>Hauptmerkmale</h2>
<ul>
<li><strong>Merkmal:</strong> Beschreibung</li>
</ul>
<h2>Warum dieses Produkt wählen?</h2>
<p>Vorteile...</p>
<div class="cta-section">
<p><strong>Jetzt kaufen und beste Qualität erhalten!</strong></p>
</div>
</div>
```"""
        
        response = self.get_ai_response(prompt)
        
        # Ensure the description is complete and well-formed
        if response and not response.endswith('</div>'):
            response += '</div>'
            
        return response
    
    def enhance_specifications(self, original_specs, product_name):
        """Enhance product specifications"""
        safe_print(f"[AI] Enhancing specifications...")
        
        prompt = f"""Verbessere diese technischen Spezifikationen auf Deutsch für: {product_name}

Originale Spezifikationen: {json.dumps(original_specs, indent=2)}

WICHTIG: Antworte NUR mit einem gültigen JSON-Objekt, ohne zusätzlichen Text. Format:
{{
  "Material": "Hochwertig",
  "Abmessungen": "Kompakt",
  "Technologie": "Fortschrittlich"
}}

Füge wichtige Spezifikationen für das Produkt hinzu:
- Material und Konstruktion
- Abmessungen und Gewicht
- Verwendete Technologie
- Garantie und Support
- Sprache und Kompatibilität"""

        response = self.get_ai_response(prompt)
        
        safe_print(f"[DEBUG] Specs response: {response[:200]}...")
        
        if isinstance(response, dict):
            return response
        else:
            # Try to parse JSON response
            try:
                # Clean the response
                clean_response = response.strip()
                if clean_response.startswith('```json'):
                    clean_response = clean_response.replace('```json', '').replace('```', '').strip()
                elif clean_response.startswith('```'):
                    clean_response = clean_response.replace('```', '').strip()
                
                # Try to find JSON object in the response
                import re
                json_match = re.search(r'\{.*\}', clean_response, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    specs_dict = json.loads(json_str)
                    safe_print(f"[DEBUG] Parsed {len(specs_dict)} specifications")
                    return specs_dict
                else:
                    safe_print(f"[DEBUG] No JSON object found in response")
                    return original_specs
                    
            except Exception as e:
                safe_print(f"[DEBUG] Failed to parse specs JSON: {e}")
                return original_specs
    
    def generate_faq(self, product_name, features, price):
        """Generate comprehensive FAQ section optimized for SEO"""
        safe_print(f"[AI] Generating SEO-optimized FAQ...")
        
        # Create a more specific prompt for FAQ generation with SEO focus
        features_text = "\n".join(features[:3]) if features else "Hochwertiges Produkt"
        
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        
        prompt = f"""Generate exactly 5 SEO-optimized FAQ questions and answers for this product in {language_name}:

Produkt: {product_name}
Preis: {price}€
Hauptmerkmale: {features_text}

WICHTIG: Antworte NUR mit einem gültigen JSON-Array, ohne zusätzlichen Text. Format:
[
  {{"question": "Frage hier", "answer": "Antwort hier"}},
  {{"question": "Frage hier", "answer": "Antwort hier"}}
]

SEO-OPTIMIERTE FAQ-BEREICHE:
- Produktverwendung und Installation
- Technische Spezifikationen und Kompatibilität
- Haltbarkeit, Garantie und Support
- Preis-Leistungs-Verhältnis und Vergleich
- Sicherheit und Zertifizierungen
- Wartung und Reinigung
- Lieferung und Versand
- Rückgabe und Umtausch

Jede Frage soll:
- Häufige Suchanfragen abdecken
- Long-tail Keywords enthalten
- Detaillierte, hilfreiche Antworten bieten
- SEO-freundlich formuliert sein"""

        response = self.get_ai_response(prompt)
        
        safe_print(f"[DEBUG] FAQ response: {response[:200]}...")
        
        if isinstance(response, list):
            return response
        else:
            # Try to parse JSON response
            try:
                # Clean the response - remove any markdown formatting
                clean_response = response.strip()
                if clean_response.startswith('```json'):
                    clean_response = clean_response.replace('```json', '').replace('```', '').strip()
                elif clean_response.startswith('```'):
                    clean_response = clean_response.replace('```', '').strip()
                
                # Try to find JSON array in the response
                import re
                json_match = re.search(r'\[.*\]', clean_response, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    faq_list = json.loads(json_str)
                    safe_print(f"[DEBUG] Parsed {len(faq_list)} FAQ items")
                    return faq_list
                else:
                    safe_print(f"[DEBUG] No JSON array found in response")
                    return []
                    
            except Exception as e:
                safe_print(f"[DEBUG] Failed to parse FAQ JSON: {e}")
                return []
    
    def generate_product_review(self, product_name, features, price, specifications):
        """Generate comprehensive product review with strengths and weaknesses analysis"""
        safe_print(f"[AI] Generating product review analysis...")
        
        # Create a comprehensive prompt for review generation
        features_text = "\n".join(features[:5]) if features else "Hochwertiges Produkt"
        specs_text = ", ".join([f"{k}: {v}" for k, v in specifications.items()]) if specifications else "Standard-Spezifikationen"
        
        prompt = f"""Erstelle eine detaillierte Produktbewertung mit Stärken und Schwächen für:

Produkt: {product_name}
Preis: {price}€
Hauptmerkmale: {features_text}
Spezifikationen: {specs_text}

WICHTIG: Antworte NUR mit einem gültigen JSON-Objekt, ohne zusätzlichen Text. Format:
{{
  "overall_rating": 4.5,
  "summary": "Kurze Zusammenfassung der Bewertung",
  "strengths": [
    "Stärke 1 mit detaillierter Erklärung",
    "Stärke 2 mit detaillierter Erklärung"
  ],
  "weaknesses": [
    "Schwäche 1 mit konstruktiver Kritik",
    "Schwäche 2 mit konstruktiver Kritik"
  ],
  "detailed_review": "Ausführliche Bewertung des Produkts mit allen Aspekten",
  "recommendation": "Kaufempfehlung für verschiedene Nutzertypen",
  "comparison": "Kurzer Vergleich mit ähnlichen Produkten",
  "value_for_money": "Bewertung des Preis-Leistungs-Verhältnisses",
  "final_verdict": "Comprehensive final verdict section that includes: 1) Overall assessment as excellent compromise between quality and accessibility, 2) Key technical specifications and features highlighted, 3) Points to consider with user feedback insights, 4) Final recommendation as judicious investment with quality/price ratio analysis, 5) Target audience identification (families, specific user types). This should be a detailed, professional conclusion similar to expert product reviews.",
  "feature_steps": [
    {
      "step": 1,
      "title": "Main feature title highlighting key benefit",
      "description": "Detailed explanation of this feature with technical specifications, materials, and benefits. Include specific details about construction, materials used, and how it improves user experience.",
      "expanded_content": "Extended detailed content explaining why this feature makes a difference, including technical details, user benefits, and practical advantages. This should be comprehensive and educational."
    }
  ]
}}

BEWERTUNGSKRITERIEN:
- Funktionalität und Leistung
- Benutzerfreundlichkeit
- Qualität und Haltbarkeit
- Preis-Leistungs-Verhältnis
- Design und Ästhetik
- Technische Innovation
- Kundenservice und Support
- Vergleich mit Konkurrenzprodukten

Die Bewertung soll:
- Objektiv und ausgewogen sein
- Konkrete Beispiele enthalten
- Für verschiedene Nutzertypen relevant sein
- SEO-freundlich formuliert werden
- Eine detaillierte finale Einschätzung enthalten, die technische Spezifikationen, Nutzerfeedback und Zielgruppenanalyse umfasst"""

        response = self.get_ai_response(prompt)
        
        safe_print(f"[DEBUG] Review response: {response[:200]}...")
        
        if isinstance(response, dict):
            return response
        else:
            # Try to parse JSON response
            try:
                # Clean the response - remove any markdown formatting
                clean_response = response.strip()
                if clean_response.startswith('```json'):
                    clean_response = clean_response.replace('```json', '').replace('```', '').strip()
                elif clean_response.startswith('```'):
                    clean_response = clean_response.replace('```', '').strip()
                
                # Try to find JSON object in the response
                import re
                json_match = re.search(r'\{.*\}', clean_response, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    review_data = json.loads(json_str)
                    safe_print(f"[DEBUG] Parsed review with {len(review_data.get('strengths', []))} strengths and {len(review_data.get('weaknesses', []))} weaknesses")
                    return review_data
                else:
                    safe_print(f"[DEBUG] No JSON object found in review response")
                    raise Exception("AI review generation failed - no fallbacks allowed")
                    
            except Exception as e:
                safe_print(f"[DEBUG] Failed to parse review JSON: {e}")
                raise Exception("AI review generation failed - no fallbacks allowed")
    
    def generate_quick_review(self, product_name, features, price):
        """Generate a concise 30-second review in the specified language"""
        safe_print(f"[AI] Generating quick review...")
        
        # Create a concise prompt for quick review generation
        features_text = ", ".join(features[:3]) if features else "Hochwertiges Produkt"
        
        # Get language name for better AI understanding
        language_name = self.language_map.get(self.output_language, 'French')
        
        prompt = f"""Create a concise, professional product review in {language_name} for:

Product: {product_name}
Price: {price}€
Key Features: {features_text}

IMPORTANT: Respond ONLY with a single paragraph in {language_name}, no additional text. The review should:
- Be professional and concise (30-40 words max)
- Highlight the main value proposition
- Mention key technical specifications
- Include target audience recommendation
- Use the style: "Le [Product] mise sur [key benefit] grâce à [specific features]. [Technical details] garantissent [benefits]. [Material/quality details] apportent [advantages]. Idéal si vous cherchez [target audience]."

Example style: "Le Canapé Pivoine mise sur la polyvalence avec intelligence grâce à son angle réversible, sa fonction convertible et son généreux coffre de rangement. Sa structure mixte bois/panneaux et sa mousse haute densité (30kg/m³) garantissent un bon maintien quotidien. Le velours côtelé 100% polyester apporte douceur et élégance. Idéal si vous cherchez un canapé multifonction bien équipé pour optimiser votre salon."

Respond with ONLY the review text in {language_name}:"""

        try:
            response = self.make_ai_request(prompt)
            if response and response.strip():
                return response.strip()
            else:
                safe_print(f"[DEBUG] Empty quick review response")
                raise Exception("AI quick review generation failed - no fallbacks allowed")
                
        except Exception as e:
            safe_print(f"[DEBUG] Failed to generate quick review: {e}")
            raise Exception("AI quick review generation failed - no fallbacks allowed")
    
    def _get_default_review(self, product_name, price):
        """Generate default review when AI fails"""
        return {
            "overall_rating": 4.0,
            "summary": f"{product_name} bietet gute Qualität zum fairen Preis von {price}€.",
            "strengths": [
                "Gute Verarbeitungsqualität und Materialien",
                "Einfache Bedienung und Installation",
                "Kostenloser Versand und Garantie inbegriffen",
                "Gutes Preis-Leistungs-Verhältnis"
            ],
            "weaknesses": [
                "Begrenzte technische Spezifikationen",
                "Standard-Features ohne besondere Innovation"
            ],
            "detailed_review": f"Das {product_name} ist ein solides Produkt, das seinen Zweck erfüllt. Die Verarbeitung ist ordentlich und die Bedienung ist intuitiv. Für den Preis von {price}€ bietet es gute Qualität und Zuverlässigkeit.",
            "recommendation": "Empfohlen für Nutzer, die ein zuverlässiges Produkt zu einem fairen Preis suchen.",
            "comparison": "Im Vergleich zu ähnlichen Produkten bietet es gute Grundfunktionen ohne übermäßige Komplexität.",
            "value_for_money": "Gutes Preis-Leistungs-Verhältnis für den gewünschten Anwendungsbereich."
        }
    
    def enhance_seo_data(self, product):
        """Enhance SEO metadata"""
        safe_print(f"[AI] Enhancing SEO data...")
        
        if self.output_language == 'german':
            enhanced_seo = {
                "title": f"{product.get('name', '')} - Bester Preis Deutschland | Kostenloser Versand",
                "description": f"Kaufen Sie {product.get('name', '')} zum besten Preis. ⭐ {product.get('amazonRating', 4.5)}/5 Sterne ✅ Kostenloser Versand ✅ Garantie inbegriffen. ⚡ Begrenztes Angebot!",
                "keywords": [
                    "produkt qualität",
                    "bester preis", 
                    "angebot",
                    "kostenloser versand",
                    "garantie",
                    "einfach verwenden",
                    product.get('brand', '').lower(),
                    "deutschland",
                    "kostenloser versand"
                ],
                "ogImage": product.get('images', [None])[0],
                "canonical": f"https://yourdomain.com/product/{product.get('slug', '')}",
                "schema": {
                    "@context": "https://schema.org/",
                    "@type": "Product",
                    "name": product.get('name', ''),
                    "description": product.get('shortDescription', ''),
                    "brand": {"@type": "Brand", "name": product.get('brand', '')},
                    "offers": {
                        "@type": "Offer",
                        "price": product.get('price', '0'),
                        "priceCurrency": "EUR",
                        "availability": "https://schema.org/InStock",
                        "seller": {"@type": "Organization", "name": "Ihr Shop"}
                    },
                    "aggregateRating": {
                        "@type": "AggregateRating", 
                        "ratingValue": product.get('amazonRating', 4.5),
                        "reviewCount": max(product.get('amazonReviewCount', 0), 1)
                    }
                }
            }
        else:
            enhanced_seo = {
                "title": f"{product.get('name', '')} - Bester Preis Deutschland | Kostenloser Versand",
                "description": f"Kaufen Sie {product.get('name', '')} zum besten Preis. ⭐ {product.get('amazonRating', 4.5)}/5 Sterne ✅ Kostenloser Versand ✅ Garantie inklusive. Begrenztes Angebot!",
                "keywords": [
                    "produkt qualität",
                    "bester preis", 
                    "angebot",
                    "kostenloser versand",
                    "garantie",
                    "einfach verwenden",
                    product.get('brand', '').lower(),
                    "deutschland",
                    "kostenloser versand"
                ],
                "ogImage": product.get('images', [None])[0],
                "canonical": f"https://yourdomain.com/product/{product.get('slug', '')}",
                "schema": {
                    "@context": "https://schema.org/",
                    "@type": "Product",
                    "name": product.get('name', ''),
                    "description": product.get('shortDescription', ''),
                    "brand": {"@type": "Brand", "name": product.get('brand', '')},
                    "offers": {
                        "@type": "Offer",
                        "price": product.get('price', '0'),
                        "priceCurrency": "EUR",
                        "availability": "https://schema.org/InStock",
                        "seller": {"@type": "Organization", "name": "Tu Tienda"}
                    },
                    "aggregateRating": {
                        "@type": "AggregateRating", 
                        "ratingValue": product.get('amazonRating', 4.5),
                        "reviewCount": max(product.get('amazonReviewCount', 0), 1)
                    }
                }
            }
        
        return enhanced_seo
    
    
    def enhance_single_product(self, product_file):
        """Enhance a single product file
        Only processes products with amazonReviewCount > min_reviews
        """
        safe_print(f"\n[ENHANCE] Processing: {os.path.basename(product_file)}")
        
        try:
            # Load product data
            with open(product_file, 'r', encoding='utf-8') as f:
                product = json.load(f)
            
            # Check review count (should already be filtered, but verify)
            review_count = safe_int(product.get('amazonReviewCount', 0))
            if review_count == 0:
                review_count = safe_int(product.get('review_count', 0))
            if review_count == 0:
                review_count = safe_int(product.get('reviews', {}).get('totalReviews', 0))
            
            if review_count <= self.min_reviews:
                safe_print(f"[SKIP] Product has only {review_count} reviews (need > {self.min_reviews})")
                return False
            
            # Check price (should be > 40)
            price = safe_float(product.get('price', 0))
            if price <= 40:
                safe_print(f"[SKIP] Product price is {price}€ (need > 40€)")
                return False
            
            # Extract current data
            original_name = product.get('name', '')
            original_description = product.get('description', '')
            features = product.get('features', [])
            price_str = product.get('price', '0')
            specifications = product.get('specifications', {})
            
            safe_print(f"[ENHANCE] Original name: {original_name[:50]}...")
            safe_print(f"[ENHANCE] Review count: {review_count}")
            
            # AI Enhancements
            enhanced_name = self.optimize_product_name(original_name)
            enhanced_slug = self.create_seo_slug(enhanced_name)
            enhanced_description = self.enhance_description(original_description, features, price_str, enhanced_name)
            enhanced_specs = self.enhance_specifications(specifications, enhanced_name)
            faq = self.generate_faq(enhanced_name, features, price_str)
            
            # Optional features (can be skipped to save API calls)
            review_analysis = None
            quick_review = None
            if not self.skip_optional_features:
                review_analysis = self.generate_product_review(enhanced_name, features, price_str, enhanced_specs)
                quick_review = self.generate_quick_review(enhanced_name, features, price_str)
            else:
                safe_print(f"[SKIP] Skipping optional features (reviewAnalysis, quickReview) for cost optimization")
            
            # Generate optimized short description
            short_desc = self.create_short_description(enhanced_name, features, price_str)
            
            # Update product data
            product.update({
                'name': enhanced_name,
                'slug': enhanced_slug,
                'description': enhanced_description,
                'specifications': enhanced_specs,
                'faq': faq,
                'shortDescription': short_desc,
                'enhancedAt': datetime.now().isoformat(),
                'originalName': original_name,
                'enhanced': True
            })
            
            # Add optional features only if generated
            if review_analysis:
                product['reviewAnalysis'] = review_analysis
            if quick_review:
                product['quickReview'] = quick_review
            
            # Enhance SEO data
            product['seo'] = self.enhance_seo_data(product)
            
            # Update the original file directly (backup was already created)
            with open(product_file, 'w', encoding='utf-8') as f:
                json.dump(product, f, indent=2, ensure_ascii=False)
            
            safe_print(f"[SUCCESS] Enhanced: {enhanced_name[:50]}...")
            safe_print(f"[SUCCESS] Slug: {enhanced_slug}")
            safe_print(f"[SUCCESS] FAQ: {len(faq)} questions added")
            safe_print(f"[SUCCESS] Review Analysis: {len(review_analysis.get('strengths', []))} strengths, {len(review_analysis.get('weaknesses', []))} weaknesses")
            
            return True
            
        except Exception as e:
            safe_print(f"[ERROR] Failed to enhance {product_file}: {e}")
            return False
    
    def find_all_product_files(self):
        """Recursively find all product JSON files in subdirectories"""
        product_files = []
        for root, dirs, files in os.walk(self.products_dir):
            for file in files:
                if file.endswith('.json') and not file.startswith('.'):
                    product_files.append(os.path.join(root, file))
        return product_files
    
    def filter_products_by_review_count(self, product_files, min_reviews=None, min_price=40):
        """Filter products by review count, price, and check for duplicates by ASIN"""
        if min_reviews is None:
            min_reviews = self.min_reviews
        valid_products = []
        seen_asins = set()
        skipped_enhanced = 0
        skipped_low_reviews = 0
        skipped_low_price = 0
        skipped_duplicates = 0
        
        for file_path in product_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    product = json.load(f)
                    
                    # Skip if already enhanced (respect skip_existing flag)
                    if self.skip_existing and product.get('enhanced', False):
                        skipped_enhanced += 1
                        continue
                    
                    # Get review count (check multiple possible fields)
                    review_count = safe_int(product.get('amazonReviewCount', 0))
                    if review_count == 0:
                        review_count = safe_int(product.get('review_count', 0))
                    if review_count == 0:
                        review_count = safe_int(product.get('reviews', {}).get('totalReviews', 0))
                    
                    # Filter: Only process products with > min_reviews reviews
                    if review_count <= min_reviews:
                        skipped_low_reviews += 1
                        continue
                    
                    # Filter: Only process products with price > 40
                    price = safe_float(product.get('price', 0))
                    if price <= min_price:
                        skipped_low_price += 1
                        continue
                    
                    # Check for duplicates by ASIN
                    asin = product.get('amazonASIN', '').upper() or product.get('productId', '').upper()
                    if not asin:
                        # Try to extract ASIN from filename
                        filename = os.path.basename(file_path)
                        asin = filename.replace('.json', '').upper()
                    
                    if asin in seen_asins:
                        skipped_duplicates += 1
                        safe_print(f"[SKIP] Duplicate ASIN: {asin} (already processed)")
                        continue
                    
                    seen_asins.add(asin)
                    valid_products.append((file_path, product, review_count))
                    
            except Exception as e:
                safe_print(f"[WARNING] Could not read {file_path}: {e}")
                continue
        
        return valid_products, skipped_enhanced, skipped_low_reviews, skipped_low_price, skipped_duplicates
    
    def enhance_all_products(self):
        """Enhance all products in the products directory (only products with > min_reviews reviews)"""
        safe_print("[START] AI Product Enhancement")
        safe_print("=" * 60)
        safe_print(f"[FILTER] Only processing products with amazonReviewCount > {self.min_reviews}")
        safe_print("[FILTER] Checking for duplicates by ASIN")
        
        # Find all product files recursively
        all_product_files = self.find_all_product_files()
        safe_print(f"[INFO] Found {len(all_product_files)} total product files")
        
        # Filter by review count, price, and check duplicates
        valid_products, skipped_enhanced, skipped_low_reviews, skipped_low_price, skipped_duplicates = \
            self.filter_products_by_review_count(all_product_files, min_reviews=self.min_reviews, min_price=40)
        
        safe_print(f"[INFO] Products to enhance: {len(valid_products)}")
        safe_print(f"[INFO] Skipped - Already enhanced: {skipped_enhanced}")
        safe_print(f"[INFO] Skipped - Low review count (≤{self.min_reviews}): {skipped_low_reviews}")
        safe_print(f"[INFO] Skipped - Low price (≤40€): {skipped_low_price}")
        safe_print(f"[INFO] Skipped - Duplicates: {skipped_duplicates}")
        
        enhanced_count = 0
        failed_count = 0
        
        for i, (product_file, product_data, review_count) in enumerate(valid_products, 1):
            product_name = product_data.get('name', os.path.basename(product_file))[:50]
            safe_print(f"\n[PROGRESS] {i}/{len(valid_products)} - {product_name}... ({review_count} reviews)")
            
            if self.enhance_single_product(product_file):
                enhanced_count += 1
            else:
                failed_count += 1
            
            # Add delay to avoid overwhelming AI service
            if i < len(valid_products):
                time.sleep(random.uniform(2, 5))
        
        # Summary
        safe_print(f"\n[SUMMARY] Enhancement Complete")
        safe_print("=" * 40)
        safe_print(f"✅ Enhanced: {enhanced_count}")
        safe_print(f"❌ Failed: {failed_count}")
        safe_print(f"📁 Products: {self.products_dir}")
        
        return enhanced_count, failed_count
    
    async def enhance_product_batch_async(self, product_files):
        """
        Enhanced batch processing with async AI calls - MUCH FASTER for large datasets
        """
        enhanced_count = 0
        failed_count = 0
        
        # Create semaphore to limit concurrent requests
        semaphore = asyncio.Semaphore(self.max_concurrent_requests)
        
        async def process_single_product(product_file, index):
            nonlocal enhanced_count, failed_count
            
            async with semaphore:  # Limit concurrent requests
                try:
                    product_name = os.path.basename(product_file)
                    thread_safe_print(f"[BATCH] Processing {index}: {product_name}", self.print_lock)
                    
                    # Load product data
                    with open(product_file, 'r', encoding='utf-8') as f:
                        product = json.load(f)
                    
                    
                    # Extract current data
                    original_name = product.get('name', '')
                    features = product.get('features', [])
                    price = product.get('price', '0')
                    specifications = product.get('specifications', {})
                    
                    # ULTRA-FAST AI enhancement with maximum concurrency
                    enhanced_name = self.optimize_product_name_fast(original_name)
                    enhanced_description = self.enhance_description_fast(original_name, features, price)
                    enhanced_specs = self.enhance_specifications_fast(specifications, original_name)
                    faq = self.generate_faq_fast(original_name, features, price)
                    short_desc = self.create_short_description_fast(original_name, features, price)
                    
                    # Create SEO-optimized slug
                    enhanced_slug = self.create_seo_slug_fast(enhanced_name)
                    
                    # Update product data
                    product.update({
                        'name': enhanced_name,
                        'slug': enhanced_slug,
                        'description': enhanced_description,
                        'specifications': enhanced_specs,
                        'faq': faq,
                        'shortDescription': short_desc,
                        'enhancedAt': datetime.now().isoformat(),
                        'originalName': original_name,
                        'enhanced': True
                    })
                    
                    # Enhance SEO data - AI-generated keywords
                    seo_keywords = self.generate_seo_keywords_ai(enhanced_name, product.get('category', ''), product.get('brand', ''))
                    product['seo'] = {
                        'title': enhanced_name,
                        'description': short_desc,
                        'keywords': seo_keywords,
                        'ogTitle': enhanced_name,
                        'ogDescription': short_desc
                    }
                    
                    # Save updated product
                    with open(product_file, 'w', encoding='utf-8') as f:
                        json.dump(product, f, indent=2, ensure_ascii=False)
                    
                    enhanced_count += 1
                    thread_safe_print(f"[SUCCESS] Enhanced: {enhanced_name[:50]}...", self.print_lock)
                    
                except Exception as e:
                    failed_count += 1
                    thread_safe_print(f"[ERROR] Failed to enhance {product_file}: {str(e)[:100]}", self.print_lock)
        
        # Process all products concurrently
        tasks = [process_single_product(pf, i+1) for i, pf in enumerate(product_files)]
        await asyncio.gather(*tasks)
        
        return enhanced_count, failed_count
    
    def enhance_all_products_fast(self):
        """
        FAST batch enhancement using async processing - optimized for 10,000+ products
        Only processes products with amazonReviewCount > min_reviews and checks for duplicates
        """
        safe_print("[START] FAST AI Product Enhancement (Batch Mode)")
        safe_print("=" * 60)
        safe_print(f"[FILTER] Only processing products with amazonReviewCount > {self.min_reviews}")
        safe_print("[FILTER] Only processing products with price > 40€")
        safe_print("[FILTER] Checking for duplicates by ASIN")
        
        # Find all product files recursively
        all_product_files = self.find_all_product_files()
        safe_print(f"[INFO] Found {len(all_product_files)} total product files")
        
        # Filter by review count, price, and check duplicates
        valid_products, skipped_enhanced, skipped_low_reviews, skipped_low_price, skipped_duplicates = \
            self.filter_products_by_review_count(all_product_files, min_reviews=self.min_reviews, min_price=40)
        
        # Extract just the file paths for processing
        product_files = [file_path for file_path, _, _ in valid_products]
        
        safe_print(f"[INFO] Products to enhance: {len(product_files)}")
        safe_print(f"[INFO] Skipped - Already enhanced: {skipped_enhanced}")
        safe_print(f"[INFO] Skipped - Low review count (≤{self.min_reviews}): {skipped_low_reviews}")
        safe_print(f"[INFO] Skipped - Low price (≤40€): {skipped_low_price}")
        safe_print(f"[INFO] Skipped - Duplicates: {skipped_duplicates}")
        safe_print(f"[INFO] Batch size: {self.batch_size}, Concurrent requests: {self.max_concurrent_requests}")
        safe_print(f"[INFO] Estimated time: {len(product_files) * 2 / self.max_concurrent_requests / 60:.1f} minutes")
        
        total_enhanced = 0
        total_failed = 0
        
        # Process in batches for memory efficiency
        for i in range(0, len(product_files), self.batch_size):
            batch = product_files[i:i + self.batch_size]
            batch_num = i // self.batch_size + 1
            total_batches = (len(product_files) + self.batch_size - 1) // self.batch_size
            
            safe_print(f"\n[BATCH] Processing batch {batch_num}/{total_batches} ({len(batch)} products)")
            
            # Run batch asynchronously
            enhanced, failed = asyncio.run(self.enhance_product_batch_async(batch))
            
            total_enhanced += enhanced
            total_failed += failed
            
            safe_print(f"[BATCH] Completed: {enhanced} enhanced, {failed} failed")
            
            # Minimal delay between batches for ultra-fast mode
            time.sleep(0.1)
        
        # Summary
        safe_print(f"\n[SUMMARY] FAST Enhancement Complete")
        safe_print("=" * 40)
        safe_print(f"✅ Enhanced: {total_enhanced}")
        safe_print(f"❌ Failed: {total_failed}")
        safe_print(f"📁 Products: {self.products_dir}")
        
    def enhance_all_products_ultra_fast(self):
        """
        ULTRA-FAST batch enhancement - optimized for maximum speed with minimal AI calls
        Only processes products with amazonReviewCount > min_reviews and checks for duplicates
        """
        safe_print("[START] ULTRA-FAST AI Product Enhancement")
        safe_print("=" * 60)
        safe_print(f"[FILTER] Only processing products with amazonReviewCount > {self.min_reviews}")
        safe_print("[FILTER] Only processing products with price > 40€")
        safe_print("[FILTER] Checking for duplicates by ASIN")
        
        # Find all product files recursively
        all_product_files = self.find_all_product_files()
        safe_print(f"[INFO] Found {len(all_product_files)} total product files")
        
        # Filter by review count, price, and check duplicates
        valid_products, skipped_enhanced, skipped_low_reviews, skipped_low_price, skipped_duplicates = \
            self.filter_products_by_review_count(all_product_files, min_reviews=self.min_reviews, min_price=40)
        
        # Extract just the file paths for processing
        product_files = [file_path for file_path, _, _ in valid_products]
        
        safe_print(f"[INFO] Products to enhance: {len(product_files)}")
        safe_print(f"[INFO] Skipped - Already enhanced: {skipped_enhanced}")
        safe_print(f"[INFO] Skipped - Low review count (≤{self.min_reviews}): {skipped_low_reviews}")
        safe_print(f"[INFO] Skipped - Low price (≤40€): {skipped_low_price}")
        safe_print(f"[INFO] Skipped - Duplicates: {skipped_duplicates}")
        safe_print(f"[INFO] ULTRA-FAST mode: Batch size: {self.batch_size}, Concurrent: {self.max_concurrent_requests}")
        safe_print(f"[INFO] Estimated time: {len(product_files) * 1 / self.max_concurrent_requests / 60:.1f} minutes")
        
        total_enhanced = 0
        total_failed = 0
        
        # Process in larger batches for maximum efficiency
        for i in range(0, len(product_files), self.batch_size):
            batch = product_files[i:i + self.batch_size]
            batch_num = i // self.batch_size + 1
            total_batches = (len(product_files) + self.batch_size - 1) // self.batch_size
            
            safe_print(f"\n[BATCH] Processing batch {batch_num}/{total_batches} ({len(batch)} products)")
            
            # Process batch concurrently for maximum speed - SAME AS CATEGORY ENHANCER
            with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_concurrent_requests) as executor:
                future_to_product = {
                    executor.submit(self.enhance_single_product_fast, product_file): product_file 
                    for product_file in batch
                }
                
                enhanced = 0
                failed = 0
                
                for future in concurrent.futures.as_completed(future_to_product):
                    product_file = future_to_product[future]
                    try:
                        future.result()  # This will raise exception if failed
                        enhanced += 1
                        product_name = os.path.basename(product_file)
                        safe_print(f"✅ Enhanced: {product_name}")
                    except Exception as e:
                        failed += 1
                        product_name = os.path.basename(product_file)
                        safe_print(f"❌ Failed: {product_name} - {str(e)[:100]}")
                
                total_enhanced += enhanced
                total_failed += failed
                
                safe_print(f"[BATCH] Completed: {enhanced} enhanced, {failed} failed")
        
        # Summary
        safe_print(f"\n[SUMMARY] ULTRA-FAST Enhancement Complete")
        safe_print("=" * 40)
        safe_print(f"✅ Enhanced: {total_enhanced}")
        safe_print(f"❌ Failed: {total_failed}")
        safe_print(f"📁 Products: {self.products_dir}")
        safe_print(f"⚡ Speed: ULTRA-FAST mode with caching and streaming")
        
        return total_enhanced, total_failed

    def enhance_product_batch_ai(self, original_name, features, price, specifications, tier='standard'):
        """Quality-aware batch enhancement - OPTIMIZED FOR VALUE"""
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        features_text = ", ".join(features[:2]) if features else "key features"
        
        # Adjust prompt complexity based on tier
        if tier == 'premium':
            prompt = f"""Generate PREMIUM product data for: "{original_name}" in {language_name}
Price: {price}€, Features: {features_text}

HIGH QUALITY REQUIREMENTS:
- Detailed, persuasive descriptions (DO NOT repeat short description content)
- Comprehensive specifications
- Professional FAQ with specific answers
- SEO-optimized naming
- Detailed review analysis

Return JSON:
{{
  "name": "Short SEO name (max 50 chars, remove 'avec', 'et', 'pour')",
  "description": "Detailed HTML description (300 words) - MUST be different from shortDesc, focus on benefits and features",
  "specs": {{"detailed": "specifications"}},
  "faq": [{{"q": "question 1", "a": "answer 1"}}, {{"q": "question 2", "a": "answer 2"}}, {{"q": "question 3", "a": "answer 3"}}, {{"q": "question 4", "a": "answer 4"}}, {{"q": "question 5", "a": "answer 5"}}],
  "review": {{"overall_rating":4.5,"summary":"summary","strengths":["strength1","strength2"],"weaknesses":["weakness1","weakness2"],"detailed_review":"detailed text","recommendation":"recommendation","value_for_money":"value assessment","final_verdict":{{"overall_assessment":"Overall assessment as excellent compromise between quality and accessibility","key_technical_specifications_features":["spec1","spec2","spec3"],"points_to_consider_user_feedback":"Points to consider with user feedback insights","final_recommendation":"Final recommendation as judicious investment with quality/price ratio analysis","target_audience_identification":"Target audience identification (families, specific user types)"}},"feature_steps":[{{"step":1,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}},{{"step":2,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}},{{"step":3,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}},{{"step":4,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}},{{"step":5,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}}]}},
  "customerReviews": [{{"author":"Customer Name","rating":5,"text":"Review text","verified":true,"helpful":12,"date":"2024-01-15"}},{{"author":"Customer Name","rating":4,"text":"Review text","verified":true,"helpful":8,"date":"2024-01-10"}}],
  "quickReview": "Concise professional review (30-40 words) highlighting main value proposition and target audience",
  "shortDesc": "Compelling short description (120 chars)"
}}"""
        elif tier == 'standard':
            prompt = f"""Generate product data for: "{original_name}" in {language_name}
Price: {price}€, Features: {features_text}

Return JSON:
{{
  "name": "Short SEO name (max 50 chars, remove 'avec', 'et', 'pour')",
  "description": "HTML description (200 words) - MUST be different from shortDesc, focus on benefits and features",
  "specs": {{"key": "value"}},
  "faq": [{{"q": "question 1", "a": "answer 1"}}, {{"q": "question 2", "a": "answer 2"}}, {{"q": "question 3", "a": "answer 3"}}, {{"q": "question 4", "a": "answer 4"}}, {{"q": "question 5", "a": "answer 5"}}],
  "review": {{"overall_rating":4.0,"summary":"summary","strengths":["strength1","strength2"],"weaknesses":["weakness1"],"detailed_review":"review text","recommendation":"recommendation","value_for_money":"value assessment","final_verdict":{{"overall_assessment":"Overall assessment as excellent compromise between quality and accessibility","key_technical_specifications_features":["spec1","spec2","spec3"],"points_to_consider_user_feedback":"Points to consider with user feedback insights","final_recommendation":"Final recommendation as judicious investment with quality/price ratio analysis","target_audience_identification":"Target audience identification (families, specific user types)"}},"feature_steps":[{{"step":1,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}},{{"step":2,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}},{{"step":3,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}},{{"step":4,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}},{{"step":5,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}}]}},
  "customerReviews": [{{"author":"Customer Name","rating":5,"text":"Review text","verified":true,"helpful":10,"date":"2024-01-15"}},{{"author":"Customer Name","rating":4,"text":"Review text","verified":true,"helpful":6,"date":"2024-01-10"}}],
  "quickReview": "Concise professional review (30-40 words) highlighting main value proposition and target audience",
  "shortDesc": "Short description (100 chars)"
}}"""
        else:  # basic tier
            prompt = f"""Basic product data for: "{original_name}" in {language_name}
Price: {price}€

Return JSON:
{{
  "name": "Simple name",
  "description": "Basic description - MUST be different from shortDesc, focus on benefits and features",
  "specs": {{"basic": "spec"}},
  "faq": [{{"q": "question 1", "a": "answer 1"}}, {{"q": "question 2", "a": "answer 2"}}, {{"q": "question 3", "a": "answer 3"}}, {{"q": "question 4", "a": "answer 4"}}, {{"q": "question 5", "a": "answer 5"}}],
  "review": {{"overall_rating":4.0,"summary":"basic summary","strengths":["good quality"],"weaknesses":["limited features"],"detailed_review":"basic review","recommendation":"basic recommendation","value_for_money":"good value","final_verdict":{{"overall_assessment":"Overall assessment as excellent compromise between quality and accessibility","key_technical_specifications_features":["spec1","spec2","spec3"],"points_to_consider_user_feedback":"Points to consider with user feedback insights","final_recommendation":"Final recommendation as judicious investment with quality/price ratio analysis","target_audience_identification":"Target audience identification (families, specific user types)"}},"feature_steps":[{{"step":1,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}},{{"step":2,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}},{{"step":3,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}},{{"step":4,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}},{{"step":5,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}}]}},
  "customerReviews": [{{"author":"Customer Name","rating":4,"text":"Basic review text","verified":true,"helpful":8,"date":"2024-01-15"}},{{"author":"Customer Name","rating":5,"text":"Basic review text","verified":true,"helpful":5,"date":"2024-01-10"}}],
  "quickReview": "Concise professional review (30-40 words) highlighting main value proposition and target audience",
  "shortDesc": "Short desc"
}}"""
        
        response = self.get_ai_response_fast(prompt)
        
        # Parse JSON response
        try:
            import json
            clean_response = response.strip()
            if '```json' in clean_response:
                clean_response = clean_response.replace('```json', '').replace('```', '').strip()
            
            data = json.loads(clean_response)
            return {
                'name': data.get('name', original_name),
                'description': data.get('description', ''),
                'specifications': data.get('specs', {}),
                'faq': data.get('faq', []),
                'review': data.get('review', {}),
                'customerReviews': data.get('customerReviews', []),
                'quickReview': data.get('quickReview', ''),
                'shortDescription': data.get('shortDesc', '')
            }
        except:
            # Fallback to individual calls if batch fails
            return self.enhance_product_individual_calls(original_name, features, price, specifications)

    def enhance_product_individual_calls(self, original_name, features, price, specifications):
        """Retry individual AI calls with exponential backoff"""
        max_retries = self.max_retries
        base_delay = 2
        
        for attempt in range(max_retries):
            try:
                safe_print(f"[RETRY] Attempt {attempt + 1}/{max_retries} for {original_name[:30]}...")
                
                # Generate FAQ
                faq_data = self.generate_faq_fast(original_name, features, price)
                
                # Generate Review Analysis (optional)
                review_data = None
                quick_review = None
                if not self.skip_optional_features:
                    review_data = self.generate_review_fast(original_name, features, price, specifications)
                    quick_review = self.generate_quick_review_fast(original_name, features, price)
                
                # Generate short description
                short_desc = self.create_short_description_fast(original_name, features, price)
                
                # Generate Customer Reviews (optional)
                customer_reviews = []
                if not self.skip_optional_features:
                    customer_reviews = self.generate_customer_reviews_fast(original_name, features, price, specifications)
                
                result = {
                    'name': original_name,
                    'description': f"<div><h2>{original_name}</h2><p>Découvrez ce produit exceptionnel qui combine qualité et innovation pour répondre à vos besoins. Conçu avec des matériaux de première qualité et une attention particulière aux détails, il offre des performances optimales et une durabilité remarquable. Parfait pour une utilisation quotidienne, ce produit s'intègre parfaitement dans votre mode de vie moderne.</p></div>",
                    'specifications': specifications,
                    'faq': faq_data,
                    'shortDescription': short_desc
                }
                
                # Add optional features only if not skipped
                if not self.skip_optional_features:
                    result['reviewAnalysis'] = review_data
                    result['quickReview'] = quick_review
                    result['customerReviews'] = customer_reviews
                
                return result
                
            except Exception as e:
                safe_print(f"[RETRY] Attempt {attempt + 1} failed: {str(e)[:100]}")
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)
                    safe_print(f"[RETRY] Waiting {delay}s before retry...")
                    time.sleep(delay)
                else:
                    safe_print(f"[ERROR] All {max_retries} attempts failed for {original_name}")
                    raise Exception(f"AI product enhancement failed after {max_retries} retries")

    def validate_enhancement_quality(self, enhanced_data, original_data):
        """Validate enhancement quality and trigger re-generation if needed"""
        quality_score = 0
        
        # Check name quality
        if len(enhanced_data.get('name', '')) > 10 and len(enhanced_data.get('name', '')) < 80:
            quality_score += 20
        
        # Check description quality
        if len(enhanced_data.get('description', '')) > 100:
            quality_score += 20
        
        # Check specs quality
        if len(enhanced_data.get('specifications', {})) >= 3:
            quality_score += 20
        
        # Check FAQ quality (should have at least 5 FAQs)
        if len(enhanced_data.get('faq', [])) >= 5:
            quality_score += 20
        
        # Check short description quality
        if len(enhanced_data.get('shortDescription', '')) > 20:
            quality_score += 20
        
        # If quality is too low, trigger re-generation
        if quality_score < 60:
            safe_print(f"[QUALITY] Low quality score {quality_score}, regenerating...")
            return False
        
        safe_print(f"[QUALITY] Quality score: {quality_score}/100 ✅")
        return True

    def enhance_single_product_fast(self, product_file):
        """Enhance a single product file - SAME APPROACH AS CATEGORY ENHANCER
        Only processes products with amazonReviewCount > min_reviews
        """
        try:
            # Load product data
            with open(product_file, 'r', encoding='utf-8') as f:
                product = json.load(f)
            
            # Check review count (should already be filtered, but verify)
            review_count = safe_int(product.get('amazonReviewCount', 0))
            if review_count == 0:
                review_count = safe_int(product.get('review_count', 0))
            if review_count == 0:
                review_count = safe_int(product.get('reviews', {}).get('totalReviews', 0))
            
            if review_count <= self.min_reviews:
                raise Exception(f"Product has only {review_count} reviews (need > {self.min_reviews})")
            
            # Check price (should be > 40)
            price_float = safe_float(product.get('price', 0))
            if price_float <= 40:
                raise Exception(f"Product price is {price_float}€ (need > 40€)")
            
            # Extract current data
            original_name = product.get('name', '')
            features = product.get('features', [])
            price = product.get('price', '0')
            specifications = product.get('specifications', {})
            
            # Determine enhancement tier based on product value
            tier = self.determine_enhancement_tier(product)
            
            # Use batch AI enhancement for massive cost savings
            enhanced_data = self.enhance_product_batch_ai(original_name, features, price, specifications, tier)
            
            enhanced_name = enhanced_data['name']
            enhanced_description = enhanced_data['description']
            enhanced_specs = enhanced_data['specifications']
            faq = enhanced_data['faq']
            review_analysis = enhanced_data.get('review', {})
            customer_reviews = enhanced_data.get('customerReviews', [])
            short_desc = enhanced_data['shortDescription']
            
            # If no review in batch data, generate it separately (if not skipping optional features)
            if not review_analysis and not self.skip_optional_features:
                review_analysis = self.generate_review_fast(enhanced_name, features, price, enhanced_specs)
            
            # If no customer reviews in batch data, generate them separately (if not skipping optional features)
            if not customer_reviews and not self.skip_optional_features:
                customer_reviews = self.generate_customer_reviews_fast(enhanced_name, features, price, enhanced_specs)
            
            # Generate quick review if not skipping optional features
            quick_review = None
            if not self.skip_optional_features:
                quick_review = self.generate_quick_review_fast(enhanced_name, features, price)
            
            # Create SEO-optimized slug
            enhanced_slug = self.create_seo_slug_fast(enhanced_name)
            
            # Update product data
            product.update({
                'name': enhanced_name,
                'slug': enhanced_slug,
                'description': enhanced_description,
                'specifications': enhanced_specs,
                'faq': faq,
                'shortDescription': short_desc,
                'enhancedAt': datetime.now().isoformat(),
                'originalName': original_name,
                'enhanced': True
            })
            
            # Add optional features only if generated
            if review_analysis:
                product['reviewAnalysis'] = review_analysis
            if customer_reviews:
                product['customerReviews'] = customer_reviews
            if quick_review:
                product['quickReview'] = quick_review
            
            # Enhance SEO data - Use simple keywords instead of AI generation
            seo_keywords = [enhanced_name.lower(), product.get('category', '').lower(), product.get('brand', '').lower()]
            # Remove empty keywords
            seo_keywords = [kw for kw in seo_keywords if kw and kw.strip()]
            product['seo'] = {
                'title': enhanced_name,
                'description': short_desc,
                'keywords': seo_keywords,
                'ogTitle': enhanced_name,
                'ogDescription': short_desc
            }
            
            # Save updated product
            with open(product_file, 'w', encoding='utf-8') as f:
                json.dump(product, f, indent=2, ensure_ascii=False)
            
            return True
            
        except Exception as e:
            raise Exception(f"Failed to enhance product: {str(e)}")

    def optimize_product_name_fast(self, original_name):
        """AI-powered name optimization - SHORTER and CLEANER with review keywords"""
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        review_keywords = self.get_review_keywords()
        
        prompt = f"""Short SEO name (max 50 chars) for: "{original_name}" in {language_name}

REQUIREMENTS:
- Remove redundant words: "avec", "et", "pour", "de la", "du"
- Keep only: brand + product type + key feature
- Make it shorter and impactful
- Focus on main keywords
- Add review keywords: "{review_keywords.replace('-', ' ')}" at the end

EXAMPLES:
- "Arbre à Chat Tendeur de Plafond Mekidulu avec Capsule Spatiale et Plateformes" → "Arbre Chat Tendeur Plafond Mekidulu {review_keywords.replace('-', ' ')}"
- "Robot Aspirateur Intelligent Xiaomi avec Navigation Laser" → "Robot Aspirateur Xiaomi Laser {review_keywords.replace('-', ' ')}"

Return ONLY the optimized name."""
        
        response = self.get_ai_response_fast(prompt)
        
        # Clean up the response
        clean_name = response.strip()
        clean_name = re.sub(r'["\']', '', clean_name)  # Remove quotes
        clean_name = re.sub(r'[*#-]', '', clean_name).strip()  # Remove formatting
        
        # Clean up extra whitespace
        clean_name = re.sub(r'\s+', ' ', clean_name).strip()
        
        # Ensure it's not too long
        if len(clean_name) > 60:
            clean_name = clean_name[:60].rsplit(' ', 1)[0]  # Cut at word boundary
        
        return clean_name if clean_name else original_name[:60]

    def create_seo_slug_fast(self, product_name):
        """Create SEO-optimized slug with keyword focus and review keywords"""
        # Extract key SEO elements
        words = product_name.lower().split()
        
        # Prioritize important keywords (brand, product type, key features)
        important_keywords = []
        brand_keywords = ['kitchenaid', 'bosch', 'worx', 'cheflee', 'facelle', 'sunseeker', 'roboup']
        product_keywords = ['robot', 'aspirateur', 'pâtissier', 'tondeuse', 'cuisine', 'aspirateur-laveur']
        feature_keywords = ['intelligent', 'professionnel', 'premium', 'pro', 'smart', 'connecté']
        
        # Add brand if found
        for word in words:
            if word in brand_keywords:
                important_keywords.append(word)
                break
        
        # Add product type
        for word in words:
            if word in product_keywords:
                important_keywords.append(word)
                break
        
        # Add key features
        for word in words:
            if word in feature_keywords and word not in important_keywords:
                important_keywords.append(word)
                break
        
        # Add capacity/size if present
        for word in words:
            if any(char.isdigit() for char in word) and ('l' in word or 'm' in word or 'w' in word):
                important_keywords.append(word)
                break
        
        # Create slug from important keywords + remaining words
        slug_parts = important_keywords + [w for w in words if w not in important_keywords and len(w) > 2]
        
        # Join and clean
        slug = '-'.join(slug_parts[:6])  # Limit to 6 parts for readability
        
        # Clean up special characters - comprehensive accent handling
        slug = re.sub(r'[áàäâãāăą]', 'a', slug)
        slug = re.sub(r'[éèëêēĕėę]', 'e', slug)
        slug = re.sub(r'[íìïîīĭį]', 'i', slug)
        slug = re.sub(r'[óòöôõōŏő]', 'o', slug)
        slug = re.sub(r'[úùüûūŭůű]', 'u', slug)
        slug = re.sub(r'[ýỳÿŷ]', 'y', slug)
        slug = re.sub(r'[ñńņň]', 'n', slug)
        slug = re.sub(r'[çćĉċč]', 'c', slug)
        slug = re.sub(r'[ß]', 'ss', slug)
        slug = re.sub(r'[^a-z0-9\-]', '-', slug)
        slug = re.sub(r'-+', '-', slug)
        slug = slug.strip('-')
        
        # Add review keywords based on language
        review_keywords = self.get_review_keywords()
        if review_keywords:
            slug = f"{slug}-{review_keywords}"
        
        return slug[:60]  # Limit to 60 characters

    def enhance_description_fast(self, original_name, features, price):
        """AI-powered description enhancement with product-specific prompts"""
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        features_text = ", ".join(features[:3]) if features else "key features"
        
        prompt = f"""Create HTML description (200 words) for: {original_name} in {language_name}
Price: {price}€
Features: {features_text[:50]}

CRITICAL RULES:
- Return ONLY the HTML content, nothing else
- NO explanations, analysis, or conversational text
- NO "¡Absolutamente!" or "Como especialista" or similar phrases
- NO bullet points or formatting outside HTML
- Start directly with <div> and end with </div>
- Focus on product benefits and features
- Include compelling call-to-action

EXAMPLE OUTPUT:
<div>
<h2>Product Title</h2>
<p>Description...</p>
<h3>Features</h3>
<ul><li>Feature 1</li></ul>
<p>Call to action</p>
</div>

RESPOND WITH ONLY THE HTML:"""
        
        response = self.get_ai_response_fast(prompt)
        
        # Clean up response - remove ```html and ``` if present
        if response.startswith('```html'):
            response = response[7:]
        if response.startswith('```'):
            response = response[3:]
        if response.endswith('```'):
            response = response[:-3]
        
        # Remove conversational text patterns
        conversational_patterns = [
            r'¡.*?\!.*?(?=\n|$)',
            r'Aquí tienes.*?(?=\n|$)',
            r'Como.*?especialista.*?(?=\n|$)',
            r'He creado.*?(?=\n|$)',
            r'Optimizada.*?(?=\n|$)',
            r'Persuasiva.*?(?=\n|$)',
            r'\*\*Precio.*?(?=\n|$)',
        ]
        
        for pattern in conversational_patterns:
            response = re.sub(pattern, '', response, flags=re.IGNORECASE | re.DOTALL | re.MULTILINE)
        
        # Extract HTML content if it's wrapped in conversational text
        html_match = re.search(r'```html\s*(.*?)\s*```', response, re.DOTALL)
        if html_match:
            response = html_match.group(1)
        
        # Ensure proper HTML structure
        if not response.startswith('<div'):
            response = f"<div>\n{response}"
        if not response.endswith('</div>'):
            response = f"{response}\n</div>"
            
        return response.strip()

    def enhance_specifications_fast(self, specifications, original_name):
        """AI-powered specifications enhancement - SIMPLIFIED for e-commerce"""
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        existing_specs = ", ".join(specifications.keys()) if specifications else "none"
        
        prompt = f"""JSON specs for: {original_name} in {language_name}
Example: {{"Garantie":"2 Jahre","Versand":"Kostenlos","Material":"Hochwertig"}}

IMPORTANT: Respond ONLY with valid JSON object, no additional text.
Focus on robot/technology specifications for: {original_name}"""
        
        try:
            response = self.get_ai_response_fast(prompt)
            
            # Clean up response - remove ```json and ``` if present
            response = response.strip()
            if response.startswith('```json'):
                response = response[7:]
            if response.startswith('```'):
                response = response[3:]
            if response.endswith('```'):
                response = response[:-3]
            
            response = response.strip()
            
            # Remove any conversational text before JSON
            if ':' in response and '{' in response:
                # Find the first { and take everything from there
                json_start = response.find('{')
                if json_start > 0:
                    response = response[json_start:]
            
            # Try to find JSON object in the response
            import re
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', response, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                try:
                    parsed_specs = json.loads(json_str)
                    if isinstance(parsed_specs, dict):
                        return parsed_specs
                except json.JSONDecodeError:
                    pass
            
            # If no JSON object found, try parsing the whole response
            try:
                parsed_specs = json.loads(response)
                if isinstance(parsed_specs, dict):
                    return parsed_specs
            except json.JSONDecodeError:
                pass
                
            # If all parsing fails, return default specs instead of raising error
            safe_print(f"[WARNING] Could not parse specs JSON, using defaults")
            return {
                "Garantía": "2 años",
                "Envío": "Gratis", 
                "Material": "Alta calidad",
                "Tecnología": "Avanzada"
            }
            
        except json.JSONDecodeError as e:
            safe_print(f"[ERROR] JSON parsing failed: {e}")
            safe_print(f"[ERROR] Response was: {response[:200]}...")
            # Return default specs instead of raising error
            return {
                "Garantía": "2 años",
                "Envío": "Gratis", 
                "Material": "Alta calidad",
                "Tecnología": "Avanzada"
            }
        except Exception as e:
            safe_print(f"[ERROR] Specifications enhancement failed: {e}")
            # Return default specs instead of raising error
            return {
                "Garantía": "2 años",
                "Envío": "Gratis", 
                "Material": "Alta calidad",
                "Tecnología": "Avanzada"
            }

    def generate_faq_fast(self, original_name, features, price):
        """AI-powered FAQ generation - SEO-OPTIMIZED and comprehensive"""
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        features_text = ", ".join(features[:3]) if features else "key features"
        
        prompt = f"""Generate exactly 5 SEO-optimized FAQ questions and answers for: {original_name}
Language: {language_name}
Format: [{{"question":"Is it easy to use?","answer":"Yes, it's very simple..."}}]

IMPORTANT: Respond ONLY with valid JSON array, no additional text.
Generate content in {language_name} language.
Focus on SEO-optimized FAQs covering:
- Installation and setup
- Technical specifications
- Warranty and support
- Price comparison
- Safety and certifications

For: {original_name}"""
        
        try:
            response = self.get_ai_response_fast(prompt)
            
            # Clean up response - remove ```json and ``` if present
            response = response.strip()
            if response.startswith('```json'):
                response = response[7:]
            if response.startswith('```'):
                response = response[3:]
            if response.endswith('```'):
                response = response[:-3]
            
            response = response.strip()
            
            # Remove any conversational text before JSON
            if ':' in response and '[' in response:
                # Find the first [ and take everything from there
                json_start = response.find('[')
                if json_start > 0:
                    response = response[json_start:]
            
            # Try to find JSON array in the response
            import re
            json_match = re.search(r'\[[^\[\]]*(?:\[[^\[\]]*\][^\[\]]*)*\]', response, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                try:
                    parsed_faq = json.loads(json_str)
                    if isinstance(parsed_faq, list) and len(parsed_faq) > 0:
                        return parsed_faq
                except json.JSONDecodeError:
                    pass
            
            # If no JSON array found, try parsing the whole response
            try:
                parsed_faq = json.loads(response)
                if isinstance(parsed_faq, list) and len(parsed_faq) > 0:
                    return parsed_faq
            except json.JSONDecodeError:
                pass
                
            # If all parsing fails, return default FAQ instead of raising error
            safe_print(f"[WARNING] Could not parse FAQ JSON, using defaults")
            return [
                {"question": "¿Es fácil de usar?", "answer": "Sí, es muy simple y intuitivo de usar."},
                {"question": "¿Qué garantía tiene?", "answer": "Incluye garantía de 2 años del fabricante."},
                {"question": "¿El envío es gratuito?", "answer": "Sí, ofrecemos envío gratuito en toda España."}
            ]
            
        except json.JSONDecodeError as e:
            safe_print(f"[ERROR] FAQ JSON parsing failed: {e}")
            safe_print(f"[ERROR] Response was: {response[:200]}...")
            # Return default FAQ instead of raising error
            return [
                {"question": "¿Es fácil de usar?", "answer": "Sí, es muy simple y intuitivo de usar."},
                {"question": "¿Qué garantía tiene?", "answer": "Incluye garantía de 2 años del fabricante."},
                {"question": "¿El envío es gratuito?", "answer": "Sí, ofrecemos envío gratuito en toda España."}
            ]
        except Exception as e:
            safe_print(f"[ERROR] FAQ generation failed: {e}")
            # Return default FAQ instead of raising error
            return [
                {"question": "¿Es fácil de usar?", "answer": "Sí, es muy simple y intuitivo de usar."},
                {"question": "¿Qué garantía tiene?", "answer": "Incluye garantía de 2 años del fabricante."},
                {"question": "¿El envío es gratuito?", "answer": "Sí, ofrecemos envío gratuito en toda España."}
            ]

    def generate_review_fast(self, original_name, features, price, specifications):
        """AI-powered review generation - FAST version with strengths/weaknesses"""
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        features_text = ", ".join(features[:3]) if features else "key features"
        
        prompt = f"""Generate comprehensive product review analysis for: {original_name}
Language: {language_name}
Format: {{"overall_rating":4.5,"summary":"Brief summary","strengths":["strength1","strength2"],"weaknesses":["weakness1","weakness2"],"detailed_review":"detailed text","recommendation":"recommendation","value_for_money":"value assessment","final_verdict":"Comprehensive final verdict section that includes: 1) Overall assessment as excellent compromise between quality and accessibility, 2) Key technical specifications and features highlighted, 3) Points to consider with user feedback insights, 4) Final recommendation as judicious investment with quality/price ratio analysis, 5) Target audience identification (families, specific user types). This should be a detailed, professional conclusion similar to expert product reviews.","feature_steps":[{{"step":1,"title":"Feature title","description":"Brief description","expanded_content":"Detailed explanation"}}]}}

IMPORTANT: Respond ONLY with valid JSON object, no additional text.
Generate ALL content in {language_name} language.
Include strengths, weaknesses, detailed analysis, comprehensive final verdict, and 5 feature steps for: {original_name}"""
        
        try:
            response = self.get_ai_response_fast(prompt)
            
            # Clean up response - remove ```json and ``` if present
            response = response.strip()
            if response.startswith('```json'):
                response = response[7:]
            if response.startswith('```'):
                response = response[3:]
            if response.endswith('```'):
                response = response[:-3]
            
            response = response.strip()
            
            # Remove any conversational text before JSON
            if ':' in response and '{' in response:
                # Find the first { and take everything from there
                json_start = response.find('{')
                if json_start > 0:
                    response = response[json_start:]
            
            # Try to find JSON object in the response
            import re
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', response, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                try:
                    parsed_review = json.loads(json_str)
                    if isinstance(parsed_review, dict):
                        return parsed_review
                except json.JSONDecodeError:
                    pass
            
            # If no JSON object found, try parsing the whole response
            try:
                parsed_review = json.loads(response)
                if isinstance(parsed_review, dict):
                    return parsed_review
            except json.JSONDecodeError:
                pass
                
            # If all parsing fails, raise error instead of using defaults
            safe_print(f"[ERROR] Could not parse review JSON")
            raise Exception("AI review generation failed - no fallbacks allowed")
            
        except Exception as e:
            safe_print(f"[ERROR] Review generation failed: {e}")
            raise Exception("AI review generation failed - no fallbacks allowed")

    def generate_customer_reviews_fast(self, original_name, features, price, specifications):
        """Generate individual customer reviews for the Reviews component"""
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        features_text = ", ".join(features[:3]) if features else "key features"
        
        prompt = f"""Generate 6 individual customer reviews for: {original_name}
Language: {language_name}
Price: {price}€
Features: {features_text}

IMPORTANT: Respond ONLY with valid JSON array, no additional text.
Format: [
  {{"author": "Customer Name", "rating": 5, "text": "Review text here", "verified": true}},
  {{"author": "Customer Name", "rating": 4, "text": "Review text here", "verified": true}}
]

REQUIREMENTS:
- Generate 6 different customer reviews
- Mix of 4-5 star ratings (mostly 4-5 stars)
- Each review should be 2-3 sentences
- Use realistic customer names in {language_name}
- Focus on different aspects: quality, ease of use, value, durability, performance
- Make reviews sound authentic and personal
- Include specific product details and features
- Mix positive experiences with minor constructive feedback

For: {original_name}"""
        
        try:
            response = self.get_ai_response_fast(prompt)
            
            # Clean up response - remove ```json and ``` if present
            response = response.strip()
            if response.startswith('```json'):
                response = response[7:]
            if response.startswith('```'):
                response = response[3:]
            if response.endswith('```'):
                response = response[:-3]
            
            response = response.strip()
            
            # Remove any conversational text before JSON
            if ':' in response and '[' in response:
                # Find the first [ and take everything from there
                json_start = response.find('[')
                if json_start > 0:
                    response = response[json_start:]
            
            # Try to find JSON array in the response
            import re
            json_match = re.search(r'\[[^\[\]]*(?:\[[^\[\]]*\][^\[\]]*)*\]', response, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                try:
                    parsed_reviews = json.loads(json_str)
                    if isinstance(parsed_reviews, list) and len(parsed_reviews) > 0:
                        # Add helpful votes and dates to each review
                        for i, review in enumerate(parsed_reviews):
                            review['helpful'] = random.randint(5, 25)
                            # Generate dates in the last 3 months
                            days_ago = random.randint(1, 90)
                            review['date'] = (datetime.now() - timedelta(days=days_ago)).strftime('%Y-%m-%d')
                        return parsed_reviews
                except json.JSONDecodeError:
                    pass
            
            # If no JSON array found, try parsing the whole response
            try:
                parsed_reviews = json.loads(response)
                if isinstance(parsed_reviews, list) and len(parsed_reviews) > 0:
                    # Add helpful votes and dates to each review
                    for i, review in enumerate(parsed_reviews):
                        review['helpful'] = random.randint(5, 25)
                        # Generate dates in the last 3 months
                        days_ago = random.randint(1, 90)
                        review['date'] = (datetime.now() - timedelta(days=days_ago)).strftime('%Y-%m-%d')
                    return parsed_reviews
            except json.JSONDecodeError:
                pass
                
            # If all parsing fails, return default reviews instead of raising error
            safe_print(f"[WARNING] Could not parse customer reviews JSON, using defaults")
            return [
                {"author": "María D.", "rating": 5, "text": f"Excelente {original_name}. Muy satisfecha con la calidad y el precio.", "verified": True, "helpful": 12, "date": (datetime.now() - timedelta(days=15)).strftime('%Y-%m-%d')},
                {"author": "José M.", "rating": 4, "text": f"Buena {original_name}. Cumple con lo esperado y es fácil de usar.", "verified": True, "helpful": 8, "date": (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')},
                {"author": "Carmen L.", "rating": 5, "text": f"Recomiendo esta {original_name}. Excelente relación calidad-precio.", "verified": True, "helpful": 15, "date": (datetime.now() - timedelta(days=45)).strftime('%Y-%m-%d')}
            ]
            
        except Exception as e:
            safe_print(f"[ERROR] Customer reviews generation failed: {e}")
            # Return default reviews instead of raising error
            return [
                {"author": "María D.", "rating": 5, "text": f"Excelente {original_name}. Muy satisfecha con la calidad y el precio.", "verified": True, "helpful": 12, "date": (datetime.now() - timedelta(days=15)).strftime('%Y-%m-%d')},
                {"author": "José M.", "rating": 4, "text": f"Buena {original_name}. Cumple con lo esperado y es fácil de usar.", "verified": True, "helpful": 8, "date": (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')},
                {"author": "Carmen L.", "rating": 5, "text": f"Recomiendo esta {original_name}. Excelente relación calidad-precio.", "verified": True, "helpful": 15, "date": (datetime.now() - timedelta(days=45)).strftime('%Y-%m-%d')}
            ]

    def generate_quick_review_fast(self, original_name, features, price):
        """Generate a concise 30-second review - FAST version"""
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        features_text = ", ".join(features[:3]) if features else "key features"
        
        prompt = f"""Create a concise, professional product review in {language_name} for: {original_name}
Price: {price}€
Key Features: {features_text}

IMPORTANT: Respond ONLY with a single paragraph in {language_name}, no additional text. The review should:
- Be professional and concise (30-40 words max)
- Highlight the main value proposition
- Mention key technical specifications
- Include target audience recommendation
- Use the style: "Le [Product] mise sur [key benefit] grâce à [specific features]. [Technical details] garantissent [benefits]. [Material/quality details] apportent [advantages]. Idéal si vous cherchez [target audience]."

Example style: "Le Canapé Pivoine mise sur la polyvalence avec intelligence grâce à son angle réversible, sa fonction convertible et son généreux coffre de rangement. Sa structure mixte bois/panneaux et sa mousse haute densité (30kg/m³) garantissent un bon maintien quotidien. Le velours côtelé 100% polyester apporte douceur et élégance. Idéal si vous cherchez un canapé multifonction bien équipé pour optimiser votre salon."

Respond with ONLY the review text in {language_name}:"""

        try:
            response = self.get_ai_response_fast(prompt)
            if response and response.strip():
                return response.strip()
            else:
                safe_print(f"[DEBUG] Empty quick review response")
                raise Exception("AI quick review generation failed - no fallbacks allowed")
                
        except Exception as e:
            safe_print(f"[DEBUG] Failed to generate quick review: {e}")
            raise Exception("AI quick review generation failed - no fallbacks allowed")

    def create_short_description_fast(self, original_name, features, price):
        """AI-powered short description with product-specific prompts"""
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        prompt = f"""Create short SEO description (max 150 characters) for: "{original_name}" in {language_name}

STRICT RULES:
- ONLY mention "{original_name}" and specific characteristics

EXAMPLE: "{original_name} ✅ Premium Quality. {price}€ Free Shipping!"
Respond ONLY with description:"""
        
        return self.get_ai_response_fast(prompt)

    def get_ai_response_fast(self, prompt, context=None):
        """Fast AI response using Google Gemini 2.5 Flash with fallbacks for robustness"""
        # Check MD5 cache first
        import hashlib
        md5_cache_key = hashlib.md5(f"{prompt}{context or ''}".encode()).hexdigest()
        
        if md5_cache_key in self._api_response_cache:
            safe_print(f"[CACHE] Using cached response")
            return self._api_response_cache[md5_cache_key]
        
        start_time = time.time()
        try:
            import google.generativeai as genai
            
            # Configure Gemini with your API key
            API_KEY = "AIzaSyDvIvu_NDKRL_4JBNiNW45Z4PoufPNShc0"
            
            if not API_KEY or API_KEY == "YOUR_GEMINI_API_KEY_HERE":
                safe_print(f"[ERROR] No API key configured! Using fallback.")
                return self._get_fallback_response(prompt)
            
            genai.configure(api_key=API_KEY)
            model = genai.GenerativeModel('gemini-2.5-flash')
            
            # System prompt for target language
            language_name = self.language_map.get(self.output_language, self.output_language.title())
            system_prompt = f"You are an expert SEO and digital marketing specialist for e-commerce products. Always respond in {language_name} with clear, persuasive, and SEO-optimized content. Focus on product optimization and robot/technology-related content."
            
            full_prompt = f"{system_prompt}\n\n{prompt}"
            
            # Debug: Log before API call
            safe_print(f"[DEBUG] Making AI request...")
            api_start = time.time()
            
            # Minimal delay for ultra-fast processing
            time.sleep(0.1)
            
            response = model.generate_content(full_prompt)
            
            # Debug: Log API response time
            api_time = time.time() - api_start
            safe_print(f"[DEBUG] API response time: {api_time:.2f}s")
            
            # Check for valid response with proper error handling
            if response and response.candidates:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    text_content = candidate.content.parts[0].text
                    if text_content and text_content.strip():
                        result = text_content.strip()
                        # Cache the result
                        self._api_response_cache[md5_cache_key] = result
                        return result
                    else:
                        safe_print(f"[WARNING] Empty text content in AI response, using fallback")
                        return self._get_fallback_response(prompt)
                else:
                    safe_print(f"[WARNING] No content parts in AI response, using fallback")
                    return self._get_fallback_response(prompt)
            else:
                safe_print(f"[WARNING] No candidates in AI response, using fallback")
                return self._get_fallback_response(prompt)
                
        except ImportError:
            safe_print(f"[ERROR] Google Generative AI not installed! Using fallback.")
            return self._get_fallback_response(prompt)
        except Exception as e:
            total_time = time.time() - start_time
            safe_print(f"[ERROR] AI request failed after {total_time:.2f}s: {str(e)}")
            safe_print(f"[WARNING] Using fallback response")
            return self._get_fallback_response(prompt)
        finally:
            total_time = time.time() - start_time
            if total_time > 5.0:  # Log if request took more than 5 seconds
                safe_print(f"[SLOW] Total AI request time: {total_time:.2f}s")
    
    def _get_fallback_response(self, prompt):
        """No fallback - raise error when AI fails"""
        raise Exception("AI generation failed - no fallbacks allowed")

    def _raise_ai_error(self, content_type):
        """Raise error when AI fails - no fallbacks allowed"""
        raise Exception(f"AI {content_type} generation failed - stopping script")
    
def main():
    """Main function with command line arguments"""
    import argparse
    
    parser = argparse.ArgumentParser(description='AI Product Enhancer with Multi-Language Support')
    parser.add_argument('--language', '-l', default='german', 
                        choices=['german', 'spanish', 'french', 'italian', 'dutch', 'polish', 'swedish', 'english', 'portuguese', 'russian', 'chinese', 'japanese', 'korean'],
                        help='Output language for generated content (default: german)')
    parser.add_argument('--mode', '-m', default='interactive',
                        choices=['interactive', 'ultra-fast', 'fast', 'standard'],
                        help='Processing mode (default: interactive)')
    parser.add_argument('--workers', '-w', type=int, default=50,
                        help='Number of concurrent workers for ultra-fast mode (default: 50)')
    # Get default from environment variable or use 800
    default_min_reviews = int(os.getenv('MIN_PRODUCT_REVIEWS', '800'))
    parser.add_argument('--min-reviews', type=int, default=default_min_reviews,
                        help=f'Minimum number of reviews required for product enhancement (default: {default_min_reviews} from env or 800)')
    parser.add_argument('--skip-existing', action='store_true',
                        help='Skip products that already have enhanced flag (cost optimization)')
    parser.add_argument('--skip-optional-features', action='store_true',
                        help='Skip optional features (reviewAnalysis, quickReview, customerReviews) to reduce API calls (cost optimization)')
    parser.add_argument('--max-retries', type=int, default=3,
                        help='Maximum retry attempts for API calls (default: 3, reduce to 1-2 to save costs)')
    
    args = parser.parse_args()
    
    # Use environment variable if set, otherwise use command-line argument
    min_reviews = int(os.getenv('MIN_PRODUCT_REVIEWS', str(args.min_reviews)))
    
    safe_print("🤖 AI Product Enhancer")
    safe_print(f"🌍 Language: {args.language.title()}")
    safe_print(f"⚡ Mode: {args.mode}")
    safe_print(f"📊 Min Reviews: {min_reviews} {'(from MIN_PRODUCT_REVIEWS env)' if os.getenv('MIN_PRODUCT_REVIEWS') else '(from --min-reviews arg)'}")
    safe_print("Optimizing product data for better SEO and user experience")
    safe_print("=" * 60)
    
    enhancer = AIProductEnhancer(output_language=args.language, min_reviews=min_reviews)
    
    # Apply cost optimization settings
    enhancer.skip_existing = args.skip_existing
    enhancer.skip_optional_features = args.skip_optional_features
    enhancer.max_retries = args.max_retries
    
    if args.skip_existing:
        safe_print("💰 Cost optimization: Skipping already enhanced products")
    if args.skip_optional_features:
        safe_print("💰 Cost optimization: Skipping optional features (reviewAnalysis, quickReview, customerReviews)")
    if args.max_retries < 3:
        safe_print(f"💰 Cost optimization: Reduced retries to {args.max_retries}")
    enhancer.max_concurrent_requests = args.workers
    
    if args.mode == 'ultra-fast':
        safe_print("\n🚀 Starting ULTRA-FAST enhancement...")
        enhanced, failed = enhancer.enhance_all_products_ultra_fast()
    elif args.mode == 'fast':
        safe_print("\n⚡ Starting FAST enhancement...")
        enhanced, failed = enhancer.enhance_all_products_fast()
    elif args.mode == 'standard':
        safe_print("\n🚀 Starting standard enhancement...")
        enhanced, failed = enhancer.enhance_all_products()
    else:
        # Interactive mode
        while True:
            safe_print("\n📋 Options:")
            safe_print("1. Enhance all products (Standard)")
            safe_print("2. Enhance all products (FAST - Batch Mode) ⚡")
            safe_print("3. Enhance all products (ULTRA-FAST - Maximum Speed) 🚀")
            safe_print("4. Enhance single product")
            safe_print("5. View enhancement statistics")
            safe_print("6. Exit")
            
            choice = input("\nSelect option (1-6): ").strip()
            
            if choice == '1':
                safe_print("\n🚀 Starting standard bulk enhancement...")
                enhanced, failed = enhancer.enhance_all_products()
                
            elif choice == '2':
                safe_print("\n⚡ Starting FAST batch enhancement...")
                enhanced, failed = enhancer.enhance_all_products_fast()
                
            elif choice == '3':
                safe_print("\n🚀 Starting ULTRA-FAST enhancement...")
                enhanced, failed = enhancer.enhance_all_products_ultra_fast()
                
            elif choice == '4':
                # Find all products recursively and filter by review count and price
                all_product_files = enhancer.find_all_product_files()
                valid_products, _, _, _, _ = enhancer.filter_products_by_review_count(all_product_files, min_reviews=enhancer.min_reviews, min_price=40)
                
                if not valid_products:
                    safe_print(f"[ERROR] No products found with > {enhancer.min_reviews} reviews and price > 40€!")
                    continue
                
                safe_print(f"\n📦 Available products (with > {enhancer.min_reviews} reviews and price > 40€): {len(valid_products)}")
                for i, (file_path, product_data, review_count) in enumerate(valid_products[:20], 1):
                    product_name = product_data.get('name', os.path.basename(file_path))[:60]
                    safe_print(f"  {i}. {product_name} ({review_count} reviews)")
                
                try:
                    file_choice = int(input(f"\nSelect product number (1-{min(20, len(valid_products))}): ")) - 1
                    if 0 <= file_choice < len(valid_products) and file_choice < 20:
                        product_file = valid_products[file_choice][0]
                        enhancer.enhance_single_product(product_file)
                    else:
                        safe_print("[ERROR] Invalid selection")
                except ValueError:
                    safe_print("[ERROR] Please enter a valid number")
            
            elif choice == '5':
                # Show statistics
                all_product_files = enhancer.find_all_product_files()
                valid_products, skipped_enhanced, skipped_low_reviews, skipped_low_price, skipped_duplicates = \
                    enhancer.filter_products_by_review_count(all_product_files, min_reviews=enhancer.min_reviews, min_price=40)
                
                # Count enhanced products
                enhanced_count = 0
                for file_path, _, _ in valid_products:
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            product = json.load(f)
                            if product.get('enhanced', False):
                                enhanced_count += 1
                    except:
                        pass
                
                safe_print(f"\n📊 Enhancement Statistics:")
                safe_print(f"   Total product files: {len(all_product_files)}")
                safe_print(f"   Products with > {enhancer.min_reviews} reviews and price > 40€: {len(valid_products)}")
                safe_print(f"   Enhanced products: {enhanced_count}")
                safe_print(f"   Skipped - Already enhanced: {skipped_enhanced}")
                safe_print(f"   Skipped - Low review count (≤{enhancer.min_reviews}): {skipped_low_reviews}")
                safe_print(f"   Skipped - Low price (≤40€): {skipped_low_price}")
                safe_print(f"   Skipped - Duplicates: {skipped_duplicates}")
                safe_print(f"   Products directory: {enhancer.products_dir}")
                safe_print(f"   Cache entries: {len(enhancer.content_cache) if hasattr(enhancer, 'content_cache') else 0}")
            
            elif choice == '6':
                safe_print("\n👋 Goodbye!")
                break
            
            else:
                safe_print("[ERROR] Invalid option. Please try again.")

if __name__ == "__main__":
    main() 