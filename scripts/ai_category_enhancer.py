#!/usr/bin/env python3
"""
AI Category Enhancer
Generates individual JSON files with SEO-optimized descriptions for each category
"""

import json
import os
import re
from datetime import datetime
import time
import random
from pathlib import Path
import concurrent.futures
import threading

# Set cache directory to data folder
os.environ['PYTHONPYCACHEPREFIX'] = os.path.join(os.getcwd(), 'data', '__pycache__')

def safe_print(message):
    """Thread-safe print function that handles encoding issues"""
    try:
        print(message)
    except UnicodeEncodeError:
        print(message.encode('utf-8', errors='ignore').decode('utf-8'))

def safe_float(value, default=0):
    """Safely convert value to float, handling 'Price not available' and other string cases including French decimal format"""
    if isinstance(value, str):
        if 'not available' in value.lower() or value.strip() == '' or value.lower() == 'n/a':
            return default
        # Remove currency symbols
        cleaned = re.sub(r'[€$£¥₹]', '', value.strip())
        # Remove spaces (thousands separators)
        cleaned = cleaned.replace(' ', '')
        # Handle French decimal format: replace comma with dot if comma is the last punctuation
        if ',' in cleaned and '.' not in cleaned:
            # French format: replace comma with dot
            cleaned = cleaned.replace(',', '.')
        elif ',' in cleaned and '.' in cleaned:
            # Both comma and dot: determine which is decimal separator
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

class AICategoryEnhancer:
    def __init__(self, output_language='french', market=None):
        self.categories_file = "data/categories.json"
        self.categories_dir = "data/categories"
        self.config_file = "scripts/ai-config.json"
        self.output_language = output_language  # Language for output content
        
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
        
        # Language to market/country code mapping
        self.language_to_market = {
            'french': 'fr',
            'german': 'de',
            'spanish': 'es',
            'italian': 'it',
            'dutch': 'nl',
            'polish': 'pl',
            'swedish': 'se',
            'english': 'com'
        }
        
        # Determine market from language if not provided
        self.market = market or self.language_to_market.get(output_language, 'fr')
        
        # Load country configuration
        self.country_config = self.load_country_config()
        self.amazon_domain = self.country_config.get('domain', 'amazon.fr')
        self.affiliate_tag = self.country_config.get('affiliate_tag', 'clickclickh01-21')
        
        # Create directories if they don't exist
        os.makedirs(self.categories_dir, exist_ok=True)
        
        # Load AI configuration
        self.ai_config = self.load_ai_config()
        
        # Performance settings - MEGA-FAST MODE
        self.request_delay = 0  # NO DELAY
        self.batch_size = 200  # Process 200 categories at once
        self.max_concurrent = 100  # Maximum concurrency - MEGA-FAST
        
        # Cache for product lookup (slug -> amazonUrl)
        self._product_lookup_cache = None
        
        # API response cache to avoid duplicate calls
        self._api_response_cache = {}
        
        # Options for cost optimization
        self.skip_existing = False  # Skip categories that already have files
        self.skip_subcategory_comparisons = False  # Skip subcategory comparisons
        self.max_retries = 2  # Maximum retry attempts (reduced from 3)

        # SEO configuration
        self.max_product_name_words = 10
    
    def load_country_config(self):
        """Load country configuration from country-config.json"""
        try:
            config_path = os.path.join("config", "country-config.json")
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    countries = config.get('countries', {})
                    country_info = countries.get(self.market, countries.get('fr', {}))
                    return {
                        'domain': country_info.get('domain', 'amazon.fr'),
                        'affiliate_tag': country_info.get('affiliate_tag', 'clickclickh01-21'),
                        'currency': country_info.get('currency', 'EUR')
                    }
        except Exception as e:
            safe_print(f"[WARNING] Could not load country config: {e}")
        
        # Default fallback to French
        return {
            'domain': 'amazon.fr',
            'affiliate_tag': 'clickclickh01-21',
            'currency': 'EUR'
        }
    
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
        return self.ai_config.get("keywords", [])
    
    def get_category_price_range(self, category_id):
        """No price information - return empty string"""
        return ""
    
    def parse_json_response(self, response, expected_keys=None):
        """Robust JSON parsing with multiple fallback strategies"""
        try:
            if not response or not isinstance(response, str):
                return None
                
            # Clean the response
            clean_response = response.strip()
            
            # Remove markdown code blocks (more robust - handles anywhere in response)
            # Remove ```json at start or end
            clean_response = re.sub(r'^```json\s*', '', clean_response, flags=re.MULTILINE)
            clean_response = re.sub(r'\s*```json\s*$', '', clean_response, flags=re.MULTILINE)
            # Remove ``` at start or end
            clean_response = re.sub(r'^```\s*', '', clean_response, flags=re.MULTILINE)
            clean_response = re.sub(r'\s*```\s*$', '', clean_response, flags=re.MULTILINE)
            clean_response = clean_response.strip()
            
            # Strategy 1: Try direct parsing
            try:
                parsed = json.loads(clean_response)
                if expected_keys:
                    if all(key in parsed for key in expected_keys):
                        return parsed
                else:
                    # No expected keys - return parsed if it's a valid dict
                    if isinstance(parsed, dict):
                        return parsed
            except json.JSONDecodeError as e:
                if "Extra data" in str(e):
                    # Try to extract just the JSON part before the extra data
                    try:
                        # Find the end of the first complete JSON object
                        brace_count = 0
                        json_end = 0
                        for i, char in enumerate(clean_response):
                            if char == '{':
                                brace_count += 1
                            elif char == '}':
                                brace_count -= 1
                                if brace_count == 0:
                                    json_end = i + 1
                                    break
                        
                        if json_end > 0:
                            json_part = clean_response[:json_end]
                            parsed = json.loads(json_part)
                            if expected_keys and all(key in parsed for key in expected_keys):
                                return parsed
                    except:
                        pass
            except:
                pass
            
            # Strategy 2: Find JSON object in response (improved regex for nested objects)
            if '{' in clean_response and '}' in clean_response:
                # Try to find the largest valid JSON object
                json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', clean_response, re.DOTALL)
                if not json_match:
                    # Fallback: try to find any JSON-like structure
                    json_match = re.search(r'\{.*\}', clean_response, re.DOTALL)
                    
                if json_match:
                    json_str = json_match.group()
                    try:
                        parsed = json.loads(json_str)
                        if expected_keys:
                            if all(key in parsed for key in expected_keys):
                                return parsed
                        else:
                            if isinstance(parsed, dict):
                                return parsed
                    except json.JSONDecodeError as json_err:
                        # Try to fix common issues in the extracted JSON
                        try:
                            # Fix trailing commas (most common issue)
                            fixed_json = re.sub(r',(\s*[}\]])', r'\1', json_str)
                            parsed = json.loads(fixed_json)
                            if expected_keys:
                                if all(key in parsed for key in expected_keys):
                                    return parsed
                            else:
                                if isinstance(parsed, dict):
                                    return parsed
                        except json.JSONDecodeError as fix_err:
                            safe_print(f"[DEBUG] JSON fix attempt failed: {str(fix_err)[:100]}")
                            pass
            
            # Strategy 3: Fix common JSON issues (more careful)
            fixed_response = clean_response
            # Fix trailing commas (most common issue)
            fixed_response = re.sub(r',(\s*[}\]])', r'\1', fixed_response)
            # Fix missing commas between objects in arrays
            fixed_response = re.sub(r'\}\s*\{', '},{', fixed_response)
            
            try:
                parsed = json.loads(fixed_response)
                if expected_keys:
                    if all(key in parsed for key in expected_keys):
                        return parsed
                else:
                    if isinstance(parsed, dict):
                        return parsed
            except json.JSONDecodeError as e:
                # Log the specific error for debugging
                safe_print(f"[DEBUG] JSON decode error in Strategy 3: {str(e)[:100]}")
                pass
            
            # Strategy 4: Extract and reconstruct JSON manually
            if 'sections' in clean_response.lower():
                sections_match = re.search(r'"sections"\s*:\s*\[(.*?)\]', clean_response, re.DOTALL)
                if sections_match:
                    sections_content = sections_match.group(1)
                    # Try to extract individual sections
                    section_pattern = r'\{\s*"heading"\s*:\s*"([^"]+)"\s*,\s*"content"\s*:\s*"([^"]+)"\s*\}'
                    sections = re.findall(section_pattern, sections_content)
                    
                    if sections:
                        reconstructed = {
                            "title": "Guide d'Achat",
                            "sections": [
                                {"heading": heading, "content": content}
                                for heading, content in sections
                            ]
                        }
                        return reconstructed
            
            return None
            
        except Exception as e:
            safe_print(f"[ERROR] JSON parsing failed: {e}")
            return None
    
    def get_ai_response(self, prompt, max_retries=None, context=None):
        """
        Get AI response using Google Gemini 2.5 Flash - MEGA-FAST MODE
        With response caching to avoid duplicate API calls
        """
        # Use instance max_retries if not provided
        if max_retries is None:
            max_retries = self.max_retries
        
        # Create cache key from prompt + context
        import hashlib
        cache_key = hashlib.md5(f"{prompt}{context or ''}".encode()).hexdigest()
        
        # Check cache first
        if cache_key in self._api_response_cache:
            safe_print(f"[CACHE] Using cached response for {context or 'request'}")
            return self._api_response_cache[cache_key]
        
        try:
            import google.generativeai as genai
            
            # Configure Gemini with your API key
            API_KEY = "AIzaSyDvIvu_NDKRL_4JBNiNW45Z4PoufPNShc0"
            
            if not API_KEY or API_KEY == "YOUR_GEMINI_API_KEY_HERE":
                safe_print("[ERROR] Please set your Gemini API key in the script!")
                return self.get_fallback_response(prompt)
            
            genai.configure(api_key=API_KEY)
            model = genai.GenerativeModel('gemini-2.5-flash')
            
            # System prompt for SEO expert (language-agnostic)
            language_name = self.language_map.get(self.output_language, self.output_language.title())
            system_prompt = f"You are an SEO expert and digital marketing specialist for e-commerce products. CRITICAL: You MUST respond ONLY in {language_name}. Do NOT use  other languages. Use ONLY words, phrases and expressions in {language_name}. Focus on product categories and content related to products."
            
            full_prompt = f"{system_prompt}\n\n{prompt}"
            
            # No delay for maximum speed
            
            response = model.generate_content(full_prompt)
            
            if response and response.text:
                result = response.text.strip()
                # Cache the response
                self._api_response_cache[cache_key] = result
                return result
            else:
                return self.get_fallback_response(prompt)
                
        except ImportError:
            safe_print("[ERROR] Google AI library not installed!")
            safe_print("[INSTALL] Run: pip install google-generativeai")
            return self.get_fallback_response(prompt)
        except Exception as e:
            safe_print(f"[ERROR] Gemini request failed: {e}")
            return self.get_fallback_response(prompt)
    
    def get_fallback_response(self, prompt):
        """No fallback - only AI content"""
        raise Exception("AI generation failed - no fallback content allowed")
    
    
    def enhance_category_description(self, category_name, category_id=None):
        """Generate SEO-optimized description for a category"""
        keywords = self.get_product_keywords()
        price_range = self.get_category_price_range(category_id) if category_id else "from 200€"
        
        # Get actual product information for better description
        product_context = ""
        if category_id:
            try:
                # Load category-products mapping
                category_products_path = os.path.join("data", "indices", "category-products.json")
                if os.path.exists(category_products_path):
                    with open(category_products_path, 'r', encoding='utf-8') as f:
                        category_products = json.load(f)
                    
                    product_ids = category_products.get(str(category_id), [])
                    if product_ids:
                        # Get sample product data for context (search recursively)
                        products_dir = os.path.join("data", "products")
                        sample_product = None
                        for product_id in product_ids[:1]:  # Check first product
                            product_file = self.find_product_file(product_id, products_dir)
                            if product_file and os.path.exists(product_file):
                                try:
                                    with open(product_file, 'r', encoding='utf-8') as f:
                                        sample_product = json.load(f)
                                    break
                                except Exception:
                                    continue
                        
                        if sample_product:
                            product_context = f"Product example: {sample_product.get('name', '')[:100]}... Price: {sample_product.get('price', 'N/A')}€"
            except Exception:
                pass
        
        prompt = f"""Create a comprehensive SEO description (maximum 120 characters) for: {category_name}

CRITICAL LANGUAGE REQUIREMENT: Write ONLY in {self.language_map.get(self.output_language, self.output_language.title())}. Do NOT use Spanish, English, or any other language.

REQUIREMENTS:
- Write EXCLUSIVELY in {self.language_map.get(self.output_language, self.output_language.title())}
- Include key benefits and features for the product
- Create urgency (free shipping, limited offer, best quality)
- Target buyers with specific use cases
- Use relevant keywords: {', '.join(keywords[:3])}
- DO NOT mention specific prices or price ranges
{'- Product context: ' + product_context if product_context else ''}

EXAMPLE: "{category_name} ✅ Premium Quality & Smart Features. Free Shipping! Perfect for [specific use case]."

Respond ONLY with the description:"""
        
        return self.get_ai_response(prompt)
    
    def enhance_category_title(self, category_name):
        """Generate SEO-optimized title for a category"""
        keywords = self.get_product_keywords()
        
        prompt = f"""Create a short SEO title (maximum 50 characters) for: {category_name}

REQUIREMENTS:
- Include main keywords
- Mention key product benefits
- Target buyers
- Use keywords: {', '.join(keywords[:2])}

EXAMPLE: "{category_name} | Premium Quality"

Respond ONLY with the title:"""
        
        return self.get_ai_response(prompt)
    
    def generate_category_synonyms(self, category_name):
        """Generate synonym variations for a category name to capture all search variations"""
        category_lower = category_name.lower()
        
        # Extract base product keyword (e.g., "drone" from "drone grand")
        base_keywords = ['drone', 'chaise', 'table', 'airfryer', 'aspirateur', 'blender', 'robot', 'mixeur']
        base_product = None
        for base in base_keywords:
            if base in category_lower:
                base_product = base
                break
        
        if not base_product:
            # Try to extract first word as base product
            words = category_lower.split()
            if words:
                base_product = words[0]
        
        # French synonym mappings
        synonyms_map = {
            # Size variations
            'grand': ['grande taille', 'grand format', 'large', 'xl', 'xxl'],
            'petit': ['petite taille', 'petit format', 'mini', 'compact', 'small'],
            'moyen': ['moyenne taille', 'medium', 'm'],
            
            # Material variations
            'inox': ['acier inoxydable', 'inoxydable', 'stainless steel'],
            'plastique': ['polycarbonate', 'résine'],
            'metal': ['métal', 'acier'],
            
            # Price variations
            'pas cher': ['économique', 'budget', 'entrée de gamme', 'bas prix'],
            'haut de gamme': ['premium', 'luxe', 'luxueux', 'professionnel'],
            
            # Feature variations
            'connecté': ['connectée', 'wifi', 'bluetooth', 'smart'],
            'automatique': ['auto', 'programmable'],
        }
        
        # Generate variations
        variations = []
        
        # Check if category contains any synonym terms
        for term, synonyms in synonyms_map.items():
            if term in category_lower:
                # Replace term with each synonym to create variations
                for synonym in synonyms:
                    variation = category_lower.replace(term, synonym)
                    if variation != category_lower:
                        variations.append(f"{base_product} {synonym}" if base_product else variation)
                # Also add the original term variations
                for synonym in synonyms:
                    if synonym not in category_lower:
                        variations.append(f"{base_product} {synonym}" if base_product else f"{category_lower} {synonym}")
        
        # Add common long-tail variations regardless of category content
        if base_product:
            variations.extend([
                f"{base_product} pas cher",
                f"{base_product} économique",
                f"{base_product} haut de gamme",
                f"{base_product} premium",
                f"meilleur {base_product}",
                f"comparatif {base_product}",
                f"avis {base_product}",
                f"{base_product} prix",
                f"{base_product} avis",
                f"test {base_product}",
            ])
        
        return list(set(variations))  # Remove duplicates
    
    def enhance_category_keywords(self, category_name):
        """Generate SEO keywords for a category including long-tail variations and synonyms"""
        keywords = self.get_product_keywords()
        
        # Generate synonym variations
        synonym_variations = self.generate_category_synonyms(category_name)
        
        prompt = f"""Generate 15-20 SEO keywords for: {category_name}, including:

1. SYNONYM VARIATIONS (CRITICAL - include all ways people search for the same thing):
   - If category contains "grand", also include: "grande taille", "grand format", "large"
   - If category contains "petit", also include: "petite taille", "petit format", "mini", "compact"
   - If category contains "inox", also include: "acier inoxydable", "inoxydable"
   - If category contains "pas cher", also include: "économique", "budget", "entrée de gamme"
   - If category contains "haut de gamme", also include: "premium", "luxe", "luxueux"
   - Include ALL synonym variations to capture different search patterns

2. LONG-TAIL KEYWORDS:
   - "{category_name.lower()} pas cher", "{category_name.lower()} haut de gamme"
   - "meilleur {category_name.lower()}", "comparatif {category_name.lower()}"
   - "avis {category_name.lower()}", "{category_name.lower()} prix"
   - "{category_name.lower()} test", "{category_name.lower()} avis"

3. SEARCH INTENT KEYWORDS:
   - Purchase intent: "acheter {category_name.lower()}", "{category_name.lower()} pas cher"
   - Comparison: "comparatif {category_name.lower()}", "meilleur {category_name.lower()}"
   - Reviews: "avis {category_name.lower()}", "test {category_name.lower()}"

REQUIREMENTS:
- Include ALL synonym variations (this is critical for SEO)
- Include long-tail terms
- Include purchase, comparison, and review terms
- Based on existing keywords: {', '.join(keywords[:3])}
- Minimum 15 keywords, maximum 20 keywords

SYNONYM VARIATIONS TO INCLUDE (if applicable): {', '.join(synonym_variations[:10])}

Format: keyword1, keyword2, keyword3, etc.
Respond ONLY with the keywords (comma-separated):"""
        
        response = self.get_ai_response(prompt)
        # Convert to array
        generated_keywords = [kw.strip() for kw in response.split(',') if kw.strip()]
        
        # Add synonym variations to ensure they're included
        all_keywords = list(set(generated_keywords + synonym_variations[:8]))  # Combine and deduplicate
        
        return all_keywords[:20]  # Limit to 20 keywords (increased from 12)
    
    def generate_category_faq(self, category_name, category_id=None):
        """Generate FAQ for a category based on actual products"""
        keywords = self.get_product_keywords()
        
        # Get actual product information for better FAQ generation
        product_context = ""
        if category_id:
            try:
                # Load category-products mapping
                category_products_path = os.path.join("data", "indices", "category-products.json")
                if os.path.exists(category_products_path):
                    with open(category_products_path, 'r', encoding='utf-8') as f:
                        category_products = json.load(f)
                    
                    product_ids = category_products.get(str(category_id), [])
                    if product_ids:
                        # Get sample product data for context (search recursively)
                        products_dir = os.path.join("data", "products")
                        sample_product = None
                        for product_id in product_ids[:2]:  # Check first 2 products
                            product_file = self.find_product_file(product_id, products_dir)
                            if product_file and os.path.exists(product_file):
                                try:
                                    with open(product_file, 'r', encoding='utf-8') as f:
                                        sample_product = json.load(f)
                                    break
                                except Exception:
                                    continue
                        
                        if sample_product:
                            product_context = f"Product example: {sample_product.get('name', '')[:100]}... Price: {sample_product.get('price', 'N/A')}€"
            except Exception:
                pass
        
        prompt = f"""Create exactly 6 specific FAQ questions for: "{category_name}"

REQUIREMENTS:
- Write in {self.language_map.get(self.output_language, self.output_language.title())}
- Questions people search on Google about "{category_name}"
- Specific and useful answers (maximum 50 words)
- Focus on product benefits and practical use
- Avoid keyword repetition
- CRITICAL: Return ONLY valid JSON format - no markdown, no explanations
- Consider keywords: {', '.join(keywords[:2])}
{'- Product context: ' + product_context if product_context else ''}

EXAMPLE for any product category:
[
  {{"question": "What is the best {category_name} for home use?", "answer": "The best {category_name} combines quality, ease of use, and good value. Look for models with positive reviews and reliable performance."}},
  {{"question": "How to choose the right {category_name}?", "answer": "Consider your specific needs, budget, and space requirements. Compare features, reviews, and warranty options to find the perfect match."}},
  {{"question": "Is {category_name} worth the investment?", "answer": "Yes, a quality {category_name} provides excellent value through improved efficiency, convenience, and long-term durability."}},
  {{"question": "What features should I look for in a {category_name}?", "answer": "Key features include reliability, ease of use, energy efficiency, and good customer support. Check reviews for real-world performance."}},
  {{"question": "How long does a {category_name} typically last?", "answer": "Quality {category_name} products last 3-7 years with proper maintenance. Look for models with good warranty coverage and spare parts availability."}},
  {{"question": "Can I use {category_name} in different environments?", "answer": "Most {category_name} models adapt to various conditions. Check specifications for temperature ranges, humidity tolerance, and space requirements."}}
]

RESPOND WITH ONLY THE JSON OBJECT - NO OTHER TEXT:"""
        
        # Retry up to 3 times to get valid JSON
        for attempt in range(3):
            try:
                response = self.get_ai_response(prompt)
                
                # Clean the response - remove any markdown formatting
                clean_response = response.strip()
                if clean_response.startswith('```json'):
                    clean_response = clean_response.replace('```json', '').replace('```', '').strip()
                elif clean_response.startswith('```'):
                    clean_response = clean_response.replace('```', '').strip()
                
                # Try to find JSON array in the response
                if '[' in clean_response and ']' in clean_response:
                    json_match = re.search(r'\[.*\]', clean_response, re.DOTALL)
                    if json_match:
                        json_str = json_match.group()
                        parsed = json.loads(json_str)
                        if isinstance(parsed, list) and len(parsed) > 0:
                            safe_print(f"[SUCCESS] Generated {len(parsed)} FAQ items for {category_name}")
                            return parsed
                
                safe_print(f"[RETRY {attempt + 1}/3] Invalid JSON format for {category_name}")
                safe_print(f"[DEBUG] Response: {response[:200]}...")
                
            except Exception as e:
                safe_print(f"[RETRY {attempt + 1}/3] Exception for {category_name}: {e}")
        
        # If all retries failed, raise an exception
        raise Exception(f"Failed to generate valid FAQ JSON for {category_name} after 3 attempts")
    
    def find_product_file(self, product_id, products_dir):
        """Recursively search for product file in subfolders"""
        product_filename = f"{product_id.lower()}.json"
        
        # First try direct path (for backward compatibility)
        direct_path = os.path.join(products_dir, product_filename)
        if os.path.exists(direct_path):
            return direct_path
        
        # Recursively search in subdirectories
        for root, dirs, files in os.walk(products_dir):
            if product_filename in files:
                return os.path.join(root, product_filename)
        
        return None
    

    def generate_category_content(self, category_name, category_id=None):
        """Generate comprehensive SEO content for a category"""
        keywords = self.get_product_keywords()
        price_range = self.get_category_price_range(category_id) if category_id else "from 200€"
        
        prompt = f"""Create comprehensive SEO content (200-300 words) for: {category_name}

CRITICAL LANGUAGE REQUIREMENT: Write ONLY in {self.language_map.get(self.output_language, self.output_language.title())}. Do NOT use Spanish, English, or any other language.

REQUIREMENTS:
- Write EXCLUSIVELY in {self.language_map.get(self.output_language, self.output_language.title())}
- Detailed HTML structure with multiple sections
- Include key product benefits and features
- Target buyers with specific use cases and scenarios
- Avoid excessive keyword repetition
- Focus on helping users understand the product
- Use keywords: {', '.join(keywords[:3])}
- DO NOT mention specific prices or price ranges
- DO NOT include internal links, product links, or any HTML anchor tags (<a> tags)

STRUCTURE:
<div>
<h2>Best {category_name.title()} - Complete Guide</h2>
<p>Discover everything you need to know about {category_name}...</p>
<h3>Key Features & Benefits</h3>
<ul><li>Feature 1 with explanation</li><li>Feature 2 with explanation</li><li>Feature 3 with explanation</li></ul>
<h3>Perfect For</h3>
<p>Specific use cases and scenarios...</p>
<h3>Why Choose Our {category_name.title()}</h3>
<p>Quality, warranty, support benefits...</p>
<p>Free shipping. Find the perfect model for your needs!</p>
</div>

Respond ONLY with the HTML:"""
        
        response = self.get_ai_response(prompt)
        
        # Clean HTML response
        response = response.strip()
        if '```html' in response:
            response = re.sub(r'```html\s*', '', response)
        if '```' in response:
            response = re.sub(r'```.*$', '', response, flags=re.DOTALL)
        
        # Don't add Top 5 list to content - it's handled separately in comparison table
        full_content = response
        
        # Ensure proper HTML structure
        if not full_content.startswith('<div'):
            full_content = f"<div>\n{full_content}"
        if not full_content.endswith('</div>'):
            full_content = f"{full_content}\n</div>"
            
        return full_content
    
    
    def create_category_slug(self, category_name):
        """Create URL-friendly slug from category name"""
        slug = category_name.lower()
        # Convert accented characters to their non-accented equivalents
        slug = re.sub(r'[áàäâã]', 'a', slug)
        slug = re.sub(r'[éèëê]', 'e', slug)
        slug = re.sub(r'[íìïî]', 'i', slug)
        slug = re.sub(r'[óòöôõ]', 'o', slug)
        slug = re.sub(r'[úùüû]', 'u', slug)
        slug = re.sub(r'[ñ]', 'n', slug)
        slug = re.sub(r'[ç]', 'c', slug)
        # Replace spaces and special characters
        slug = re.sub(r'[^a-z0-9\s-]', '', slug)
        slug = re.sub(r'\s+', '-', slug)
        slug = slug.strip('-')
        return slug
    
    def load_categories(self):
        """Load categories from the categories.json file and convert to flat structure"""
        if not os.path.exists(self.categories_file):
            safe_print(f"[ERROR] Categories file not found: {self.categories_file}")
            return []
        
        try:
            with open(self.categories_file, 'r', encoding='utf-8') as f:
                hierarchical_categories = json.load(f)
            
            # Convert hierarchical structure to flat structure for compatibility
            flat_categories = []
            category_id_counter = 1
            
            for main_category in hierarchical_categories:
                # Add main category
                main_category_data = {
                    'categoryId': category_id_counter,
                    'categoryNameCanonical': main_category['name'],
                    'slug': main_category['slug'],
                    'parentCategoryId': None,
                    'level': 0,
                    'description': main_category['description'],
                    'productCount': 0
                }
                flat_categories.append(main_category_data)
                category_id_counter += 1
                
                # Add subcategories
                if 'subcategories' in main_category:
                    for subcategory in main_category['subcategories']:
                        subcategory_data = {
                            'categoryId': category_id_counter,
                            'categoryNameCanonical': subcategory['name'],
                            'slug': f"{main_category['slug']}/{subcategory['slug']}",
                            'parentCategoryId': main_category_data['categoryId'],
                            'level': 1,
                            'description': subcategory['description'],
                            'productCount': 0
                        }
                        flat_categories.append(subcategory_data)
                        category_id_counter += 1
            
            return flat_categories
        except Exception as e:
            safe_print(f"[ERROR] Failed to load categories: {str(e)}")
            return []
    
    def test_single_category(self):
        """Test enhancement on a single category"""
        safe_print("[START] AI Category Enhancement - TEST MODE")
        safe_print("=" * 50)
        
        # Load categories using the load_categories method (converts hierarchical to flat)
        categories = self.load_categories()
        if not categories:
            safe_print("[ERROR] No categories found")
            return
        
        # Test with the first category
        test_category = categories[0]
        category_name = test_category.get('categoryNameCanonical', 'Test Category')
        category_id = test_category.get('categoryId', 1)
        
        safe_print(f"[TEST] Testing with category: {category_name} (ID: {category_id})")
        safe_print("-" * 40)
        
        try:
            # Use the comprehensive enhancement method that includes comparison tables and buying guides
            safe_print("[AI] Generating comprehensive content with comparison tables and buying guides...")
            enhanced_category = self.enhance_category_comprehensive(test_category)
            
            if enhanced_category is None:
                safe_print("[ERROR] Failed to enhance category - no data returned")
                return
            
            # Add additional fields for compatibility
            enhanced_category.update({
                "parentCategoryId": test_category.get('parentCategoryId'),
                "level": test_category.get('level', 0),
                "productCount": test_category.get('productCount', 0)
            })
            
            safe_print(f"\n[SUCCESS] Complete enhanced category data:")
            safe_print("=" * 30)
            safe_print(f"Category: {category_name}")
            safe_print(f"Description: {enhanced_category.get('description', 'N/A')}")
            safe_print(f"FAQ Questions: {len(enhanced_category.get('faq', []))}")
            safe_print(f"Keywords: {len(enhanced_category.get('seo', {}).get('keywords', []))}")
            safe_print(f"Comparison Table: {'Yes' if enhanced_category.get('comparisonTable') else 'No'}")
            safe_print(f"Buying Guide: {'Yes' if enhanced_category.get('buyingGuide') else 'No'}")
            safe_print(f"Content Length: {len(enhanced_category.get('content', ''))} characters")
            safe_print("=" * 30)
            
            # Ask if user wants to save this test
            save_test = input("\n💾 Save this test result as individual category file? (y/n): ").strip().lower()
            if save_test == 'y':
                # Save individual category file
                category_filename = f"{category_id}.json"
                category_filepath = os.path.join(self.categories_dir, category_filename)
                
                with open(category_filepath, 'w', encoding='utf-8') as f:
                    json.dump(enhanced_category, f, indent=2, ensure_ascii=False)
                
                safe_print(f"[SAVED] Category saved to: {category_filepath}")
                safe_print(f"[INFO] You can view it at: /category/{enhanced_category['slug']}")
            else:
                safe_print("[SKIP] Test result not saved")
                
        except Exception as e:
            safe_print(f"[ERROR] Test failed: {str(e)}")

    def enhance_all_categories(self):
        """Enhance all categories and create individual JSON files"""
        safe_print("[START] AI Category Enhancement - INDIVIDUAL FILES MODE")
        safe_print("=" * 60)
        
        # Load categories using the load_categories method (converts hierarchical to flat)
        categories = self.load_categories()
        if not categories:
            safe_print("[ERROR] No categories found")
            return
        
        # Filter: Only enhance subcategories (level 1), skip main categories (level 0)
        subcategories_only = [c for c in categories if c.get('level') == 1]
        main_categories = len([c for c in categories if c.get('level') == 0])
        subcategories = len(subcategories_only)
        
        safe_print(f"[INFO] Found {len(categories)} total categories")
        safe_print(f"[INFO] Main categories: {main_categories} (skipping - no category pages)")
        safe_print(f"[INFO] Subcategories: {subcategories} (will enhance)")
        safe_print(f"[WARNING] This will create {len(subcategories_only)} individual JSON files")
        safe_print(f"[WARNING] Estimated time: {len(subcategories_only) * 0.2 / 60:.1f} minutes")
        
        # Start enhancement automatically
        
        enhanced_count = 0
        failed_count = 0
        
        # Process only subcategories concurrently for maximum speed
        # NOTE: Using enhance_category_comprehensive instead of enhance_single_category_fast to get top3Products and 11 FAQs
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_concurrent) as executor:
            # Submit all enhancement tasks (only subcategories) - use comprehensive method
            future_to_category = {
                executor.submit(self.enhance_category_comprehensive, category): (category, i) 
                for i, category in enumerate(subcategories_only, 1)
            }
            
            # Process completed tasks as they finish
            for future in concurrent.futures.as_completed(future_to_category):
                category, i = future_to_category[future]
                category_name = category.get('categoryNameCanonical', f'Category {i}')
                category_id = category.get('categoryId')
                
                try:
                    enhanced_category = future.result()
                    if enhanced_category:
                        # Save individual category file
                        category_filename = f"{category_id}.json"
                        category_filepath = os.path.join(self.categories_dir, category_filename)
                        
                        with open(category_filepath, 'w', encoding='utf-8') as f:
                            json.dump(enhanced_category, f, indent=2, ensure_ascii=False)
                        
                        enhanced_count += 1
                        faq_count = len(enhanced_category.get('faq', []))
                        top3_count = len(enhanced_category.get('top3Products', {}).get('products', [])) if enhanced_category.get('top3Products') else 0
                        safe_print(f"[PROGRESS] {i}/{len(subcategories_only)} - ✅ {category_name} (FAQ: {faq_count}, Top3: {top3_count})")
                    else:
                        failed_count += 1
                        safe_print(f"[PROGRESS] {i}/{len(subcategories_only)} - ❌ {category_name} (no data returned)")
                        
                except Exception as e:
                    failed_count += 1
                    safe_print(f"[PROGRESS] {i}/{len(subcategories_only)} - ❌ {category_name} - {e}")
                    import traceback
                    safe_print(f"[DEBUG] Error traceback: {traceback.format_exc()}")
        
        safe_print(f"\n[SUMMARY] Individual Category Files Enhancement Complete")
        safe_print("=" * 50)
        safe_print(f"✅ Enhanced: {enhanced_count}")
        safe_print(f"❌ Failed: {failed_count}")
        safe_print(f"📁 Category files directory: {self.categories_dir}")
        safe_print(f"📁 Total files created: {len(os.listdir(self.categories_dir)) if os.path.exists(self.categories_dir) else 0}")

    def enhance_categories_mega_fast(self):
        """MEGA-FAST category enhancement with optimized templates"""
        safe_print("[START] MEGA-FAST Category Enhancement")
        safe_print("=" * 60)
        
        # Load categories using the load_categories method (converts hierarchical to flat)
        categories = self.load_categories()
        if not categories:
            safe_print("[ERROR] No categories found")
            return
        
        # Filter: Only enhance subcategories (level 1), skip main categories (level 0)
        subcategories_only = [c for c in categories if c.get('level') == 1]
        main_categories = len([c for c in categories if c.get('level') == 0])
        subcategories = len(subcategories_only)
        
        safe_print(f"[INFO] Found {len(categories)} total categories")
        safe_print(f"[INFO] Main categories: {main_categories} (skipping - no category pages)")
        safe_print(f"[INFO] Subcategories: {subcategories} (will enhance)")
        safe_print(f"[INFO] MEGA-FAST mode: Batch size: {self.batch_size}")
        safe_print(f"[INFO] Estimated time: {len(subcategories_only) * 0.2 / 60:.1f} minutes")
        
        # Start MEGA-FAST enhancement automatically
        
        enhanced_count = 0
        failed_count = 0
        
        # Process only subcategories concurrently for maximum speed
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_concurrent) as executor:
            # Submit all enhancement tasks (only subcategories)
            future_to_category = {
                executor.submit(self.enhance_category_comprehensive, category): category 
                for category in subcategories_only
            }
            
            # Process completed tasks as they finish
            for future in concurrent.futures.as_completed(future_to_category):
                category = future_to_category[future]
                category_name = category.get('categoryNameCanonical', 'Unknown')
                category_id = category.get('categoryId', 'Unknown')
                
                try:
                    enhanced_category = future.result()
                    
                    # Save individual category file
                    category_filename = f"{category_id}.json"
                    category_filepath = os.path.join(self.categories_dir, category_filename)
                    
                    with open(category_filepath, 'w', encoding='utf-8') as f:
                        json.dump(enhanced_category, f, indent=2, ensure_ascii=False)
                    
                    enhanced_count += 1
                    safe_print(f"[SUCCESS] Enhanced: {category_name}")
                    
                except Exception as e:
                    failed_count += 1
                    safe_print(f"[ERROR] Failed to enhance category {category_name}: {str(e)[:100]}")
        
        # Summary
        safe_print(f"\n[SUMMARY] MEGA-FAST Enhancement Complete")
        safe_print("=" * 40)
        safe_print(f"✅ Enhanced: {enhanced_count}")
        safe_print(f"❌ Failed: {failed_count}")
        safe_print(f"📁 Category files directory: {self.categories_dir}")
        safe_print(f"⚡ Speed: MEGA-FAST mode with {self.max_concurrent} concurrent workers")
        safe_print(f"📊 Features: Comparison tables, buying guides, FAQ, SEO optimization")

    
    def enhance_category_comprehensive(self, category):
        """Comprehensive category enhancement matching the example structure - OPTIMIZED with batch AI calls"""
        category_id = category.get('categoryId')
        category_name = category.get('categoryNameCanonical', 'Unknown')
        category_level = category.get('level', 0)
        
        # Main categories (level 0) are organizational only - no comparison tables or buying guides
        is_main_category = category_level == 0
        
        # OPTIMIZATION: Use batch AI call to generate title, description, keywords, FAQ, and content in ONE call
        # This reduces API calls from 5 to 1 (80% reduction!)
        batch_data = self.enhance_category_batch_ai(category_name, category_id)
        
        # Use batch data if available, otherwise fall back to individual calls
        # Preserve original slug from category data if available
        category_slug = category.get('slug') or self.create_category_slug(category_name)
        
        if batch_data.get('title') and batch_data.get('description'):
            # Batch call succeeded - use the data
            # Generate synonyms for targetKeywords and keywords enhancement
            synonym_variations_batch = self.generate_category_synonyms(category_name)
            target_keywords_batch = [category_name]
            # Add top 5 synonym variations for scraping
            for synonym in synonym_variations_batch[:5]:
                if synonym not in target_keywords_batch:
                    target_keywords_batch.append(synonym)
            
            # Enhance keywords with synonyms from batch data
            generated_keywords_batch = batch_data.get('keywords', [category_name.lower()])
            all_keywords_batch = generated_keywords_batch.copy()
            for synonym in synonym_variations_batch[:10]:
                if not any(synonym.lower() == kw.lower() for kw in all_keywords_batch):
                    all_keywords_batch.append(synonym)
            
            enhanced_category = {
                'categoryId': category_id,
                'categoryNameCanonical': category_name,
                'slug': category_slug,
                'parentCategoryId': category.get('parentCategoryId'),
                'level': category.get('level', 0),
                'description': batch_data['description'],
                'content': batch_data.get('content', f"<div><h2>{category_name}</h2><p>Quality products</p></div>"),
                'seo': {
                    'title': batch_data['title'],
                    'description': batch_data['description'],
                    'keywords': all_keywords_batch[:20],  # Include synonyms
                    'enhancedAt': datetime.now().isoformat()
                },
                'targetKeywords': target_keywords_batch,  # For product scraping - includes synonyms
                'faq': batch_data.get('faq', []),
                'productCount': category.get('productCount', 0),
                'enhancedAt': datetime.now().isoformat()
            }
            
            enhanced_category['content'] = self._post_process_content(enhanced_category.get('content', ''))
        else:
            # Fallback to individual calls if batch failed
            safe_print(f"[FALLBACK] Using individual calls for {category_name}")
            # Generate synonyms for targetKeywords
            synonym_variations = self.generate_category_synonyms(category_name)
            target_keywords = [category_name]
            # Add top 5 synonym variations for scraping
            for synonym in synonym_variations[:5]:
                if synonym not in target_keywords:
                    target_keywords.append(synonym)
            
            enhanced_category = {
                'categoryId': category_id,
                'categoryNameCanonical': category_name,
                'slug': category_slug,
                'parentCategoryId': category.get('parentCategoryId'),
                'level': category.get('level', 0),
                'description': self.enhance_category_description(category_name, category_id),
                'content': self.generate_category_content(category_name, category_id),
                'seo': {
                    'title': self.enhance_category_title(category_name),
                    'description': self.enhance_category_description(category_name, category_id),
                    'keywords': self.enhance_category_keywords(category_name),  # Already includes synonyms
                    'enhancedAt': datetime.now().isoformat()
                },
                'targetKeywords': target_keywords,  # For product scraping - includes synonyms
                'faq': self.generate_category_faq(category_name, category_id),
                'productCount': category.get('productCount', 0),
                'enhancedAt': datetime.now().isoformat()
            }
            enhanced_category['content'] = self._post_process_content(enhanced_category.get('content', ''))
        
        # OPTIMIZED: Generate top 10 products review + comparison table + buying guide in ONE batch call (reduces from 3 to 1 API call)
        if not is_main_category:
            safe_print(f"[OPTIMIZED] Generating products content batch (Top 10 + Comparison + Buying Guide) for {category_name} (ID: {category_id})")
            products_content = self.generate_products_content_batch(category_name, category_id)
            
            if products_content:
                # Extract Top 10 products
                if 'top10Products' in products_content:
                    enhanced_category['top3Products'] = products_content['top10Products']  # Field name kept for compatibility
                    safe_print(f"[SUCCESS] Generated top3Products (Top 10) with {len(products_content['top10Products'].get('products', []))} products")
                
                # Extract comparison table
                if 'comparisonTable' in products_content:
                    enhanced_category['comparisonTable'] = products_content['comparisonTable']
                    safe_print(f"[SUCCESS] Generated comparison table for Top 10 products")
                
                # Extract buying guide
                if 'buyingGuide' in products_content:
                    enhanced_category['buyingGuide'] = products_content['buyingGuide']
                    safe_print(f"[SUCCESS] Generated buyingGuide")
            else:
                # Fallback to individual calls if batch fails
                safe_print(f"[FALLBACK] Batch failed, using individual calls for {category_name}")
                top3_products = self.generate_top3_products(category_name, category_id)
                if top3_products:
                    enhanced_category['top3Products'] = top3_products
                    comparison_table = self.generate_comparison_table_for_top10(top3_products.get('products', []), category_name)
                    if comparison_table:
                        enhanced_category['comparisonTable'] = comparison_table
                
                buying_guide = self.generate_buying_guide(category_name, category_id)
                if buying_guide:
                    enhanced_category['buyingGuide'] = buying_guide
            
            # Get parent_category_id for use in links and comparisons
            parent_category_id = category.get('parentCategoryId')
            
            # Generate subcategory comparison (e.g., Ninja vs Moulinex) - OPTIONAL (can be skipped to save API calls)
            if not self.skip_subcategory_comparisons:
                safe_print(f"[DEBUG] Generating subcategoryComparison for {category_name} (parent: {parent_category_id})")
                subcategory_comparison = self.generate_subcategory_comparison(category_name, category_id, parent_category_id)
                if subcategory_comparison:
                    enhanced_category['subcategoryComparison'] = subcategory_comparison
                    safe_print(f"[SUCCESS] Generated subcategoryComparison for {category_name}")
                else:
                    safe_print(f"[INFO] No subcategoryComparison generated for {category_name} (no suitable sibling subcategories)")
            else:
                safe_print(f"[SKIP] Skipping subcategoryComparison for {category_name} (cost optimization enabled)")
            
            # Generate internal links to sibling subcategories
            internal_links = self.generate_internal_links(category_name, category_id, parent_category_id)
            if internal_links:
                enhanced_category['internalLinks'] = internal_links
                safe_print(f"[INFO] Generated {len(internal_links)} internal links for {category_name}")
            else:
                safe_print(f"[INFO] No internal links generated for {category_name}")
            
            competitor_links = self.generate_competitor_links(category_name, category_id, parent_category_id)
            if competitor_links:
                enhanced_category['competitorLinks'] = competitor_links
                safe_print(f"[INFO] Generated {len(competitor_links)} competitor links for {category_name}")
            else:
                safe_print(f"[INFO] No competitor links generated for {category_name}")
        else:
            safe_print(f"[SKIP] Main category (level 0) - skipping top 10 products, buying guide, comparison table, and subcategory comparison for {category_name}")
        
        return enhanced_category

    def _post_process_content(self, html_content):
        """Sanitize generated HTML content (e.g., simplify Sources externes list items)."""
        if not html_content:
            return html_content

        try:
            # Ensure Sources externes list items only contain the link (remove extra descriptions)
            pattern = re.compile(r'(<li>\s*<a[^>]*>.*?</a))(?:\s*[:\-–]?[^<]*)</li>', re.IGNORECASE | re.DOTALL)
            cleaned_content = pattern.sub(lambda m: f"{m.group(1)}</li>", html_content)
            return cleaned_content
        except Exception:
            return html_content

    def _extract_category_specific_keywords(self, category_name):
        """Extract category-specific keywords (materials, features, etc.) for focused content generation"""
        category_lower = category_name.lower()
        keywords = []
        
        # Material keywords
        materials = ['acier', 'inox', 'inoxydable', 'stainless', 'steel', 'plastique', 'plastic', 
                    'verre', 'glass', 'bois', 'wood', 'cérémique', 'ceramic', 'métal', 'metal']
        for material in materials:
            if material in category_lower:
                keywords.append(material)
        
        # Feature keywords
        features = ['vitre', 'glass', 'digital', 'numérique', 'manuel', 'manual', 'double', 'dual',
                   'compact', 'xl', 'xxl', 'grande', 'large', 'petite', 'small']
        for feature in features:
            if feature in category_lower:
                keywords.append(feature)
        
        # Size/capacity keywords
        if any(word in category_lower for word in ['litre', 'l', 'ml', 'kg', 'cm', 'mm']):
            # Extract size info
            size_match = re.search(r'(\d+[-.]?\d*)\s*(?:l|litres?|ml|kg|cm|mm)', category_lower)
            if size_match:
                keywords.append(size_match.group(0))
        
        return keywords if keywords else [category_name]

    def enhance_category_batch_ai(self, category_name, category_id=None):
        """Single AI call for ALL category content - MASSIVE COST SAVINGS (reduces 5 calls to 1)"""
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        
        # Get product context for better generation
        product_context = ""
        if category_id:
            try:
                category_products_path = os.path.join("data", "indices", "category-products.json")
                if os.path.exists(category_products_path):
                    with open(category_products_path, 'r', encoding='utf-8') as f:
                        category_products = json.load(f)
                    
                    product_ids = category_products.get(str(category_id), [])
                    if product_ids:
                        products_dir = os.path.join("data", "products")
                        sample_product = None
                        for product_id in product_ids[:1]:
                            product_file = self.find_product_file(product_id, products_dir)
                            if product_file and os.path.exists(product_file):
                                try:
                                    with open(product_file, 'r', encoding='utf-8') as f:
                                        sample_product = json.load(f)
                                    break
                                except Exception:
                                    continue
                        
                        if sample_product:
                            product_context = f"Product example: {sample_product.get('name', '')[:100]}... Price: {sample_product.get('price', 'N/A')}€"
            except Exception:
                pass
        
        # Extract category-specific keywords for focused content
        category_keywords = self._extract_category_specific_keywords(category_name)
        
        # Generate synonym variations for this category
        synonym_variations = self.generate_category_synonyms(category_name)
        
        prompt = f"""Generate complete SEO content for: "{category_name}" in {language_name}

CRITICAL: CATEGORY-SPECIFIC CONTENT - DO NOT WRITE GENERIC INFORMATION
- If category mentions specific materials (e.g., "Acier inoxydable", "Inox", "Stainless steel"), focus ENTIRELY on:
  * Material-specific benefits: hygiene, durability, rust resistance, easy cleaning, food safety
  * Comparison with other materials (e.g., why stainless steel vs plastic)
  * Unique advantages of "{category_name}" specifically
- If category mentions size/capacity (e.g., "2-3 litres"), focus on that size range benefits
- If category mentions features (e.g., "avec vitre", "digital"), focus on those specific features
- DO NOT write generic product information - EVERY sentence should relate to "{category_name}" specifically

CATEGORY KEYWORDS TO EMPHASIZE: {', '.join(category_keywords) if category_keywords else category_name}

SYNONYM VARIATIONS TO INCLUDE (CRITICAL FOR SEO):
{', '.join(synonym_variations[:15]) if synonym_variations else 'None'}

REQUIREMENTS:
- Write ALL content in {language_name}
- SEO title: Maximum 60 characters, include benefit
- SEO description: Maximum 160 characters, include emoji ✅, compelling call-to-action
- Keywords: 15-20 relevant SEO keywords including:
  * SYNONYM VARIATIONS (e.g., if category is "drone grand", include: "drone grande taille", "drone grand format", "drone large")
  * LONG-TAIL KEYWORDS (e.g., "{category_name.lower()} pas cher", "{category_name.lower()} haut de gamme", "meilleur {category_name.lower()}", "comparatif {category_name.lower()}")
  * SEARCH INTENT KEYWORDS (e.g., "avis {category_name.lower()}", "{category_name.lower()} prix", "test {category_name.lower()}")
- FAQ: Exactly 11 questions people actually search on Google about "{category_name}" with helpful answers (max 50 words each)
- Content: SEO-optimized HTML (500-600 words) with proper H2, H3 structure, lists, benefits, and natural keyword integration
- CRITICAL: Naturally include synonym variations in the content (e.g., mention both "grand" and "grande taille" if applicable)
- CRITICAL: Use synonym variations in headings and body text to capture all search variations
- Add a concluding "<h3>Sources externes</h3>" section in the HTML with bullet links to the external sources you provide
- CRITICAL: Include long-tail keywords naturally throughout the content
- CRITICAL: Use proper heading hierarchy: H2 for main sections, H3 for subsections
- CRITICAL: NO comparison tables, NO product links in content
- Provide at least 2 credible external sources (Pinterest inspiration board, official guide, expert blog, etc.) with name, url, and short description in an "externalSources" array
- CRITICAL: Return ONLY valid JSON format - no markdown, no explanations
{'- Product context: ' + product_context if product_context else ''}

STRICT JSON FORMAT:
{{
  "title": "SEO title (60 chars max)",
  "description": "SEO description (160 chars max) ✅",
  "keywords": ["keyword1", "keyword2", "synonym variation 1", "synonym variation 2", "long-tail keyword 1", "long-tail keyword 2", "keyword7", "keyword8", "keyword9", "keyword10", "keyword11", "keyword12", "keyword13", "keyword14", "keyword15"],
  "faq": [
    {{"question": "Question 1 about {category_name}?", "answer": "Helpful answer (max 50 words)"}},
    {{"question": "Question 2 about {category_name}?", "answer": "Helpful answer (max 50 words)"}},
    {{"question": "Question 3 about {category_name}?", "answer": "Helpful answer (max 50 words)"}},
    {{"question": "Question 4 about {category_name}?", "answer": "Helpful answer (max 50 words)"}},
    {{"question": "Question 5 about {category_name}?", "answer": "Helpful answer (max 50 words)"}},
    {{"question": "Question 6 about {category_name}?", "answer": "Helpful answer (max 50 words)"}},
    {{"question": "Question 7 about {category_name}?", "answer": "Helpful answer (max 50 words)"}},
    {{"question": "Question 8 about {category_name}?", "answer": "Helpful answer (max 50 words)"}},
    {{"question": "Question 9 about {category_name}?", "answer": "Helpful answer (max 50 words)"}},
    {{"question": "Question 10 about {category_name}?", "answer": "Helpful answer (max 50 words)"}},
    {{"question": "Question 11 about {category_name}?", "answer": "Helpful answer (max 50 words)"}}
  ],
  "content": "<div><h2>Best {category_name}</h2><p>Discover premium {category_name.lower()}...</p><h3>Key Features</h3><ul><li>Feature 1</li><li>Feature 2</li></ul><h3>Why Choose {category_name}?</h3><p>Detailed explanation...</p></div>"
}}

RESPOND WITH ONLY THE JSON OBJECT - NO OTHER TEXT:"""
        
        # Retry up to max_retries times
        for attempt in range(self.max_retries):
            try:
                response = self.get_ai_response(prompt)
                
                import json
                clean_response = response.strip()
                if '```json' in clean_response:
                    clean_response = clean_response.replace('```json', '').replace('```', '').strip()
                elif clean_response.startswith('```'):
                    clean_response = clean_response.replace('```', '').strip()
                
                # Try to extract JSON object
                json_match = re.search(r'\{.*\}', clean_response, re.DOTALL)
                if json_match:
                    clean_response = json_match.group()
                
                data = json.loads(clean_response)
                
                # Validate required fields
                if 'title' in data and 'description' in data and 'keywords' in data:
                    # Convert FAQ format if needed
                    faq_list = []
                    if 'faq' in data:
                        if isinstance(data['faq'], list):
                            for item in data['faq']:
                                if isinstance(item, dict):
                                    # Handle both {"q": "...", "a": "..."} and {"question": "...", "answer": "..."}
                                    question = item.get('question') or item.get('q', '')
                                    answer = item.get('answer') or item.get('a', '')
                                    if question and answer:
                                        faq_list.append({'question': question, 'answer': answer})
                    
                    faq_count = len(faq_list) if faq_list else len(data.get('faq', []))
                    safe_print(f"[DEBUG] Batch AI generated {faq_count} FAQ questions for {category_name}")
                    if faq_count < 11:
                        safe_print(f"[WARNING] Expected 11 FAQs but got {faq_count} for {category_name}")
                    
                    # Enhance keywords with synonyms if not already included
                    generated_keywords = data.get('keywords', [category_name.lower()])
                    synonym_variations = self.generate_category_synonyms(category_name)
                    
                    # Merge keywords and synonyms, removing duplicates (case-insensitive)
                    all_keywords = generated_keywords.copy()
                    for synonym in synonym_variations:
                        # Check if synonym is not already in keywords (case-insensitive)
                        if not any(synonym.lower() == kw.lower() for kw in all_keywords):
                            all_keywords.append(synonym)
                    
                    # Create targetKeywords for scraping (include category name and key synonyms)
                    target_keywords = [category_name]
                    # Add top 5 synonym variations for scraping
                    for synonym in synonym_variations[:5]:
                        if synonym not in target_keywords:
                            target_keywords.append(synonym)
                    
                    return {
                        'title': data.get('title', f"{category_name} - Best Quality"),
                        'description': data.get('description', f"{category_name} ✅ Premium Quality"),
                        'keywords': all_keywords[:20],  # Limit to 20 keywords including synonyms
                        'targetKeywords': target_keywords,  # For product scraping - includes synonyms
                        'faq': faq_list if faq_list else data.get('faq', []),
                        'content': data.get('content', f"<div><h2>{category_name}</h2><p>Quality products</p></div>")
                    }
                
                safe_print(f"[RETRY {attempt + 1}/{self.max_retries}] Invalid JSON format for batch AI, retrying...")
                if attempt < self.max_retries - 1:
                    time.sleep(0.5)
                
            except Exception as e:
                safe_print(f"[RETRY {attempt + 1}/{self.max_retries}] Batch AI parsing failed: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(0.5)
        
        # Fallback to individual calls if batch fails
        safe_print(f"[FALLBACK] Batch AI failed, using individual calls for {category_name}")
        return {
            'title': None,  # Will trigger individual call
            'description': None,
            'keywords': None,
            'faq': None,
            'content': None
        }


    def generate_comparison_table_for_top10(self, products_list, category_name):
        """Generate a quick comparison table for Top 10 products"""
        if not products_list or len(products_list) == 0:
            return None
        
        try:
            # Extract key specifications from products
            prompt = f"""Create a concise comparison table for the Top {len(products_list)} {category_name} products.

PRODUCTS DATA:
{json.dumps(products_list, ensure_ascii=False, indent=2)}

REQUIREMENTS:
- Write in {self.language_map.get(self.output_language, self.output_language.title())}
- Create a comparison table with key features/specifications
- Include: Rank, Product Name, Price, Rating, Key Feature 1, Key Feature 2, Key Feature 3
- Keep it concise - focus on differentiating factors
- Return JSON format with "title" and "table" fields
- Table should be an array of objects with columns as keys

EXAMPLE:
{{
  "title": "Comparaison rapide des {len(products_list)} meilleurs {category_name}",
  "table": [
    {{
      "rank": 1,
      "name": "Product Name",
      "price": "139.0€",
      "rating": "4.6/5",
      "feature1": "Capacité 6L",
      "feature2": "Puissance 2000W",
      "feature3": "Numérique"
    }}
  ]
}}

RESPOND WITH ONLY THE JSON OBJECT - NO OTHER TEXT:"""
            
            response = self.get_ai_response(prompt)
            parsed = self.parse_json_response(response, expected_keys=['table'])
            if parsed:
                return parsed
        except Exception as e:
            safe_print(f"[ERROR] Failed to generate comparison table: {e}")
        
        return None
    
    def generate_products_content_batch(self, category_name, category_id=None):
        """OPTIMIZED: Generate Top 10 products review + comparison table + buying guide in ONE API call"""
        safe_print(f"[OPTIMIZATION] Generating products content batch for {category_name} (ID: {category_id})")
        
        if not category_id:
            return None
            
        try:
            # Load product data (same as generate_top3_products)
            category_products_path = os.path.join("data", "indices", "category-products.json")
            if not os.path.exists(category_products_path):
                return None
                
            with open(category_products_path, 'r', encoding='utf-8') as f:
                category_products = json.load(f)
            
            product_ids = category_products.get(str(category_id), [])
            if not product_ids:
                return None
            
            # Get product data for filtering
            products_dir = os.path.join("data", "products")
            all_products_data = []
            
            for product_id in product_ids[:40]:
                product_file = self.find_product_file(product_id, products_dir)
                if product_file and os.path.exists(product_file):
                    try:
                        with open(product_file, 'r', encoding='utf-8') as f:
                            product_data = json.load(f)
                        all_products_data.append(product_data)
                    except Exception:
                        continue
            
            if not all_products_data:
                return None
            
            # Filter out accessories
            category_keywords = self._extract_main_product_keywords(category_name)
            products_data = self._filter_main_products(all_products_data, category_keywords, category_name)
            
            if not products_data:
                return None
            
            # Calculate prices for all products
            product_prices = []
            for product in products_data:
                price_str = product.get('price', '0')
                price = safe_float(price_str, 0)
                product_prices.append((product, price))
            
            # Sort by price to find the price range
            product_prices.sort(key=lambda x: x[1], reverse=True)
            
            # PRIORITIZE by: Review count (50%), Price (30%), Rating (20%)
            # Don't exclude expensive products - prioritize by reviews and price
            def calculate_score(product_price_tuple):
                product, price = product_price_tuple
                review_count = product.get('amazonReviewCount', product.get('review_count', product.get('reviews', {}).get('totalReviews', 0)))
                rating = product.get('amazonRating', product.get('rating', 0))
                
                # Normalize values for scoring across all products
                max_price = max([p[1] for p in product_prices]) if product_prices else price
                max_reviews = max([p[0].get('amazonReviewCount', p[0].get('review_count', p[0].get('reviews', {}).get('totalReviews', 0))) for p in product_prices]) if product_prices else review_count
                max_rating = 5.0
                
                # Prioritize reviews (50%), then price (30%), then rating (20%)
                review_score = (review_count / max_reviews) * 0.5 if max_reviews > 0 else 0
                price_score = (price / max_price) * 0.3 if max_price > 0 else 0
                rating_score = (rating / max_rating) * 0.2 if max_rating > 0 else 0
                
                return review_score + price_score + rating_score
            
            # Sort by score (highest first) - prioritizing reviews and price
            product_prices.sort(key=calculate_score, reverse=True)
            
            # Extract just the products (without prices) - take top 10
            products_data = [p[0] for p in product_prices[:10]]
            
            if not products_data:
                return None
            
            # Extract specifications (pass list and category_name as required by method signature)
            extracted_specs = self._extract_product_specifications(products_data, category_name)
            
            # Prepare product data for AI
            products_for_ai = [{
                'name': p.get('name', ''),
                'price': p.get('price', 'Price not available') if p.get('price') and 'not available' not in str(p.get('price', '')).lower() else 'Price not available',
                'rating': p.get('amazonRating', p.get('rating', 0)),
                'description': p.get('description', ''),
                'shortDescription': p.get('shortDescription', ''),
                'slug': p.get('slug', ''),
                'images': p.get('images', []),
                'brand': p.get('brand', ''),
                'originalName': p.get('originalName', p.get('name', '')),
                'specifications': p.get('specifications', {}),
                'features': p.get('features', []),
                'amazonUrl': p.get('amazonUrl', ''),
                'amazonReviewCount': p.get('amazonReviewCount', 0),
                'extractedSpecs': extracted_specs[i] if i < len(extracted_specs) else {}
            } for i, p in enumerate(products_data)]
            
            # Get product context for buying guide
            product_context = ""
            if products_data:
                sample_product = products_data[0]
                product_context = f"Product example: {sample_product.get('name', '')[:100]}... Price: {sample_product.get('price', 'N/A')}€"
            
            keywords = self.get_product_keywords()
            category_keywords_for_content = self._extract_category_specific_keywords(category_name)
            
            # Generate synonym variations for this category
            synonym_variations = self.generate_category_synonyms(category_name)
            
            # MEGA-BATCH PROMPT: Top 10 + Comparison Table + Buying Guide
            prompt = f"""Generate complete product content for: "{category_name}" in {self.language_map.get(self.output_language, self.output_language.title())}

🔴 CRITICAL RANKING INFORMATION:
- Products are PRE-SORTED by composite score (price 30% + review count 40% + rating 30%)
- Products are filtered to exclude accessories and the absolute most expensive (top 10%)
- Product #1 in the list has the BEST overall value/quality score, Product #2 has the second best, etc.
- You MUST respect this ranking order - products are already ranked by optimal value (high price but not the most expensive, many reviews, high ratings)
- Focus on highlighting why each product is ranked at its position based on the composite score

SYNONYM VARIATIONS TO USE (CRITICAL FOR SEO):
{', '.join(synonym_variations[:15]) if synonym_variations else 'None'}

IMPORTANT: Naturally include these synonym variations in your content to capture all search variations.
For example, if category is "drone grand", mention both "grand" and "grande taille" in the content.

PRODUCTS DATA (ONLY USE THESE {len(products_data)} PRODUCTS):
{json.dumps(products_for_ai, ensure_ascii=False, indent=2)}

REQUIREMENTS - GENERATE ALL THREE SECTIONS:

=== SECTION 1: TOP 10 PRODUCTS REVIEW ===
- Title MUST use exact category name "{category_name}" (e.g., "Avis, tests : les meilleurs {category_name}" for French)
- Create Top 10 products review with detailed reviews for each product (ranked from best to 10th)
- Include ALL {len(products_data)} products provided - DO NOT INVENT PRODUCTS
- REWRITE PRODUCT TITLES: Make shorter (max 8-10 words), more appealing, highlight key benefits. Keep brand and main product type.
- Write EXACTLY ONE SENTENCE for each review, highlighting unique selling points and why the product has its rank. Keep the sentence specific and avoid repetitive text.
- CATEGORY-SPECIFIC: Focus on EXACT category "{category_name}". If category mentions materials, features, sizes, focus on those specific aspects.
- For each product: include "pros" array (3-5 points) and "cons" array (2-4 points)
- Use actual product images from images array (first image)
- Format prices with {self.country_config.get('currency', 'EUR')} symbol
- If price is "Price not available", use appropriate message in target language

=== SECTION 2: COMPARISON TABLE ===
- Create concise comparison table with key features/specifications
- Include: Rank, Product Name, Price, Rating, Key Feature 1, Key Feature 2, Key Feature 3
- Focus on differentiating factors

=== SECTION 3: BUYING GUIDE ===
- Create exactly 5 sections with practical advice
- Each section: clear heading + helpful content (max 80 words)
- Focus on key features buyers should consider
- Include specific recommendations and tips
- Consider keywords: {', '.join(keywords[:2])}
{'- Product context: ' + product_context if product_context else ''}

STRICT JSON FORMAT REQUIRED:
{{
  "top10Products": {{
    "title": "Avis, tests : les meilleurs {category_name}",
    "products": [
      {{
        "rank": 1,
        "name": "Rewritten Product Name (short, appealing)",
        "price": "139.0€",
        "rating": "4.6/5",
        "image": "https://product-image-url.jpg",
        "amazonUrl": "https://{self.amazon_domain}/dp/XXXXXXXXXX/?tag={self.affiliate_tag}",
        "review": "Single-sentence review highlighting {category_name} specific benefits and ranking rationale.",
        "pros": ["Point fort 1", "Point fort 2", "Point fort 3"],
        "cons": ["Point faible 1", "Point faible 2"]
      }}
    ]
  }},
  "comparisonTable": {{
    "title": "Comparaison rapide des {len(products_data)} meilleurs {category_name}",
    "table": [
      {{
        "rank": 1,
        "name": "Product Name",
        "price": "139.0€",
        "rating": "4.6/5",
        "feature1": "Key Feature 1",
        "feature2": "Key Feature 2",
        "feature3": "Key Feature 3"
      }}
    ]
  }},
  "buyingGuide": {{
    "title": "Guide d'Achat : Comment choisir le meilleur {category_name} ?",
    "sections": [
      {{
        "heading": "1. Function/Feature",
        "content": "Detailed explanation and recommendation (max 80 words)..."
      }},
      {{
        "heading": "2. Important Aspect",
        "content": "Practical advice and tips (max 80 words)..."
      }},
      {{
        "heading": "3. Third Key Point",
        "content": "Important considerations (max 80 words)..."
      }},
      {{
        "heading": "4. Fourth Essential Factor",
        "content": "Critical advice (max 80 words)..."
      }},
      {{
        "heading": "5. Final Recommendation",
        "content": "Summary and final buying tips (max 80 words)..."
      }}
    ]
  }}
}}

CRITICAL: Return ONLY valid JSON object - no markdown, no explanations. All three sections must be present.

RESPOND WITH ONLY THE JSON OBJECT - NO OTHER TEXT:"""
            
            # Retry up to max_retries times
            for attempt in range(self.max_retries):
                try:
                    response = self.get_ai_response(prompt)
                    
                    # Parse JSON
                    parsed = self.parse_json_response(response, expected_keys=['top10Products', 'comparisonTable', 'buyingGuide'])
                    if parsed:
                        # Match products with actual data to ensure correct amazonUrl
                        if 'top10Products' in parsed and 'products' in parsed['top10Products']:
                            parsed['top10Products'] = self._match_top3_with_product_data(
                                parsed['top10Products'], products_data
                            )
                        return parsed
                    
                    safe_print(f"[RETRY {attempt + 1}/{self.max_retries}] Invalid JSON format for products content batch, retrying...")
                    if attempt < self.max_retries - 1:
                        time.sleep(0.5)
                    
                except Exception as e:
                    safe_print(f"[ERROR] Products content batch generation failed: {e}")
                    if attempt == self.max_retries - 1:
                        return None
            
        except Exception as e:
            safe_print(f"[ERROR] Failed to generate products content batch: {e}")
        
        return None
    
    def generate_top3_products(self, category_name, category_id=None):
        """Generate Top 10 products review for a category (subcategories only)"""
        safe_print(f"[DEBUG] generate_top10_products called with category_id: {category_id}")
        if not category_id:
            safe_print(f"[DEBUG] No category_id provided, returning None")
            return None
            
        try:
            # Load category-products mapping
            category_products_path = os.path.join("data", "indices", "category-products.json")
            if not os.path.exists(category_products_path):
                safe_print(f"[DEBUG] category-products.json not found")
                return None
                
            with open(category_products_path, 'r', encoding='utf-8') as f:
                category_products = json.load(f)
            
            product_ids = category_products.get(str(category_id), [])
            safe_print(f"[DEBUG] Found {len(product_ids)} products for category_id {category_id}")
            if not product_ids:
                safe_print(f"[DEBUG] No products found for category_id {category_id}")
                return None
            
            # Get product data for filtering (load more products to filter out accessories)
            products_dir = os.path.join("data", "products")
            all_products_data = []
            
            # Load up to 40 products initially to have enough to filter (need more for Top 10)
            for product_id in product_ids[:40]:
                product_file = self.find_product_file(product_id, products_dir)
                if product_file and os.path.exists(product_file):
                    try:
                        with open(product_file, 'r', encoding='utf-8') as f:
                            product_data = json.load(f)
                        all_products_data.append(product_data)
                    except Exception:
                        continue
            
            if not all_products_data:
                safe_print(f"[WARNING] No product data found for top 7 review")
                return None
            
            # Filter out accessories and non-main products
            # Extract the main product keyword from category name (e.g., "Makita Boormachines" -> "boormachines")
            category_keywords = self._extract_main_product_keywords(category_name)
            products_data = self._filter_main_products(all_products_data, category_keywords, category_name)
            
            if not products_data:
                safe_print(f"[WARNING] No main products found after filtering accessories")
                return None
            
            # Calculate prices for all products
            product_prices = []
            for product in products_data:
                price_str = product.get('price', '0')
                price = safe_float(price_str, 0)
                product_prices.append((product, price))
            
            # Sort by price to find the price range
            product_prices.sort(key=lambda x: x[1], reverse=True)
            
            # Strategy: Prioritize "almost the most expensive" products
            # Exclude the top 10% most expensive, then take from the remaining high-value products
            total_products = len(product_prices)
            exclude_top_count = max(1, int(total_products * 0.1))  # Exclude top 10%
            
            # Get products excluding the absolute most expensive
            products_to_rank = product_prices[exclude_top_count:]
            
            if not products_to_rank:
                # If we don't have enough products, use all products
                products_to_rank = product_prices
            
            # Sort by a combination of factors:
            # 1. Price (high but not the highest) - weight: 0.3
            # 2. Review count - weight: 0.4
            # 3. Rating - weight: 0.3
            # This prioritizes products that are expensive, have many reviews, and high ratings
            def calculate_score(product_price_tuple):
                product, price = product_price_tuple
                review_count = product.get('amazonReviewCount', product.get('review_count', product.get('reviews', {}).get('totalReviews', 0)))
                rating = product.get('amazonRating', product.get('rating', 0))
                
                # Normalize values for scoring (price in 0-1 range, review_count in 0-1 range, rating in 0-1 range)
                max_price = max([p[1] for p in products_to_rank]) if products_to_rank else price
                max_reviews = max([p[0].get('amazonReviewCount', p[0].get('review_count', p[0].get('reviews', {}).get('totalReviews', 0))) for p in products_to_rank]) if products_to_rank else review_count
                max_rating = 5.0  # Ratings are typically out of 5
                
                price_score = (price / max_price) * 0.3 if max_price > 0 else 0
                review_score = (review_count / max_reviews) * 0.4 if max_reviews > 0 else 0
                rating_score = (rating / max_rating) * 0.3 if max_rating > 0 else 0
                
                return price_score + review_score + rating_score
            
            products_to_rank.sort(key=calculate_score, reverse=True)
            
            # Extract just the products (without prices)
            products_data = [p[0] for p in products_to_rank]
            
            safe_print(f"[INFO] Sorted {len(products_data)} products by composite score (price {0.3*100}% + reviews {0.4*100}% + rating {0.3*100}%), excluding top {exclude_top_count} most expensive")
            
            # Take only top 10 after filtering and sorting (changed to Top 10 for better SEO)
            products_data = products_data[:10]
            
            if len(products_data) < 10:
                safe_print(f"[WARNING] Only found {len(products_data)} valid main products after filtering accessories. Using available products.")
            
            if not products_data:
                safe_print(f"[WARNING] No main products found after filtering accessories")
                return None
            
            safe_print(f"[INFO] Filtered to {len(products_data)} main products (excluded accessories) for top 10 review")
            
            # Extract real specifications from product data
            extracted_specs = self._extract_product_specifications(products_data, category_name)
            
            # Generate Top 10 products review using AI with real product data (changed to Top 10 for better SEO)
            prompt = f"""Create a Top 10 products review for the {len(products_data)} available {category_name} products.

🔴 CRITICAL RANKING INFORMATION:
- Products are PRE-SORTED by composite score (price 30% + review count 40% + rating 30%)
- Products are filtered to exclude accessories and the absolute most expensive (top 10%)
- Product #1 in the list has the BEST overall value/quality score, Product #2 has the second best, etc.
- You MUST respect this ranking order - products are already ranked by optimal value (high price but not the most expensive, many reviews, high ratings)
- Focus on highlighting why each product is ranked at its position based on the composite score

PRODUCTS DATA (ONLY USE THESE {len(products_data)} PRODUCTS - DO NOT INVENT ANY ADDITIONAL PRODUCTS):
{json.dumps([{
    'name': p.get('name', ''),
    'price': p.get('price', 'Price not available') if p.get('price') and 'not available' not in str(p.get('price', '')).lower() else 'Price not available',
    'rating': p.get('amazonRating', p.get('rating', 0)),
    'description': p.get('description', ''),
    'shortDescription': p.get('shortDescription', ''),
    'slug': p.get('slug', ''),
    'images': p.get('images', []),
    'brand': p.get('brand', ''),
    'originalName': p.get('originalName', p.get('name', '')),
    'specifications': p.get('specifications', {}),
    'features': p.get('features', []),
    'amazonUrl': p.get('amazonUrl', ''),
    'amazonReviewCount': p.get('amazonReviewCount', 0),
    'extractedSpecs': extracted_specs[i] if i < len(extracted_specs) else {}
} for i, p in enumerate(products_data)], ensure_ascii=False, indent=2)}

REQUIREMENTS:
- Write in {self.language_map.get(self.output_language, self.output_language.title())}
- CRITICAL: The title MUST use the exact category name "{category_name}" (e.g., "Avis, tests : les meilleurs {category_name}" for French)
- CRITICAL: ONLY select actual {category_name} products - EXCLUDE accessories, spare parts, replacement parts, or complementary products
- CRITICAL: DO NOT include products with words like "accessoires", "accessories", "pièces", "parts", "kit", "set" (unless the main product itself)
- CRITICAL: ONLY include products that are the main product type "{category_name}" itself (e.g., if category is "Airfryer", only include actual airfryer appliances, NOT accessories for airfryers)
- Create a Top 10 products review with detailed reviews for each product (ranked from best to 10th best)
- Include ALL {len(products_data)} products provided above - DO NOT INVENT OR ADD ANY OTHER PRODUCTS
- Each product must be UNIQUE - do not repeat the same product multiple times
- Rank the provided products by value/quality (rank 1 = BEST CHOICE, rank 2 = second best, rank 3 = third best, ..., rank 10 = tenth best)
- CRITICAL: Include exactly 10 products if {len(products_data)} >= 10, otherwise include all available products
- CRITICAL: REWRITE PRODUCT TITLES - Make each product name shorter (maximum 8-10 words), more appealing, and highlight key benefits or features. Keep the brand name and main product type, but remove redundant information, model numbers (unless essential), and make it more sales-focused and compelling. Example: "NK Friteuse Digital sans huile 2L - Friteuse à air chaud, Facile à utiliser, 6 Programmes..." becomes "NK Friteuse Digital 2L - Sans Huile, 6 Programmes"
- CRITICAL: Write EXACTLY ONE SENTENCE for each review, highlighting unique selling points and why it's ranked at that position. Keep the sentence specific to the product and avoid generic wording.
- CRITICAL: CATEGORY-SPECIFIC CONTENT - Focus the reviews on the EXACT category "{category_name}". If the category mentions specific materials (e.g., "Acier inoxydable", "Inox", "Stainless steel"), emphasize those material benefits (hygiene, durability, rust resistance, easy cleaning). If it mentions features, sizes, or types, focus on those specific aspects. DO NOT write generic product information - be specific to "{category_name}".
- For each product, include a "pros" array (3-5 positive points with bullet format) and a "cons" array (2-4 negative points with bullet format)
- Pros should highlight key strengths, features, and advantages specific to the category
- Cons should mention limitations, drawbacks, or areas where the product could be better
- Use the actual product images from the images array (first image)
- CRITICAL: Include ONLY amazonUrl from product data (NO productUrl - we don't have product pages anymore)
- CRITICAL: Return ONLY valid JSON format - no markdown, no explanations
- CRITICAL: Format prices with {self.country_config.get('currency', 'EUR')} symbol (e.g., "190.0€" for EUR, "$190.0" for USD, "190.0 zł" for PLN, "190.0 kr" for SEK)
- CRITICAL: If price is "Price not available", use appropriate message in target language (e.g., "Prix sur demande" for French, "Preis auf Anfrage" for German)

EXAMPLE STRUCTURE:
{{
  "title": "Avis, tests : les meilleurs {category_name}",
  "products": [
    {{
      "rank": 1,
      "name": "Actual Product Name from data",
      "price": "139.0€",
      "rating": "4.6/5",
      "image": "https://actual-product-image-url.jpg",
      "amazonUrl": "https://{self.amazon_domain}/dp/XXXXXXXXXX/?tag={self.affiliate_tag}",
      "review": "Single-sentence review highlighting \"{category_name}\" specific benefits and explaining why it's ranked #1.",
      "pros": [
        "Point fort 1 du produit (ex: Performance exceptionnelle)",
        "Point fort 2 (ex: Design moderne et élégant)",
        "Point fort 3 (ex: Excellent rapport qualité-prix)",
        "Point fort 4 (ex: Facilité d'utilisation)"
      ],
      "cons": [
        "Point faible 1 (ex: Prix légèrement élevé)",
        "Point faible 2 (ex: Certaines fonctionnalités manquantes)"
      ]
    }},
    {{
      "rank": 2,
      "name": "Second Product Name from data",
      "price": "54.0€",
      "rating": "4.2/5",
      "image": "https://second-product-image-url.jpg",
      "amazonUrl": "https://{self.amazon_domain}/dp/YYYYYYYYYY/?tag={self.affiliate_tag}",
      "review": "Single-sentence review highlighting \"{category_name}\" specific benefits and explaining why it's ranked #2.",
      "pros": ["Point fort 1", "Point fort 2", "Point fort 3"],
      "cons": ["Point faible 1", "Point faible 2"]
    }},
    {{
      "rank": 3,
      "name": "Third Product Name from data",
      "price": "74.0€",
      "rating": "4.3/5",
      "image": "https://third-product-image-url.jpg",
      "amazonUrl": "https://{self.amazon_domain}/dp/ZZZZZZZZZZ/?tag={self.affiliate_tag}",
      "review": "Single-sentence review highlighting \"{category_name}\" specific benefits and explaining why it's ranked #3.",
      "pros": ["Point fort 1", "Point fort 2", "Point fort 3"],
      "cons": ["Point faible 1", "Point faible 2"]
    }},
    {{
      "rank": 4,
      "name": "Fourth Product Name from data",
      "price": "89.0€",
      "rating": "4.1/5",
      "image": "https://fourth-product-image-url.jpg",
      "amazonUrl": "https://{self.amazon_domain}/dp/AAAAAAAAAA/?tag={self.affiliate_tag}",
      "review": "Single-sentence review highlighting \"{category_name}\" specific benefits and explaining why it's ranked #4.",
      "pros": ["Point fort 1", "Point fort 2", "Point fort 3"],
      "cons": ["Point faible 1", "Point faible 2"]
    }},
    {{
      "rank": 5,
      "name": "Fifth Product Name from data",
      "price": "99.0€",
      "rating": "4.0/5",
      "image": "https://fifth-product-image-url.jpg",
      "amazonUrl": "https://{self.amazon_domain}/dp/BBBBBBBBBB/?tag={self.affiliate_tag}",
      "review": "Single-sentence review highlighting \"{category_name}\" specific benefits and explaining why it's ranked #5.",
      "pros": ["Point fort 1", "Point fort 2", "Point fort 3"],
      "cons": ["Point faible 1", "Point faible 2"]
    }},
    {{
      "rank": 6,
      "name": "Sixth Product Name from data",
      "price": "109.0€",
      "rating": "3.9/5",
      "image": "https://sixth-product-image-url.jpg",
      "amazonUrl": "https://{self.amazon_domain}/dp/CCCCCCCCCC/?tag={self.affiliate_tag}",
      "review": "Single-sentence review highlighting \"{category_name}\" specific benefits and explaining why it's ranked #6.",
      "pros": ["Point fort 1", "Point fort 2", "Point fort 3"],
      "cons": ["Point faible 1", "Point faible 2"]
    }},
    {{
      "rank": 7,
      "name": "Seventh Product Name from data",
      "price": "119.0€",
      "rating": "3.8/5",
      "image": "https://seventh-product-image-url.jpg",
      "amazonUrl": "https://{self.amazon_domain}/dp/DDDDDDDDDD/?tag={self.affiliate_tag}",
      "review": "Single-sentence review highlighting \"{category_name}\" specific benefits and explaining why it's ranked #7.",
      "pros": ["Point fort 1", "Point fort 2", "Point fort 3"],
      "cons": ["Point faible 1", "Point faible 2"]
    }},
    {{
      "rank": 8,
      "name": "Eighth Product Name from data",
      "price": "129.0€",
      "rating": "3.7/5",
      "image": "https://eighth-product-image-url.jpg",
      "amazonUrl": "https://{self.amazon_domain}/dp/EEEEEEEEEE/?tag={self.affiliate_tag}",
      "review": "Single-sentence review highlighting \"{category_name}\" specific benefits and explaining why it's ranked #8.",
      "pros": ["Point fort 1", "Point fort 2", "Point fort 3"],
      "cons": ["Point faible 1", "Point faible 2"]
    }},
    {{
      "rank": 9,
      "name": "Ninth Product Name from data",
      "price": "139.0€",
      "rating": "3.6/5",
      "image": "https://ninth-product-image-url.jpg",
      "amazonUrl": "https://{self.amazon_domain}/dp/FFFFFFFFFF/?tag={self.affiliate_tag}",
      "review": "Single-sentence review highlighting \"{category_name}\" specific benefits and explaining why it's ranked #9.",
      "pros": ["Point fort 1", "Point fort 2", "Point fort 3"],
      "cons": ["Point faible 1", "Point faible 2"]
    }},
    {{
      "rank": 10,
      "name": "Tenth Product Name from data",
      "price": "149.0€",
      "rating": "3.5/5",
      "image": "https://tenth-product-image-url.jpg",
      "amazonUrl": "https://{self.amazon_domain}/dp/GGGGGGGGGG/?tag={self.affiliate_tag}",
      "review": "Single-sentence review highlighting \"{category_name}\" specific benefits and explaining why it's ranked #10.",
      "pros": ["Point fort 1", "Point fort 2", "Point fort 3"],
      "cons": ["Point faible 1", "Point faible 2"]
    }}
  ]
}}

CRITICAL: Each review must be EXACTLY ONE SENTENCE, highlighting unique features and benefits specific to "{category_name}" and why the product holds its ranking. Avoid repetitive or generic statements. Use information from the product data provided.

RESPOND WITH ONLY THE JSON OBJECT - NO OTHER TEXT:"""
            
            # Retry up to max_retries times to get valid JSON
            for attempt in range(self.max_retries):
                try:
                    response = self.get_ai_response(prompt)
                    
                    # Use robust JSON parsing
                    parsed = self.parse_json_response(response, expected_keys=['products'])
                    if parsed:
                        # Match AI-generated products with actual product data to ensure amazonUrl and correct data
                        parsed = self._match_top3_with_product_data(parsed, products_data)
                        return parsed
                    
                    safe_print(f"[RETRY {attempt + 1}/{self.max_retries}] Invalid JSON format for top 10 products, retrying...")
                    if attempt < self.max_retries - 1:
                        time.sleep(0.5)
                    
                except Exception as e:
                    safe_print(f"[ERROR] Top 10 products generation failed for {category_name}: {e}")
                    if attempt == self.max_retries - 1:  # Last attempt
                        return None
            
        except Exception as e:
            safe_print(f"[ERROR] Failed to load products for top 10 review: {e}")
        
        return None
    
    def _extract_main_product_keywords(self, category_name):
        """Extract main product keywords from category name for filtering"""
        # Convert category name to lowercase for matching
        category_lower = category_name.lower()
        
        # Common product types to extract
        # Remove common qualifiers like capacity, size, material, etc.
        keywords = []
        
        # Split category name and extract meaningful words
        words = category_lower.split()
        
        # Remove common qualifiers (articles, prepositions, price/quality indicators, sizes)
        # Added Dutch qualifiers
        qualifiers = ['par', 'pour', 'avec', 'sans', 'de', 'à', 'le', 'la', 'les', 'des', 'du', 'd',
                     'pas', 'cher', 'haut', 'gamme', 'milieu', 'entrée', 'premium', 'luxe',
                     'op', 'voor', 'met', 'zonder', 'van', 'tussen', 'en', 'de', 'het', 'een',
                     'xl', 'xxl', 'mini', 'compact', 'grande', 'petite', 'grand', 'petit',
                     'litres', 'litre', 'l', 'ml', 'kg', 'g', 'cm', 'mm', 'm',
                     '2-3', '3-4', '4-5', '5-6', '6-7', '7-8', '8-9', '9-10', '10-11', '11-12',
                     'personnes', 'personne', 'people', 'person', 'minder', 'dan', 'meer', 'dan',
                     'entre', 'tussen', 'moins', 'de', 'plus', 'de', 'euros', 'euro']
        
        # Extract main product keywords (usually first 2-3 words before qualifiers)
        for word in words:
            if word not in qualifiers and len(word) > 2:
                keywords.append(word)
                if len(keywords) >= 3:  # Get first 3 meaningful words
                    break
        
        return keywords if keywords else [category_lower.split()[0]] if category_lower.split() else []
    
    def _extract_brand_tokens(self, name):
        """Extract likely brand tokens from a category or product name for competitor linking"""
        if not name:
            return set()
        
        # Words to ignore (generic product/attribute terms)
        generic_terms = {
            'airfryer', 'friteuse', 'friteuses', 'chaise', 'chaises', 'table',
            'tables', 'canapé', 'canapés', 'sofa', 'sofas', 'par', 'pour',
            'avec', 'sans', 'type', 'taille', 'format', 'modèle', 'modele',
            'modèles', 'modeles', 'collection', 'collections', 'usage',
            'usages', 'prix', 'pas', 'cher', 'haut', 'milieu', 'gamme',
            'couleur', 'couleurs', 'design', 'style', 'noir', 'blanc', 'acier',
            'inox', 'inoxydable', 'stainless', 'steel', 'familial', 'compact',
            'xl', 'xxl', 'mini', 'smart', 'connectée', 'connecte', 'connectée',
            'connecte', 'premium', 'pro', 'plus', 'ultra', 'digital', 'numérique',
            'numerique', 'verre', 'glass', 'bois', 'wood', 'plastique', 'plastic',
            'accessoire', 'accessoires', 'kit', 'set', 'bundle',
            'visiter', 'boutique', 'store', 'magasin', 'shop', 'official'
        }
        
        tokens = set()
        # Split on spaces, hyphens, slashes
        words = re.split(r'[\s\-/]+', name)
        for word in words:
            clean = word.strip()
            if not clean:
                continue
            clean_lower = clean.lower()
            
            # Skip numeric values or generic terms
            if clean_lower in generic_terms:
                continue
            if any(char.isdigit() for char in clean_lower):
                continue
            
            # Consider words with capital letters or fully uppercase as potential brands
            is_capitalized = clean[0].isupper()
            is_all_caps = clean.isupper()
            has_internal_caps = any(ch.isupper() for ch in clean[1:])
            
            if is_capitalized or is_all_caps or has_internal_caps:
                tokens.add(clean_lower)
        
        return tokens
    
    def _filter_main_products(self, products_data, category_keywords, category_name):
        """Filter out accessories and keep only main products"""
        # Keywords that indicate accessories (in multiple languages) - expanded list
        accessory_keywords = [
            'accessoires', 'accessories', 'accessoire', 'accessory',
            'pièces', 'pieces', 'pièce', 'piece', 'parts', 'part',
            'kit', 'kits', 'set', 'sets', 'ensemble', 'ensembles',
            'remplacement', 'replacement', 'spare', 'réservoir', 'reservoir',
            'panier', 'paniers', 'basket', 'baskets', 'grille', 'grilles',
            'papier', 'paper', 'couvercle', 'cover', 'fond', 'bottom',
            'support', 'supports', 'stand', 'stands', 'plateau', 'tray',
            'câble', 'cable', 'fil', 'wire', 'adaptateur', 'adapter',
            'étui', 'case', 'housse', 'cover', 'protection', 'protection',
            # Dutch accessory keywords
            'onderdelen', 'onderdelen', 'onderdel', 'onderdel',
            'opzetstuk', 'opzetstukken', 'opzetstukken',
            'boorset', 'borensets', 'boorsets', 'borensets',
            'bitset', 'bitsets', 'bit set', 'bit sets',
            'boorkop', 'boorkoppen', 'chuck', 'chucks',
            'accu', 'accu\'s', 'batterij', 'batterijen', 'battery', 'batteries',
            'oplader', 'opladers', 'charger', 'chargers',
            'koffer', 'koffers', 'tas', 'tassen', 'case', 'cases',
            'verlengstuk', 'verlengstukken', 'extension', 'extensions',
            'statieven', 'statief', 'stand', 'stands',
            # Additional accessory indicators
            'bit', 'bits', 'boor', 'boren', 'drill bit', 'drill bits',
            'mand', 'manden', 'mandje', 'mandjes',
            'stuk', 'stukken', 'part', 'parts'
        ]
        
        # Main product type keywords (what we're actually looking for)
        # Extract the main product type from category name (e.g., "boormachine", "perceuse", "drill")
        main_product_types = []
        category_lower = category_name.lower()
        
        # Common product type patterns
        product_type_patterns = [
            'boormachine', 'boormachines', 'perceuse', 'perceuses', 'drill', 'drills',
            'friteuse', 'friteuses', 'airfryer', 'air fryer', 'air fryers',
            'chaise', 'chaises', 'chair', 'chairs',
            'table', 'tables', 'canapé', 'canapés', 'sofa', 'sofas'
        ]
        
        # Check category name for main product type
        for pattern in product_type_patterns:
            if pattern in category_lower:
                main_product_types.append(pattern)
                # Also add singular/plural variations
                if pattern.endswith('s'):
                    main_product_types.append(pattern[:-1])
                else:
                    main_product_types.append(pattern + 's')
                break
        
        # If no pattern found, use category keywords as fallback
        if not main_product_types:
            main_product_types = category_keywords
        
        filtered_products = []
        
        # Detect if the category name includes a specific brand (e.g., "Makita")
        brand_tokens = self._extract_brand_tokens(category_name)
        has_brand_constraint = len(brand_tokens) > 0
        
        for product in products_data:
            product_name = product.get('name', '').lower()
            product_description = (product.get('description', '') + ' ' + product.get('shortDescription', '')).lower()
            
            # STRICT FILTERING: Check if product name contains accessory keywords
            # If it does, exclude it UNLESS it also contains a main product type word
            is_accessory = False
            for keyword in accessory_keywords:
                if keyword in product_name:
                    # Check if it also contains a main product type (e.g., "boormachine set" vs "boorset")
                    has_main_product_type = any(main_type in product_name for main_type in main_product_types if len(main_type) > 3)
                    if not has_main_product_type:
                        is_accessory = True
                        safe_print(f"[FILTER] Excluding accessory: {product.get('name', '')[:60]}... (keyword: {keyword}, no main product type)")
                        break
            
            if is_accessory:
                continue
            
            # RELAXED: Check if product name or description contains main product type
            # But don't exclude if it doesn't - prioritize by reviews/price instead
            has_main_product_type = any(main_type in product_name for main_type in main_product_types if len(main_type) > 3)
            
            # Also check description if name doesn't have the main product type
            if not has_main_product_type:
                has_main_product_type = any(main_type in product_description for main_type in main_product_types if len(main_type) > 3)
            
            # Only exclude if it's clearly not a main product (very strict check)
            # If unsure, keep it and let prioritization handle it
            if not has_main_product_type:
                # Additional check: if product name is very short or clearly unrelated, exclude
                if len(product_name.split()) < 3 or any(unrelated in product_name for unrelated in ['schoen', 'shoe', 'kleding', 'clothing', 'boek', 'book']):
                    safe_print(f"[FILTER] Excluding (clearly unrelated): {product.get('name', '')[:60]}...")
                continue
                # Otherwise, keep it - prioritization will handle ranking
                safe_print(f"[FILTER] Keeping (uncertain type, will prioritize by reviews): {product.get('name', '')[:60]}...")
            
            # RELAXED brand filtering: Only apply if category name explicitly mentions a brand
            # Don't exclude products just because they don't match - prioritize by reviews/price instead
            # Only exclude if category name has a very specific brand requirement (e.g., "Makita Boormachines")
            if has_brand_constraint and len(brand_tokens) > 0:
                # Check if category name is brand-specific (contains brand + product type)
                category_lower = category_name.lower()
                is_brand_specific = any(brand in category_lower for brand in brand_tokens)
                
                if is_brand_specific:
                    product_brand_tokens = set()
                    
                    product_brand_field = product.get('brand', '')
                    if product_brand_field:
                        product_brand_tokens.update(self._extract_brand_tokens(product_brand_field))
                    
                    # Also check product name for brand tokens (some products include brand in name)
                    product_brand_tokens.update(self._extract_brand_tokens(product.get('name', '')))
                    
                    # Only exclude if there's a clear brand mismatch AND no overlap at all
                    # But be lenient - if product has any brand tokens, allow it
                    if product_brand_tokens and brand_tokens.isdisjoint(product_brand_tokens):
                        # Still allow it - we'll prioritize by reviews/price instead
                        safe_print(f"[FILTER] Brand mismatch (but keeping): {product.get('name', '')[:60]}... Expected: {', '.join(list(brand_tokens)[:2])} | Found: {', '.join(list(product_brand_tokens)[:2])}")
                    # Don't exclude - let it through for review/price prioritization
            
            filtered_products.append(product)
            safe_print(f"[FILTER] Keeping main product: {product.get('name', '')[:60]}...")
        
        return filtered_products
    
    def _normalize_whitespace(self, text):
        """Normalize whitespace for consistent formatting"""
        if not text:
            return ""
        return re.sub(r'\s+', ' ', text).strip()

    def _limit_words(self, text, max_words):
        """Limit text to a maximum number of words"""
        if not text:
            return ""
        words = text.split()
        if len(words) <= max_words:
            return text
        return ' '.join(words[:max_words])

    def _get_brand_token(self, product):
        """Extract primary brand token from product data"""
        brand_fields = [
            product.get('brand', ''),
            product.get('originalBrand', ''),
            product.get('manufacturer', '')
        ]
        
        for field in brand_fields:
            if not field:
                continue
            cleaned = re.sub(r'visiter la boutique', '', field, flags=re.IGNORECASE)
            cleaned = re.sub(r'boutique officelle', '', cleaned, flags=re.IGNORECASE)
            cleaned = re.sub(r'boutique', '', cleaned, flags=re.IGNORECASE)
            cleaned = self._normalize_whitespace(cleaned)
            if cleaned:
                return cleaned.split()[0]
        
        name = product.get('name') or ''
        if name:
            name_tokens = re.split(r'[,\-\|]', name, maxsplit=1)
            first_segment = self._normalize_whitespace(name_tokens[0])
            if first_segment:
                return first_segment.split()[0]
        return ""

    def _ensure_brand_prefix(self, short_name, product):
        """Ensure the brand token appears at the beginning of the short name"""
        if not short_name:
            return short_name
        
        brand_token = self._get_brand_token(product)
        if not brand_token:
            return short_name
        
        name_tokens = short_name.split()
        token_lower = {token.lower() for token in name_tokens}
        if brand_token.lower() not in token_lower:
            short_name = f"{brand_token} {short_name}"
        
        # Remove duplicate brand tokens
        unique_tokens = []
        seen = set()
        for token in short_name.split():
            key = token.lower()
            if key in seen:
                continue
            seen.add(key)
            unique_tokens.append(token)
        
        return self._normalize_whitespace(' '.join(unique_tokens))

    def _generate_seo_short_name(self, original_name, product=None):
        """Generate a concise, SEO-friendly product name"""
        if not original_name:
            return ""
        
        name = self._normalize_whitespace(original_name)
        
        # Remove marketing phrases and redundant descriptors
        replacements = {
            r'\bAutocuiseur rapide\b': 'Multicuiseur',
            r'\bFriteuse à air\b': 'Air Fryer',
            r'\bFriteuse sans huile\b': 'Air Fryer',
            r'\bFour Multifonction\b': 'Four',
            r'\bmini[-\s]?four\b': 'Four',
            r'\bportable\b': '',
            r'\bavec\b': '',
            r'\bRepas pour\b': '',
            r'\bNoir et Cuivre\b': '',
            r'\bpièces?\b': '',
        }
        for pattern, replacement in replacements.items():
            name = re.sub(pattern, replacement, name, flags=re.IGNORECASE)
        
        # Keep primary segment before colon or vertical bar
        for delimiter in ['|', ':']:
            if delimiter in name:
                name = name.split(delimiter)[0]
        
        # Keep first clause and include capacity if available
        segments = [segment.strip() for segment in name.split(',') if segment.strip()]
        if segments:
            primary = segments[0]
            capacity_segment = next(
                (seg for seg in segments[1:] if re.search(r'\b\d+[.,]?\d*\s*[lL]\b', seg)),
                ""
            )
            if capacity_segment:
                primary = f"{primary} {capacity_segment}"
            name = primary
        
        # Remove trailing product codes (e.g., ON400EUCP)
        name = re.sub(r'\b[A-Z0-9]{4,}\b$', '', name).strip(' -_,')
        
        # Limit to configured maximum number of words
        name = self._limit_words(name, self.max_product_name_words)
        
        if product:
            name = self._ensure_brand_prefix(name, product)
        
        return self._normalize_whitespace(name)

    def _compose_short_product_name(self, ai_name, product):
        """Combine AI-generated name with heuristics to ensure concise, branded product titles"""
        candidate = self._normalize_whitespace(ai_name)
        
        if candidate:
            candidate = self._ensure_brand_prefix(candidate, product)
            candidate = self._limit_words(candidate, self.max_product_name_words)
        
        if not candidate or len(candidate.split()) > self.max_product_name_words:
            candidate = self._generate_seo_short_name(product.get('name', ''), product)
        
        if not candidate:
            candidate = self._normalize_whitespace(product.get('name', ''))
            candidate = self._limit_words(candidate, self.max_product_name_words)
        
        return candidate

    def _match_top3_with_product_data(self, top3_data, products_data):
        """Match AI-generated top 3 products with actual product data to ensure correct amazonUrl, images, and other fields"""
        if not top3_data or 'products' not in top3_data:
            return top3_data
        
        ai_products = top3_data['products']
        if not isinstance(ai_products, list) or not products_data:
            return top3_data
        
        # Create a lookup from product name to actual product data
        # Use fuzzy matching to handle name variations
        matched_count = 0
        
        for ai_product in ai_products:
            if not isinstance(ai_product, dict):
                continue
            
            ai_product_name = ai_product.get('name', '').lower()
            best_match = None
            best_score = 0
            
            # Try to find best matching product from actual product data
            for actual_product in products_data:
                actual_product_name = actual_product.get('name', '').lower()
                
                # Calculate similarity score (simple word overlap)
                ai_words = set(ai_product_name.split())
                actual_words = set(actual_product_name.split())
                common_words = ai_words.intersection(actual_words)
                
                if len(ai_words) > 0:
                    score = len(common_words) / len(ai_words)
                    if score > best_score and score > 0.3:  # At least 30% word overlap
                        best_score = score
                        best_match = actual_product
            
            # Update AI product with actual product data if match found
            if best_match:
                # Preserve AI-generated review and rank, but use actual product data for URLs, images, etc.
                ai_product['amazonUrl'] = best_match.get('amazonUrl', ai_product.get('amazonUrl', ''))
                ai_product['image'] = best_match.get('images', [{}])[0] if best_match.get('images') else ai_product.get('image', '')
                ai_product['price'] = f"{best_match.get('price', '0')}€" if best_match.get('price') else ai_product.get('price', '')
                ai_product['rating'] = f"{best_match.get('amazonRating', best_match.get('rating', 0))}/5" if best_match.get('amazonRating') or best_match.get('rating') else ai_product.get('rating', '')
                # Preserve review count from actual product data
                review_count = best_match.get('amazonReviewCount', best_match.get('review_count', best_match.get('reviews', {}).get('totalReviews', 0)))
                if review_count:
                    ai_product['reviewCount'] = review_count
                
                ai_product['name'] = self._compose_short_product_name(ai_product.get('name', ''), best_match)
                
                matched_count += 1
        
        if matched_count > 0:
            safe_print(f"[INFO] Matched {matched_count} products with actual product data")
        
        return top3_data
    
    def generate_subcategory_comparison(self, category_name, category_id=None, parent_category_id=None):
        """Generate comparison between subcategories (e.g., Ninja vs Moulinex)"""
        if not parent_category_id:
            safe_print(f"[DEBUG] No parent_category_id provided for subcategory comparison")
            return None
        
        try:
            # Load categories using load_categories to get flat structure with proper IDs
            all_categories = self.load_categories()
            
            if not all_categories:
                safe_print(f"[DEBUG] No categories loaded for subcategory comparison")
                return None
            
            # Find sibling subcategories (same parentCategoryId, different categoryId)
            sibling_subcategories = []
            for cat in all_categories:
                if (cat.get('parentCategoryId') == parent_category_id and 
                    cat.get('categoryId') != category_id and 
                    cat.get('level') == 1):  # Only subcategories (level 1)
                    sibling_subcategories.append(cat)
            
            safe_print(f"[DEBUG] Found {len(sibling_subcategories)} sibling subcategories for category_id {category_id}")
            
            if not sibling_subcategories or len(sibling_subcategories) < 1:
                safe_print(f"[DEBUG] No sibling subcategories found for comparison")
                return None
            
            # Find a good comparison candidate (e.g., another brand subcategory)
            # For now, compare with the first sibling subcategory
            comparison_subcategory = sibling_subcategories[0]
            comparison_name = comparison_subcategory.get('categoryNameCanonical', comparison_subcategory.get('name', ''))
            
            if not comparison_name:
                safe_print(f"[DEBUG] No comparison name found for sibling subcategory")
                return None
            
            safe_print(f"[DEBUG] Comparing {category_name} with {comparison_name}")
            
            # Generate comparison content
            language_name = self.language_map.get(self.output_language, self.output_language.title())
            
            prompt = f"""Create a structured comparison between two subcategories: "{category_name}" VS "{comparison_name}"

REQUIREMENTS:
- Write in {language_name}
- Output must be concise, scannable, and UX-friendly (no large paragraphs)
- Use bullet lists for pros/cons and decision tips
- Organize content into clear sections for each subcategory with accordion-friendly summaries
- Provide 2-3 sentence overview for each subcategory, followed by bullet lists for "Points forts", "Limites", "Idéal pour"
- Add short "Verdict" sentence for each subcategory
- Include a final "DecisionTips" bullet list (3-4 actionable points)
- Include one concise "comparisonSummary" (2-3 sentences) for users who skim
- Keep total word count under 280-320 words
- CRITICAL: Return ONLY valid JSON format - no markdown, no explanations

STRICT JSON FORMAT:
{{
  "title": "{category_name} VS {comparison_name}",
  "commonFeatures": "Résumé court (1-2 phrases) des points communs",
  "comparisonSummary": "Synthèse rapide (2-3 phrases) des différences clés et du public cible",
  "sections": [
    {{
      "name": "{category_name}",
      "summary": "Résumé court (2 phrases max) du positionnement de {category_name}",
      "pros": ["Point fort 1", "Point fort 2", "Point fort 3"],
      "cons": ["Limite 1", "Limite 2"],
      "bestFor": ["Profil utilisateur 1", "Profil utilisateur 2"],
      "verdict": "Phrase unique qui recommande {category_name} pour un usage précis"
    }},
    {{
      "name": "{comparison_name}",
      "summary": "Résumé court (2 phrases max) du positionnement de {comparison_name}",
      "pros": ["Point fort 1", "Point fort 2", "Point fort 3"],
      "cons": ["Limite 1", "Limite 2"],
      "bestFor": ["Profil utilisateur 1", "Profil utilisateur 2"],
      "verdict": "Phrase unique qui recommande {comparison_name} pour un usage précis"
    }}
  ],
  "decisionTips": [
    "Conseil actionnable 1",
    "Conseil actionnable 2",
    "Conseil actionnable 3"
  ]
}}

RESPOND WITH ONLY THE JSON OBJECT - NO OTHER TEXT:"""
            
            # Retry up to max_retries times
            for attempt in range(self.max_retries):
                try:
                    response = self.get_ai_response(prompt)
                    
                    # Debug: Log first 200 chars of response
                    if attempt == 0:
                        safe_print(f"[DEBUG] AI response preview: {response[:200]}...")
                    
                    parsed = self.parse_json_response(response, expected_keys=['title', 'sections', 'decisionTips'])
                    if parsed:
                        # Validate required keys
                        required_keys = ['title', 'sections', 'decisionTips']
                        if all(key in parsed for key in required_keys):
                            # Ensure backward compatibility by synthesizing comparison text if needed
                            if 'comparison' not in parsed and 'comparisonSummary' in parsed:
                                parsed['comparison'] = parsed.get('comparisonSummary', '')
                            return parsed
                        else:
                            missing_keys = [key for key in required_keys if key not in parsed]
                            safe_print(f"[DEBUG] Missing required keys: {missing_keys}")
                            safe_print(f"[DEBUG] Parsed keys: {list(parsed.keys())}")
                            
                            # Try to reconstruct missing parts if we have partial data
                            if 'sections' in parsed and len(parsed.get('sections', [])) > 0:
                                if 'title' not in parsed:
                                    parsed['title'] = f"{category_name} VS {comparison_name}"
                                if 'decisionTips' not in parsed:
                                    parsed['decisionTips'] = ["Vergelijk prijzen en reviews", "Lees klantbeoordelingen", "Kies op basis van uw behoeften"]
                                if 'comparisonSummary' not in parsed:
                                    parsed['comparisonSummary'] = f"Vergelijking tussen {category_name} en {comparison_name}"
                                return parsed
                    
                    # If parsing failed, log the error
                    safe_print(f"[RETRY {attempt + 1}/{self.max_retries}] Invalid JSON format for subcategory comparison, retrying...")
                    safe_print(f"[DEBUG] Response length: {len(response)} chars")
                    safe_print(f"[DEBUG] Response ends with: ...{response[-100:]}")
                    
                    if attempt < self.max_retries - 1:
                        time.sleep(0.5)
                    
                except Exception as e:
                    safe_print(f"[ERROR] Subcategory comparison generation failed: {e}")
                    safe_print(f"[DEBUG] Exception type: {type(e).__name__}")
                    import traceback
                    safe_print(f"[DEBUG] Traceback: {traceback.format_exc()}")
                    if attempt == self.max_retries - 1:
                        return None
            
        except Exception as e:
            safe_print(f"[ERROR] Failed to generate subcategory comparison: {e}")
        
        return None
    
    def _build_product_lookup(self):
        """Build product lookup index by slug -> amazonUrl (cached, searches recursively)"""
        # Return cached lookup if available
        if self._product_lookup_cache is not None:
            return self._product_lookup_cache
        
        product_lookup = {}
        products_dir = os.path.join('data', 'products')
        
        if not os.path.exists(products_dir):
            self._product_lookup_cache = product_lookup
            return product_lookup
        
        try:
            safe_print("[INFO] Building product lookup index for Amazon URLs (recursive search)...")
            # Recursively search for all JSON files in subdirectories
            for root, dirs, files in os.walk(products_dir):
                for product_file in files:
                    if product_file.endswith('.json'):
                        file_path = os.path.join(root, product_file)
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                product_data = json.load(f)
                                slug = product_data.get('slug', '')
                                amazon_url = product_data.get('amazonUrl', '')
                                if slug and amazon_url:
                                    product_lookup[slug] = amazon_url
                        except Exception:
                            continue
            
            safe_print(f"[INFO] Built lookup for {len(product_lookup)} products")
            self._product_lookup_cache = product_lookup
        except Exception:
            self._product_lookup_cache = {}
        
        return product_lookup
    
    def _extract_product_specifications(self, products_data, category_name):
        """Extract real specifications from product data (generic - works for any product type)"""
        extracted = []
        
        for product in products_data:
            specs = {}
            name = product.get('name', '')
            description = product.get('description', '') + ' ' + product.get('shortDescription', '')
            features = product.get('features', [])
            specifications = product.get('specifications', {})
            brand = product.get('brand', '')
            
            # Extract brand (generic - works for any product)
            if brand:
                # Clean brand string (remove common prefixes)
                brand_clean = re.sub(r'^(marque|brand|marke)\s*:?\s*', '', brand, flags=re.IGNORECASE).strip()
                if brand_clean:
                    specs['brand'] = brand_clean
            
            # Extract dimensions/size (generic pattern matching - works for any product)
            desc_lower = description.lower()
            dimension_patterns = [
                r'(\d+)\s*x\s*(\d+)\s*x\s*(\d+)\s*(?:cm|mm|m|inch|in)',
                r'(\d+)\s*x\s*(\d+)\s*(?:cm|mm|m|inch|in)',
                r'(\d+)\s*(?:cm|mm|m|inch|in)\s*x\s*(\d+)\s*(?:cm|mm|m|inch|in)',
                r'(\d+)\s*l\s*x\s*(\d+)\s*l\s*x\s*(\d+)\s*h',
                r'(\d+)\s*l\s*x\s*(\d+)\s*l',
                r'(\d+)\s*w\s*x\s*(\d+)\s*d\s*x\s*(\d+)\s*h'
            ]
            for pattern in dimension_patterns:
                match = re.search(pattern, desc_lower)
                if match:
                    specs['dimensions'] = match.group(0)
                    break
            
            # Extract capacity/volume/weight (generic patterns - works for any product)
            capacity_patterns = [
                r'(\d+[,.]?\d*)\s*(?:l|litres?|litre|L|ml|mL)',
                r'(\d+[,.]?\d*)\s*(?:kg|g|KG|G|lb|pounds?)',
                r'(\d+)\s*(?:places?|personnes?|person|people)',
                r'(\d+)\s*(?:w|watts?|W)',
                r'(\d+)\s*(?:v|volts?|V)',
                r'(\d+)\s*(?:ah|mah|Ah|mAh)'
            ]
            for pattern in capacity_patterns:
                match = re.search(pattern, desc_lower)
                if match:
                    specs['capacity'] = match.group(0)
                    break
            
            # Extract features from features array (generic - any product can have features)
            if features and isinstance(features, list):
                specs['features_list'] = features[:5]  # Limit to 5 features
            
            # Extract from specifications field (generic - any product can have specifications)
            if specifications and isinstance(specifications, dict):
                for key, value in specifications.items():
                    if value and str(value).strip().lower() not in ['n/a', 'na', 'non spécifié', 'non disponible', '']:
                        specs[key] = value
            
            # Store raw text data for AI to extract relevant specs (generic approach)
            # The AI will determine what's relevant based on the product type
            specs['_raw_name'] = name
            specs['_raw_description'] = description[:500]  # Limit description length
            
            extracted.append(specs)
        
        return extracted
    
    def generate_buying_guide(self, category_name, category_id=None):
        """Generate buying guide with relevant sections for a category (subcategories only)"""
        # Skip buying guides for main categories (level 0) - they are organizational only
        # Note: We can't check level here without loading the category, but the caller should skip this for level 0
        keywords = self.get_product_keywords()
        
        # Get actual product information for better buying guide generation
        product_context = ""
        if category_id:
            try:
                # Load category-products mapping
                category_products_path = os.path.join("data", "indices", "category-products.json")
                if os.path.exists(category_products_path):
                    with open(category_products_path, 'r', encoding='utf-8') as f:
                        category_products = json.load(f)
                    
                    product_ids = category_products.get(str(category_id), [])
                    if product_ids:
                        # Get sample product data for context (search recursively)
                        products_dir = os.path.join("data", "products")
                        sample_product = None
                        for product_id in product_ids[:2]:  # Check first 2 products
                            product_file = self.find_product_file(product_id, products_dir)
                            if product_file and os.path.exists(product_file):
                                try:
                                    with open(product_file, 'r', encoding='utf-8') as f:
                                        sample_product = json.load(f)
                                    break
                                except Exception:
                                    continue
                        
                        if sample_product:
                            product_context = f"Product example: {sample_product.get('name', '')[:100]}... Price: {sample_product.get('price', 'N/A')}€"
            except Exception:
                pass
        
        prompt = f"""Create a comprehensive buying guide for: "{category_name}"

REQUIREMENTS:
- Write in {self.language_map.get(self.output_language, self.output_language.title())}
- Create exactly 5 sections with practical advice
- Each section should have a clear heading and helpful content (maximum 80 words)
- Focus on key features buyers should consider
- Include specific recommendations and tips
- CRITICAL: Return ONLY valid JSON format - no markdown, no explanations
- Consider keywords: {', '.join(keywords[:2])}
{'- Product context: ' + product_context if product_context else ''}

STRICT JSON FORMAT REQUIRED:
{{
  "title": "Buying Guide: How to Choose the Best {category_name}?",
  "sections": [
    {{
      "heading": "1. Function/Feature",
      "content": "Detailed explanation and recommendation for this function..."
    }},
    {{
      "heading": "2. Important Aspect", 
      "content": "Practical advice and tips for this aspect..."
    }},
    {{
      "heading": "3. Third Key Point",
      "content": "Important considerations and recommendations..."
    }},
    {{
      "heading": "4. Fourth Essential Factor",
      "content": "Critical advice for buyers..."
    }},
    {{
      "heading": "5. Final Recommendation",
      "content": "Summary and final buying tips..."
    }}
  ]
}}

RESPOND WITH ONLY THE JSON OBJECT - NO OTHER TEXT:"""
        
        # Retry up to max_retries times to get valid JSON
        for attempt in range(self.max_retries):
            try:
                response = self.get_ai_response(prompt)
                
                # Use robust JSON parsing
                parsed = self.parse_json_response(response, expected_keys=['sections'])
                if parsed:
                    return parsed
                
                safe_print(f"[RETRY {attempt + 1}/{self.max_retries}] Invalid JSON format for buying guide, retrying...")
                if attempt < self.max_retries - 1:
                    time.sleep(0.5)
                
            except Exception as e:
                safe_print(f"[ERROR] Buying guide generation failed for {category_name}: {e}")
                if attempt == self.max_retries - 1:  # Last attempt
                    return None
        
        return None

    def generate_internal_links(self, category_name, category_id=None, parent_category_id=None):
        """Generate internal links to other subcategories within the same main category"""
        try:
            # Load categories to find sibling subcategories
            if os.path.exists(self.categories_file):
                with open(self.categories_file, 'r', encoding='utf-8') as f:
                    categories = json.load(f)
                
                internal_links = []
                
                # If we have a parent category ID, find all subcategories of that parent
                if parent_category_id:
                    for main_category in categories:
                        if main_category.get('categoryId') == parent_category_id:
                            subcategories = main_category.get('subcategories', [])
                            for subcat in subcategories:
                                # Exclude current subcategory
                                if subcat.get('categoryId') != category_id:
                                    subcat_slug = subcat.get('slug', '')
                                    main_cat_slug = main_category.get('slug', '')
                                    if subcat_slug and main_cat_slug:
                                        internal_links.append({
                                            "text": subcat.get('categoryNameCanonical', subcat.get('name', '')),
                                            "url": f"/category/{main_cat_slug}/{subcat_slug}"
                                        })
                            break
                
                # If no parent_category_id but we have category_id, try to find parent
                elif category_id:
                    for main_category in categories:
                        subcategories = main_category.get('subcategories', [])
                        for subcat in subcategories:
                            if subcat.get('categoryId') == category_id:
                                # Found the current subcategory, now get siblings
                                for sibling in subcategories:
                                    if sibling.get('categoryId') != category_id:
                                        subcat_slug = sibling.get('slug', '')
                                        main_cat_slug = main_category.get('slug', '')
                                        if subcat_slug and main_cat_slug:
                                            internal_links.append({
                                                "text": sibling.get('categoryNameCanonical', sibling.get('name', '')),
                                                "url": f"/category/{main_cat_slug}/{subcat_slug}"
                                            })
                                break
                        if internal_links:
                            break
                
                # Limit to 3-5 links for better UX (as requested)
                return internal_links[:5]
                
        except Exception as e:
            safe_print(f"[ERROR] Failed to generate internal links: {e}")
        
        return []
    
    def generate_competitor_links(self, category_name, category_id=None, parent_category_id=None):
        """Generate internal links that specifically point to competitor brand subcategories"""
        try:
            if not parent_category_id and not category_id:
                return []
            
            if not os.path.exists(self.categories_file):
                return []
            
            with open(self.categories_file, 'r', encoding='utf-8') as f:
                categories = json.load(f)
            
            current_brand_tokens = self._extract_brand_tokens(category_name)
            competitor_links = []
            fallback_links = []
            
            for main_category in categories:
                if parent_category_id and main_category.get('categoryId') != parent_category_id:
                    continue
                
                subcategories = main_category.get('subcategories', [])
                for subcat in subcategories:
                    subcat_id = subcat.get('categoryId')
                    if subcat_id == category_id:
                        continue
                    
                    subcat_name = subcat.get('categoryNameCanonical', subcat.get('name', ''))
                    subcat_slug = subcat.get('slug', '')
                    main_slug = main_category.get('slug', '')
                    if not subcat_slug or not main_slug:
                        continue
                    
                    url = f"/category/{main_slug}/{subcat_slug}"
                    link_entry = {
                        "text": subcat_name,
                        "url": url
                    }
                    
                    sibling_brand_tokens = self._extract_brand_tokens(subcat_name)
                    
                    if current_brand_tokens and sibling_brand_tokens:
                        # Competitor if brand tokens exist and are different
                        if current_brand_tokens.isdisjoint(sibling_brand_tokens):
                            competitor_links.append(link_entry)
                    else:
                        fallback_links.append(link_entry)
                
                # Only look at the parent category if provided
                if parent_category_id:
                    break
            
            # If no competitors detected, fall back to general internal links
            if not competitor_links:
                competitor_links = fallback_links
            
            # Limit to 5 competitor links
            unique_links = []
            seen_urls = set()
            for link in competitor_links:
                if link["url"] in seen_urls:
                    continue
                unique_links.append(link)
                seen_urls.add(link["url"])
                if len(unique_links) >= 5:
                    break
            
            return unique_links
        
        except Exception as e:
            safe_print(f"[ERROR] Failed to generate competitor links: {e}")
            return []
    
    def update_existing_categories_with_amazon_urls(self):
        """Update existing category files to add Amazon URLs to comparison tables"""
        safe_print("🔗 Adding Amazon URLs to Existing Category Comparison Tables")
        safe_print("=" * 60)
        
        if not os.path.exists(self.categories_dir):
            safe_print(f"[ERROR] Categories directory not found: {self.categories_dir}")
            return
        
        # Build product lookup
        product_lookup = self._build_product_lookup()
        
        if not product_lookup:
            safe_print("[WARNING] No product lookup data available")
            return
        
        # Process category files
        category_files = [f for f in os.listdir(self.categories_dir) if f.endswith('.json')]
        safe_print(f"[INFO] Processing {len(category_files)} category files...")
        
        updated_count = 0
        no_comparison_count = 0
        products_updated_count = 0
        
        for category_file in category_files:
            file_path = os.path.join(self.categories_dir, category_file)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    category_data = json.load(f)
                
                # Check if category has comparison table
                if 'comparisonTable' not in category_data:
                    no_comparison_count += 1
                    continue
                
                comparison_table = category_data['comparisonTable']
                if not comparison_table or 'products' not in comparison_table:
                    no_comparison_count += 1
                    continue
                
                products = comparison_table['products']
                if not isinstance(products, list):
                    no_comparison_count += 1
                    continue
                
                # Update products with Amazon URLs
                made_changes = False
                for product in products:
                    if not isinstance(product, dict):
                        continue
                    
                    # Skip if already has amazonUrl
                    if 'amazonUrl' in product and product['amazonUrl']:
                        continue
                    
                    # Get slug from productUrl
                    product_url = product.get('productUrl', '')
                    if product_url and product_url.startswith('/product/'):
                        slug = product_url.replace('/product/', '')
                        
                        # Look up Amazon URL
                        amazon_url = product_lookup.get(slug)
                        if amazon_url:
                            product['amazonUrl'] = amazon_url
                            made_changes = True
                            products_updated_count += 1
                
                # Save if changes were made
                if made_changes:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        json.dump(category_data, f, indent=2, ensure_ascii=False)
                    updated_count += 1
                    safe_print(f"[SUCCESS] Updated {category_file}")
            
            except Exception as e:
                safe_print(f"[ERROR] Failed to process {category_file}: {e}")
        
        # Summary
        safe_print("\n" + "=" * 60)
        safe_print("📊 Summary")
        safe_print("=" * 60)
        safe_print(f"✅ Categories updated: {updated_count}")
        safe_print(f"📝 Products with Amazon URLs added: {products_updated_count}")
        safe_print(f"⏭️  Categories without comparison tables: {no_comparison_count}")
        safe_print(f"📁 Total category files: {len(category_files)}")

    def enhance_categories_comprehensive(self, category_ids=None):
        """Enhance categories with comprehensive structure including comparison tables and buying guides"""
        try:
            # Load categories using load_categories to get flat structure with proper IDs
            categories = self.load_categories()
            
            if not categories:
                safe_print("[ERROR] No categories found to enhance")
                return
            
            # Filter categories if specific IDs provided
            if category_ids:
                # Convert to set for faster lookup
                target_ids = set(category_ids)
                categories = [cat for cat in categories if cat.get('categoryId') in target_ids]
            
            if not categories:
                safe_print(f"[ERROR] No categories found with IDs: {category_ids}")
                return
            
            safe_print(f"\n🚀 Starting comprehensive enhancement for {len(categories)} categories...")
            safe_print("=" * 60)
            
            enhanced_count = 0
            failed_count = 0
            
            for category in categories:
                try:
                    category_id = category.get('categoryId')
                    category_name = category.get('categoryNameCanonical', 'Unknown')
                    category_level = category.get('level', 0)
                    
                    # Check if file already exists and skip_existing is enabled
                    if self.skip_existing:
                        filename = f"{category_id}.json"
                        filepath = os.path.join(self.categories_dir, filename)
                        if os.path.exists(filepath):
                            safe_print(f"[SKIP] Category {category_name} (ID: {category_id}) already exists, skipping...")
                            enhanced_count += 1
                            continue
                    
                    safe_print(f"[PROCESSING] Enhancing: {category_name} (ID: {category_id}, Level: {category_level})")
                    
                    # Generate comprehensive enhancement (includes top3Products, buying guide, etc. for subcategories)
                    enhanced_category = self.enhance_category_comprehensive(category)
                    
                    # Add parentCategoryId and level if missing
                    if 'parentCategoryId' not in enhanced_category:
                        enhanced_category['parentCategoryId'] = category.get('parentCategoryId')
                    if 'level' not in enhanced_category:
                        enhanced_category['level'] = category_level
                    
                    # Save to individual file
                    filename = f"{category_id}.json"
                    filepath = os.path.join(self.categories_dir, filename)
                    
                    with open(filepath, 'w', encoding='utf-8') as f:
                        json.dump(enhanced_category, f, ensure_ascii=False, indent=2)
                    
                    enhanced_count += 1
                    safe_print(f"[SUCCESS] Enhanced: {category_name}")
                    if enhanced_category.get('top3Products'):
                        safe_print(f"  ✅ Top 10 products: {len(enhanced_category['top3Products'].get('products', []))} products")
                    if enhanced_category.get('faq'):
                        safe_print(f"  ✅ FAQ: {len(enhanced_category['faq'])} questions")
                    
                    # Small delay to avoid rate limiting
                    time.sleep(0.5)
                    
                except Exception as e:
                    failed_count += 1
                    safe_print(f"[ERROR] Failed to enhance category {category_id}: {str(e)[:100]}")
                    import traceback
                    safe_print(f"[DEBUG] Full error: {traceback.format_exc()}")
            
            # Summary
            safe_print(f"\n[SUMMARY] Comprehensive Enhancement Complete")
            safe_print("=" * 50)
            safe_print(f"✅ Enhanced: {enhanced_count} categories")
            safe_print(f"❌ Failed: {failed_count} categories")
            safe_print(f"📁 Files saved to: {self.categories_dir}")
            safe_print(f"📊 Features included: Comparison tables, Buying guides, FAQ, SEO optimization")
            
        except Exception as e:
            safe_print(f"[ERROR] Comprehensive enhancement failed: {e}")

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='AI Category Enhancer with Multi-Language Support')
    parser.add_argument('--language', '-l', default='french', 
                       choices=['german', 'spanish', 'french', 'italian', 'dutch', 'polish', 'swedish', 'english', 'portuguese', 'russian', 'chinese', 'japanese', 'korean'],
                       help='Output language for generated content (default: french)')
    parser.add_argument('--market', '-m', default=None,
                       choices=['fr', 'de', 'es', 'it', 'nl', 'pl', 'se', 'com'],
                       help='Amazon market/country code (default: auto-detected from language)')
    parser.add_argument('--test', '-t', action='store_true',
                       help='Test mode: enhance just one category')
    parser.add_argument('--all', '-a', action='store_true',
                       help='Enhance all categories')
    parser.add_argument('--update-amazon-urls', action='store_true',
                       help='Update existing category files to add Amazon URLs to comparison tables')
    parser.add_argument('--category-ids', type=str,
                       help='Comma-separated list of category IDs to enhance (e.g., "2,4,6")')
    parser.add_argument('--skip-existing', action='store_true',
                       help='Skip categories that already have generated files (cost optimization)')
    parser.add_argument('--skip-subcategory-comparisons', action='store_true',
                       help='Skip subcategory comparisons to reduce API calls (cost optimization)')
    parser.add_argument('--max-retries', type=int, default=2,
                       help='Maximum retry attempts for API calls (default: 2, reduce to 1 to save costs)')
    
    args = parser.parse_args()
    
    enhancer = AICategoryEnhancer(output_language=args.language, market=args.market)
    
    # Apply cost optimization settings
    enhancer.skip_existing = args.skip_existing
    enhancer.skip_subcategory_comparisons = args.skip_subcategory_comparisons
    enhancer.max_retries = args.max_retries
    
    # Display market info
    safe_print(f"🌍 Language: {args.language.title()}")
    safe_print(f"🌐 Market: {enhancer.market.upper()} ({enhancer.amazon_domain}, tag: {enhancer.affiliate_tag})")
    
    if args.update_amazon_urls:
        safe_print("\n🔗 Starting Amazon URL update for existing categories...")
        enhancer.update_existing_categories_with_amazon_urls()
    elif args.category_ids:
        safe_print("\n🎯 Enhancing specific categories...")
        try:
            category_ids = [int(id.strip()) for id in args.category_ids.split(',')]
            safe_print(f"[INFO] Category IDs to enhance: {category_ids}")
            enhancer.enhance_categories_comprehensive(category_ids=category_ids)
        except ValueError as e:
            safe_print(f"[ERROR] Invalid category IDs format: {e}")
            safe_print("[HELP] Use format: --category-ids '2,4,6'")
    elif args.test:
        safe_print("\n🧪 Starting category test...")
        enhancer.test_single_category()
    elif args.all:
        safe_print("\n🚀 Starting full category enhancement...")
        enhancer.enhance_all_categories()
    else:
        # Auto-run MEGA-FAST enhancement for 1000+ categories
        safe_print("\n🏷️ AI Category Enhancer - Auto Mode")
        safe_print("Automatically running MEGA-FAST enhancement for 1000+ categories")
        safe_print("=" * 60)
        safe_print("\n⚡ Starting MEGA-FAST enhancement for 1000+ categories...")
        enhancer.enhance_categories_mega_fast()

if __name__ == "__main__":
    main() 