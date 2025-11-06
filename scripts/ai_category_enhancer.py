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
    """Safely convert value to float, handling 'Price not available' and other string cases"""
    if isinstance(value, str):
        if 'not available' in value.lower() or value.strip() == '' or value.lower() == 'n/a':
            return default
        # Remove currency symbols and clean the string
        cleaned = re.sub(r'[€$£¥₹,\s]', '', value.strip())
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
    def __init__(self, output_language='french'):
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
            # Clean the response
            clean_response = response.strip()
            
            # Remove markdown code blocks
            if clean_response.startswith('```json'):
                clean_response = clean_response.replace('```json', '').replace('```', '').strip()
            elif clean_response.startswith('```'):
                clean_response = clean_response.replace('```', '').strip()
            
            # Strategy 1: Try direct parsing
            try:
                parsed = json.loads(clean_response)
                if expected_keys and all(key in parsed for key in expected_keys):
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
            
            # Strategy 2: Find JSON object in response
            if '{' in clean_response and '}' in clean_response:
                json_match = re.search(r'\{.*\}', clean_response, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    try:
                        parsed = json.loads(json_str)
                        if expected_keys and all(key in parsed for key in expected_keys):
                            return parsed
                    except:
                        pass
            
            # Strategy 3: Fix common JSON issues
            fixed_response = clean_response
            # Fix missing commas between objects
            fixed_response = re.sub(r'\}\s*\{', '},{', fixed_response)
            # Fix trailing commas
            fixed_response = re.sub(r',\s*}', '}', fixed_response)
            # Fix missing quotes around keys
            fixed_response = re.sub(r'(\w+):', r'"\1":', fixed_response)
            
            try:
                parsed = json.loads(fixed_response)
                if expected_keys and all(key in parsed for key in expected_keys):
                    return parsed
            except:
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
    
    def get_ai_response(self, prompt, max_retries=1):
        """
        Get AI response using Google Gemini 2.5 Flash - MEGA-FAST MODE
        """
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
                return response.text.strip()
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
    
    def enhance_category_keywords(self, category_name):
        """Generate SEO keywords for a category"""
        keywords = self.get_product_keywords()
        
        prompt = f"""Generate 5 SEO keywords for: {category_name}

REQUIREMENTS:
- Include long-tail terms
- Mention key product benefits
- Include geographic terms (country-specific)
- Include purchase terms (cheap, offer)
- Based on existing keywords: {', '.join(keywords[:3])}

Format: keyword1, keyword2, keyword3, etc.
Respond ONLY with the keywords:"""
        
        response = self.get_ai_response(prompt)
        # Convert to array
        keywords = [kw.strip() for kw in response.split(',') if kw.strip()]
        return keywords[:5]  # Limit to 5 keywords
    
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
    
    def load_category_products(self, category_id):
        """Load products for a specific category (searches recursively in subfolders)"""
        try:
            # Load category-products mapping
            category_products_path = os.path.join("data", "indices", "category-products.json")
            if not os.path.exists(category_products_path):
                return []
            
            with open(category_products_path, 'r', encoding='utf-8') as f:
                category_products = json.load(f)
            
            product_ids = category_products.get(str(category_id), [])
            if not product_ids:
                return []
            
            # Load actual product data
            products = []
            products_dir = os.path.join("data", "products")
            
            for product_id in product_ids[:10]:  # Limit to first 10 for performance
                product_file = self.find_product_file(product_id, products_dir)
                if product_file and os.path.exists(product_file):
                    try:
                        with open(product_file, 'r', encoding='utf-8') as f:
                            product_data = json.load(f)
                        
                        # Extract comprehensive product information
                        product_info = {
                            'name': product_data.get('name', ''),
                            'price': product_data.get('price', '0'),
                            'rating': product_data.get('amazonRating', product_data.get('rating', 0)),
                            'features': product_data.get('features', []),
                            'description': product_data.get('description', ''),
                            'shortDescription': product_data.get('shortDescription', ''),
                            'slug': product_data.get('slug', ''),
                            'productId': product_data.get('productId', ''),
                            'brand': product_data.get('brand', ''),
                            'images': product_data.get('images', []),
                            'specifications': product_data.get('specifications', {}),
                            'amazonUrl': product_data.get('amazonUrl', ''),
                            'amazonRating': product_data.get('amazonRating', 0),
                            'amazonReviewCount': product_data.get('amazonReviewCount', 0)
                        }
                        products.append(product_info)
                    except Exception:
                        continue
            
            return products
        except Exception as e:
            safe_print(f"[WARNING] Could not load products for category {category_id}: {e}")
            return []

    def generate_top5_products(self, category_name, category_id=None):
        """Generate Top 5 products list for a category"""
        products = self.load_category_products(category_id) if category_id else []
        
        if not products:
            return ""
        
        # Sort products by price (descending) and take top 5
        # Products without prices will be sorted to the end (default=0)
        # This ensures all products are included, even without prices
        def get_price_for_sort(product):
            price_str = product.get('price', '0')
            if isinstance(price_str, str) and ('not available' in price_str.lower() or price_str.strip() == ''):
                return 0  # Products without prices go to the end
            return safe_float(price_str, default=0)
        
        sorted_products = sorted(products, key=get_price_for_sort, reverse=True)[:5]
        
        prompt = f"""Create a "Top 5 {category_name}" list in {self.language_map.get(self.output_language, self.output_language.title())}.

ACTUAL PRODUCTS DATA:
{json.dumps([{
    'name': p.get('name', ''),
    'price': p.get('price', ''),
    'rating': p.get('rating', ''),
    'features': p.get('features', [])[:3] if isinstance(p.get('features'), list) else [],
    'description': p.get('shortDescription', '')[:100] if p.get('shortDescription') else p.get('description', '')[:100] if p.get('description') else '',
    'slug': p.get('slug', '')
} for p in sorted_products], ensure_ascii=False, indent=2)}

REQUIREMENTS:
- Write EXCLUSIVELY in {self.language_map.get(self.output_language, self.output_language.title())}
- Use ONLY the actual product names and data provided above
- Create an HTML list with exactly 5 products from the data
- Include actual product names, prices, and key features
- Rank by value/quality, not just price
- Use <h3>Top 5 {category_name}</h3> as title
- Each item should be <li><strong>[Actual Product Name]</strong> - [Key benefit/feature] - Price: [Actual Price]€</li>
- Add brief explanations for each choice based on actual product data
- Focus on helping users make informed decisions

Respond ONLY with the HTML:"""

        response = self.get_ai_response(prompt)
        return response.strip()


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
    
    
    def enhance_single_category_fast(self, category, index):
        """Enhance a single category with all content in one go for maximum speed"""
        try:
            category_name = category.get('categoryNameCanonical', f'Category {index}')
            category_id = category.get('categoryId', index)
            
            # Generate all content in one AI call for maximum speed
            language_name = self.language_map.get(self.output_language, self.output_language.title())
            keywords = self.get_product_keywords()
            price_range = self.get_category_price_range(category_id)
            
            prompt = f"""Generate complete SEO content for: {category_name}

REQUIREMENTS:
- Language: {language_name}
- Product type: {category_name.lower()}
- Price: {price_range}
- Keywords: {', '.join(keywords[:3])}

RESPOND WITH JSON ONLY:
{{
  "title": "SEO title (max 60 chars)",
  "description": "SEO description (max 80 chars)",
  "keywords": ["keyword1", "keyword2", "keyword3"],
  "faq": [
    {{"question": "Question 1", "answer": "Answer 1"}},
    {{"question": "Question 2", "answer": "Answer 2"}},
    {{"question": "Question 3", "answer": "Answer 3"}}
  ],
  "content": "<div><h2>Title</h2><p>Content</p></div>"
}}

IMPORTANT: Respond ONLY with valid JSON, no additional text."""
            
            try:
                response = self.get_ai_response(prompt)
                
                # Clean response
                clean_response = response.strip()
                if clean_response.startswith('```json'):
                    clean_response = clean_response.replace('```json', '').replace('```', '').strip()
                elif clean_response.startswith('```'):
                    clean_response = clean_response.replace('```', '').strip()
                
                # Extract JSON with better parsing
                if '{' in clean_response and '}' in clean_response:
                    # Try to find the complete JSON object
                    json_match = re.search(r'\{.*\}', clean_response, re.DOTALL)
                    if json_match:
                        json_str = json_match.group()
                        try:
                            content = json.loads(json_str)
                        except json.JSONDecodeError as e:
                            # If there's extra data after the JSON, try to extract just the JSON part
                            safe_print(f"[WARNING] JSON parsing error: {e}")
                            # Try to find the end of the JSON object more precisely
                            brace_count = 0
                            json_end = 0
                            for i, char in enumerate(json_str):
                                if char == '{':
                                    brace_count += 1
                                elif char == '}':
                                    brace_count -= 1
                                    if brace_count == 0:
                                        json_end = i + 1
                                        break
                            
                            if json_end > 0:
                                json_str = json_str[:json_end]
                                content = json.loads(json_str)
                            else:
                                raise Exception(f"Could not parse JSON: {e}")
                    else:
                        raise Exception("No JSON found in response")
                else:
                    raise Exception("Invalid response format")
                    
            except Exception as e:
                safe_print(f"[ERROR] AI generation failed for {category_name}: {e}")
                raise Exception(f"Failed to generate AI content for {category_name}: {e}")
            
            # Check if this is a main category (level 0) - skip product-related content
            category_level = category.get('level', 0)
            is_main_category = category_level == 0
            
            # Generate Top 5 list and comparison table separately (only for subcategories)
            top5_content = ""
            comparison_table = None
            buying_guide = None
            
            if not is_main_category:
                try:
                    top5_content = self.generate_top5_products(category_name, category_id)
                    comparison_table = self.generate_comparison_table(category_name, category_id)
                    buying_guide = self.generate_buying_guide(category_name, category_id)
                except Exception as e:
                    safe_print(f"[WARNING] Could not generate Top 5/Comparison/Buying Guide for {category_name}: {e}")
            else:
                safe_print(f"[SKIP] Main category (level 0) - skipping comparison table and buying guide for {category_name}")
            
            # Create enhanced category data with separate fields
            enhanced_category = {
                "categoryId": category_id,
                "categoryNameCanonical": category_name,
                "slug": category.get('slug', self.create_category_slug(category_name)),
                "parentCategoryId": category.get('parentCategoryId'),
                "level": category.get('level', 0),
                "description": content["description"],
                "content": content["content"],
                "seo": {
                    "title": content["title"],
                    "description": content["description"],
                    "keywords": content["keywords"],
                    "enhancedAt": datetime.now().isoformat()
                },
                "faq": content["faq"],
                "productCount": category.get('productCount', 0),
                "enhancedAt": datetime.now().isoformat()
            }
            
            # Add separate fields for comparison table and buying guide (only for subcategories)
            if not is_main_category:
                if comparison_table:
                    enhanced_category["comparisonTable"] = comparison_table
                if buying_guide:
                    enhanced_category["buyingGuide"] = buying_guide
            
            # Save individual category file
            category_filename = f"{category_id}.json"
            category_filepath = os.path.join(self.categories_dir, category_filename)
            
            with open(category_filepath, 'w', encoding='utf-8') as f:
                json.dump(enhanced_category, f, indent=2, ensure_ascii=False)
            
            return True
            
        except Exception as e:
            safe_print(f"[ERROR] Failed to enhance category {category_name}: {e}")
            return False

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
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_concurrent) as executor:
            # Submit all enhancement tasks (only subcategories)
            future_to_category = {
                executor.submit(self.enhance_single_category_fast, category, i): (category, i) 
                for i, category in enumerate(subcategories_only, 1)
            }
            
            # Process completed tasks as they finish
            for future in concurrent.futures.as_completed(future_to_category):
                category, i = future_to_category[future]
                category_name = category.get('categoryNameCanonical', f'Category {i}')
                
                try:
                    success = future.result()
                    if success:
                        enhanced_count += 1
                        safe_print(f"[PROGRESS] {i}/{len(subcategories_only)} - ✅ {category_name}")
                    else:
                        failed_count += 1
                        safe_print(f"[PROGRESS] {i}/{len(subcategories_only)} - ❌ {category_name}")
                        
                except Exception as e:
                    failed_count += 1
                    safe_print(f"[PROGRESS] {i}/{len(subcategories_only)} - ❌ {category_name} - {e}")
        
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

    
    def enhance_category_minimal(self, category):
        """ULTRA-FAST category enhancement - AI WITH MAXIMUM CONCURRENCY"""
        category_id = category.get('categoryId')
        category_name = category.get('categoryNameCanonical', 'Unknown')
        
        # Ensure categoryId is not None
        if not category_id:
            safe_print(f"[WARNING] Category {category_name} has no categoryId, skipping comparison table generation")
            category_id = None
        
        try:
            pass  # Placeholder for try block
        except:
            pass
    
    def enhance_category_ultra_batch(self, category_name, category_id=None):
        """Single AI call for ALL category content - MASSIVE COST SAVINGS"""
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        
        prompt = f"""Complete SEO data for: "{category_name}" in {language_name}

JSON only:
{{
  "title": "SEO title (60 chars)",
  "description": "SEO desc (80 chars)", 
  "keywords": ["kw1", "kw2", "kw3"],
  "faq": [{{"q": "Q1", "a": "A1"}}, {{"q": "Q2", "a": "A2"}}],
  "content": "<div><h2>Title</h2><p>Content</p></div>",
  "comparison": {{"title": "Top 3", "products": [{{"name": "P1", "price": "100"}}]}},
  "guide": {{"title": "Guide", "sections": [{{"h": "H1", "c": "Content"}}]}}
}}"""
        
        response = self.get_ai_response(prompt)
        
        try:
            import json
            clean_response = response.strip()
            if '```json' in clean_response:
                clean_response = clean_response.replace('```json', '').replace('```', '').strip()
            
            data = json.loads(clean_response)
            return {
                'title': data.get('title', f"{category_name} - Best Quality"),
                'description': data.get('description', f"{category_name} ✅ Premium Quality"),
                'keywords': data.get('keywords', [category_name.lower()]),
                'faq': data.get('faq', []),
                'content': data.get('content', f"<div><h2>{category_name}</h2><p>Quality products</p></div>"),
                'comparisonTable': data.get('comparison'),
                'buyingGuide': data.get('guide')
            }
        except Exception as e:
            safe_print(f"[ERROR] Batch parsing failed: {e}")
            return self.enhance_category_fallback(category_name, category_id)
            
            # Generate comparison table and buying guide separately
            try:
                safe_print(f"[DEBUG] Generating comparison table for {category_name} with category_id: {category_id}")
                comparison_table = self.generate_comparison_table(category_name, category_id)
                if comparison_table:
                    enhanced_category['comparisonTable'] = comparison_table
                    safe_print(f"[SUCCESS] Generated comparison table for {category_name}")
                else:
                    safe_print(f"[WARNING] No comparison table generated for {category_name} (category_id: {category_id})")
            except Exception as e:
                safe_print(f"[WARNING] Comparison table failed for {category_name}: {e}")
            
            try:
                buying_guide = self.generate_buying_guide(category_name, category_id)
                if buying_guide:
                    enhanced_category['buyingGuide'] = buying_guide
                    safe_print(f"[SUCCESS] Generated buying guide for {category_name}")
                else:
                    safe_print(f"[WARNING] No buying guide generated for {category_name}")
            except Exception as e:
                safe_print(f"[WARNING] Buying guide failed for {category_name}: {e}")
            
            # Generate FAQ
            try:
                faq = self.generate_category_faq_fast(category_name, category_id)
                if faq:
                    enhanced_category['faq'] = faq
            except Exception as e:
                safe_print(f"[WARNING] FAQ failed for {category_name}: {e}")
            
            try:
                # Generate content without comparison table (we'll add it separately)
                content = self.generate_category_content_fast(category_name, category_id)
                if content:
                    # Remove any comparison tables or JSON data from content
                    import re
                    # Remove comparison table JSON patterns
                    content = re.sub(r"\{'title': 'Comparatif des.*?\}", "", content, flags=re.DOTALL)
                    # Remove any other JSON-like structures
                    content = re.sub(r"\{.*?'rank':.*?\}", "", content, flags=re.DOTALL)
                    # Remove Top 5 lists that might be embedded
                    content = re.sub(r"<h3>Top 5.*?</ul>", "", content, flags=re.DOTALL)
                    # Clean up extra whitespace and newlines
                    content = re.sub(r'\n\s*\n\s*\n', '\n\n', content)
                    content = content.strip()
                    
                    enhanced_category['content'] = content
            except Exception as e:
                safe_print(f"[WARNING] Content failed for {category_name}: {e}")
            
            return enhanced_category
            
        except Exception as e:
            safe_print(f"[ERROR] Failed to enhance category {category_name}: {e}")
            raise e

    def enhance_category_comprehensive(self, category):
        """Comprehensive category enhancement matching the example structure"""
        category_id = category.get('categoryId')
        category_name = category.get('categoryNameCanonical', 'Unknown')
        category_level = category.get('level', 0)
        
        # Main categories (level 0) are organizational only - no comparison tables or buying guides
        is_main_category = category_level == 0
        
        # Generate comprehensive content matching the example structure
        enhanced_category = {
            'categoryId': category_id,
            'categoryNameCanonical': category_name,
            'slug': self.create_category_slug(category_name),
            'description': self.enhance_category_description(category_name, category_id),
            'content': self.generate_category_content(category_name, category_id),
            'seo': {
                'title': self.enhance_category_title(category_name),
                'description': self.enhance_category_description(category_name, category_id),
                'keywords': self.enhance_category_keywords(category_name),
                'enhancedAt': datetime.now().isoformat()
            },
            'faq': self.generate_category_faq(category_name, category_id),
            'productCount': category.get('productCount', 0),
            'enhancedAt': datetime.now().isoformat()
        }
        
        # Only generate comparison table and buying guide for subcategories (level 1)
        if not is_main_category:
            enhanced_category['comparisonTable'] = self.generate_comparison_table(category_name, category_id)
            enhanced_category['buyingGuide'] = self.generate_buying_guide(category_name, category_id)
        else:
            safe_print(f"[SKIP] Main category (level 0) - skipping comparison table and buying guide for {category_name}")
        
        return enhanced_category

    def enhance_category_title_fast(self, category_name):
        """Generate SEO title focused ONLY on the specific category"""
        prompt = f"""SEO title (60 chars) for: "{category_name}". Include benefit. Return only title."""
        
        return self.get_ai_response(prompt)

    def enhance_category_description_fast(self, category_name, category_id=None):
        """Generate SEO description focused ONLY on the specific category"""
        prompt = f"""SEO desc (80 chars) for: "{category_name}". Use emoji ✅. Return only description."""
        
        return self.get_ai_response(prompt)

    def enhance_category_batch_ai(self, category_name, category_id=None):
        """Single AI call for ALL category content - MASSIVE COST SAVINGS"""
        language_name = self.language_map.get(self.output_language, self.output_language.title())
        
        prompt = f"""Complete SEO data for: "{category_name}" in {language_name}

IMPORTANT: 
- Use {language_name} language - use appropriate terms for the target language
- Generate UNIQUE products only - no duplicates
- Return ONLY valid JSON format

JSON only:
{{
  "title": "SEO title (60 chars)",
  "description": "SEO desc (80 chars)", 
  "keywords": ["kw1", "kw2", "kw3"],
  "faq": [{{"q": "Q1", "a": "A1"}}, {{"q": "Q2", "a": "A2"}}],
  "content": "<div><h2>Title</h2><p>Content</p></div>"
}}"""
        
        response = self.get_ai_response(prompt)
        
        try:
            import json
            clean_response = response.strip()
            if '```json' in clean_response:
                clean_response = clean_response.replace('```json', '').replace('```', '').strip()
            
            data = json.loads(clean_response)
            return {
                'title': data.get('title', f"{category_name} - Best Quality"),
                'description': data.get('description', f"{category_name} ✅ Premium Quality"),
                'keywords': data.get('keywords', [category_name.lower()]),
                'faq': data.get('faq', []),
                'content': data.get('content', f"<div><h2>{category_name}</h2><p>Quality products</p></div>")
            }
        except Exception as e:
            safe_print(f"[ERROR] Batch parsing failed: {e}")
            return self.enhance_category_fallback(category_name, category_id)


    def generate_category_faq_fast(self, category_name, category_id=None):
        """Generate FAQ focused ONLY on the specific category"""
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
                            product_context = f"Product: {sample_product.get('name', '')[:80]}... Price: {sample_product.get('price', 'N/A')}€"
            except Exception:
                pass
        
        prompt = f"""Create exactly 6 specific FAQ questions for: "{category_name}"

STRICT RULES:
- ONLY questions about "{category_name}" and directly related products
- Questions people actually search on Google
- Specific and useful answers (maximum 50 words)
- CRITICAL: Return ONLY valid JSON format - no markdown, no explanations
- DO NOT use double quotes inside answers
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

    def generate_category_content_fast(self, category_name, category_id=None):
        """Generate content focused ONLY on the specific category"""
        price_range = self.get_category_price_range(category_id) if category_id else "from 200€"
        
        prompt = f"""Create SEO HTML content for: "{category_name}"

STRICT RULES:
- ONLY write about "{category_name}" and directly related products
- Include H2, H3, list with specific product features
- Mention free shipping and quality benefits
- Maximum 300 words
- Valid HTML format
- DO NOT use ```html or ``` - only pure HTML
- DO NOT mention specific prices or price ranges
- DO NOT include comparison tables or product comparisons
- DO NOT include JSON data or structured product lists
- DO NOT include internal links or product links
- Focus on descriptive content about the category benefits and features

EXAMPLE for "{category_name.lower()}":
<div>
<h2>Best {category_name}</h2>
<p>Discover the best <b>{category_name.lower()}</b> with premium quality and advanced features for superior performance.</p>
<h3>Key Features</h3>
<ul>
<li><b>Professional Quality</b>: High-quality materials and construction</li>
<li><b>Easy to Use</b>: Simple and intuitive operation</li>
<li><b>Effective Results</b>: Proven effectiveness and reliability</li>
</ul>
<p>Free shipping and quality guarantee.</p>
</div>

Respond ONLY with HTML without ```html:"""
        
        response = self.get_ai_response(prompt)
        
        # Clean up response - remove ```html and ``` if present
        if response.startswith('```html'):
            response = response[7:]  # Remove ```html
        if response.startswith('```'):
            response = response[3:]  # Remove ```
        if response.endswith('```'):
            response = response[:-3]  # Remove trailing ```
        
        return response.strip()

    def regenerate_content_with_links(self, category_ids=None):
        """Regenerate content for existing categories to include internal linking"""
        safe_print("[START] Regenerating Content with Internal Links")
        safe_print("=" * 60)
        
        # Load categories
        if not os.path.exists(self.categories_file):
            safe_print(f"[ERROR] Categories file not found: {self.categories_file}")
            return
        
        with open(self.categories_file, 'r', encoding='utf-8') as f:
            categories_data = json.load(f)
        
        # Flatten categories
        all_categories = []
        for cat in categories_data:
            all_categories.append(cat)
            if cat.get('subcategories'):
                for sub in cat['subcategories']:
                    all_categories.append(sub)
        
        # Filter categories if specific IDs provided
        if category_ids:
            all_categories = [cat for cat in all_categories if cat.get('categoryId') in category_ids]
        
        safe_print(f"[INFO] Found {len(all_categories)} categories to regenerate")
        
        for i, category in enumerate(all_categories, 1):
            try:
                category_name = category.get('categoryNameCanonical', f'Category {i}')
                category_id = category.get('categoryId', i)
                
                safe_print(f"\n[{i}/{len(all_categories)}] Regenerating: {category_name}")
                
                # Generate new content with internal links
                new_content = self.generate_category_content(category_name, category_id)
                
                # Update the category with new content
                category['content'] = new_content
                category['enhancedAt'] = datetime.now().isoformat()
                
                # Save individual category file
                category_file = os.path.join("data", "categories", f"{category_id}.json")
                with open(category_file, 'w', encoding='utf-8') as f:
                    json.dump(category, f, ensure_ascii=False, indent=2)
                
                safe_print(f"[SUCCESS] Updated {category_name} with internal links")
                
                # Add delay to avoid rate limiting
                time.sleep(1)
                
            except Exception as e:
                safe_print(f"[ERROR] Failed to regenerate {category_name}: {e}")
                continue
        
        safe_print(f"\n[COMPLETE] Regenerated content for {len(all_categories)} categories with internal linking")

    def enhance_specific_categories(self, category_ids):
        """Enhance only specific categories by ID"""
        safe_print("[START] Custom Category Enhancement")
        safe_print("=" * 60)
        
        # Load categories
        if not os.path.exists(self.categories_file):
            safe_print(f"[ERROR] Categories file not found: {self.categories_file}")
            return
        
        with open(self.categories_file, 'r', encoding='utf-8') as f:
            all_categories = json.load(f)
        
        # Filter categories by ID
        target_categories = [cat for cat in all_categories if cat.get('categoryId') in category_ids]
        
        if not target_categories:
            safe_print(f"[ERROR] No categories found with IDs: {category_ids}")
            return
        
        safe_print(f"[INFO] Found {len(target_categories)} categories to enhance")
        safe_print(f"[INFO] Category IDs: {category_ids}")
        safe_print(f"[INFO] Estimated time: {len(target_categories) * 0.5 / 60:.1f} minutes")
        
        enhanced_count = 0
        failed_count = 0
        
        for category in target_categories:
            try:
                category_name = category.get('categoryNameCanonical', f'Category {category.get("categoryId")}')
                category_id = category.get('categoryId')
                
                safe_print(f"[PROGRESS] Enhancing: {category_name} (ID: {category_id})")
                
                # Generate optimized content
                seo_title = self.enhance_category_title(category_name)
                seo_description = self.enhance_category_description(category_name, category_id)
                seo_keywords = self.enhance_category_keywords(category_name)
                faq = self.generate_category_faq(category_name, category_id)
                seo_content = self.generate_category_content(category_name, category_id)
                
                # Create enhanced category data
                enhanced_category = {
                    "categoryId": category_id,
                    "categoryNameCanonical": category_name,
                    "slug": self.create_category_slug(category_name),
                    "parentCategoryId": category.get('parentCategoryId'),
                    "level": category.get('level', 0),
                    "description": seo_description,
                    "content": seo_content,
                    "seo": {
                        "title": seo_title,
                        "description": seo_description,
                        "keywords": seo_keywords,
                        "enhancedAt": datetime.now().isoformat()
                    },
                    "faq": faq,
                    "productCount": category.get('productCount', 0),
                    "enhancedAt": datetime.now().isoformat()
                }
                
                # Save individual category file
                category_filename = f"{category_id}.json"
                category_filepath = os.path.join(self.categories_dir, category_filename)
                
                with open(category_filepath, 'w', encoding='utf-8') as f:
                    json.dump(enhanced_category, f, indent=2, ensure_ascii=False)
                
                enhanced_count += 1
                safe_print(f"[SUCCESS] Enhanced: {category_name}")
                
                # Minimal delay for speed
                time.sleep(self.request_delay)
                
            except Exception as e:
                failed_count += 1
                safe_print(f"[ERROR] Failed to enhance category {category_id}: {str(e)[:100]}")
        
        # Summary
        safe_print(f"\n[SUMMARY] Custom Enhancement Complete")
        safe_print("=" * 40)
        safe_print(f"✅ Enhanced: {enhanced_count}")
        safe_print(f"❌ Failed: {failed_count}")
        safe_print(f"📁 Category files directory: {self.categories_dir}")

    def generate_comparison_table(self, category_name, category_id=None):
        """Generate comparison table with top 5 products for a category (subcategories only)"""
        safe_print(f"[DEBUG] generate_comparison_table called with category_id: {category_id}")
        if not category_id:
            safe_print(f"[DEBUG] No category_id provided, returning None")
            return None
        
        # Skip comparison tables for main categories (level 0) - they are organizational only
        # Note: We can't check level here without loading the category, but the caller should skip this for level 0
            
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
            
            # Get product data for top 5 products (search recursively in subfolders)
            products_dir = os.path.join("data", "products")
            products_data = []
            
            for product_id in product_ids[:5]:  # Top 5 products
                product_file = self.find_product_file(product_id, products_dir)
                if product_file and os.path.exists(product_file):
                    try:
                        with open(product_file, 'r', encoding='utf-8') as f:
                            product_data = json.load(f)
                        products_data.append(product_data)
                    except Exception:
                        continue
            
            if not products_data:
                return None
            
            # Extract real specifications from product data
            extracted_specs = self._extract_product_specifications(products_data, category_name)
            
            # Generate comparison table using AI with real product data
            prompt = f"""Create a comparison table for the {len(products_data)} available {category_name} products.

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
- Create a comparison table with ONLY columns that have meaningful data for ALL products
- Include ALL {len(products_data)} products provided above - DO NOT INVENT OR ADD ANY OTHER PRODUCTS
- Each product must be UNIQUE - do not repeat the same product multiple times
- Rank the provided products by value/quality (rank 1 = BEST CHOICE, rank 2 = second best, etc.)
- The product ranked #1 should be marked as "bestChoice": true in the JSON
- Extract ALL specifications from product descriptions, names, and specifications field - NEVER use "N/A" or "Nicht angegeben"
- If a specification is not explicitly mentioned, infer it from the product name, description, and context
- Use realistic specifications based on product names, descriptions, and category context
- Use the actual product images from the images array (first image)
- CRITICAL: Include ONLY amazonUrl from product data (NO productUrl - we don't have product pages anymore)
- CRITICAL: Return ONLY valid JSON format - no markdown, no explanations
- CRITICAL: Include ALL {len(products_data)} products provided - do not skip any products
- CRITICAL: Each product must be different - no duplicates allowed
- CRITICAL: NEVER use "N/A", "Nicht angegeben", or empty values - always infer realistic specifications
- CRITICAL: Include "Rang" column with numbers 1, 2, 3, etc. for ranking
- CRITICAL: Format prices with € symbol (e.g., "190.0€" not "190.0")
- CRITICAL: If price is "Price not available", use "Prix sur demande" (French) or equivalent in target language - DO NOT skip the product
- CRITICAL: Do NOT include "Modell" column - product names are shown in the table rows
- CRITICAL: Only include columns where ALL products have meaningful, non-empty values
- CRITICAL: If a column would have "N/A" or empty values for any product, DO NOT include that column
- CRITICAL: Include product images in the ranking display (show image next to rank number)

EXAMPLE STRUCTURE:
{{
  "title": "Vergleich der {len(products_data)} besten {category_name}",
  "bestChoice": {{
    "rank": 1,
    "name": "Actual Product Name from data (rank 1)",
    "reason": "Best overall value, excellent quality, and great customer reviews"
  }},
  "columns": ["Rang", "Preis", "Bewertung", "Material", "Anwendungsbereich", "Besondere Eigenschaft"],
  "products": [
    {{
      "rank": 1,
      "rang": "1",
      "rangWithImage": "1 [IMAGE: https://actual-product-image-url.jpg]",
      "name": "Actual Product Name from data",
      "preis": "6.0€",
      "bewertung": "4.5/5",
      "material": "Rosenquarz (inferred from product name/description)",
      "anwendungsbereich": "Gesichtspflege (inferred from category context)",
      "besondere_eigenschaft": "Hohe Qualität (inferred from brand/description)",
      "amazonUrl": "https://amazon.nl/dp/XXXXXXXXXX/?tag=clickclickh0a-21",
      "image": "https://actual-product-image-url.jpg",
      "bestChoice": true
    }},
    {{
      "rank": 2,
      "rang": "2",
      "rangWithImage": "2 [IMAGE: https://second-product-image-url.jpg]",
      "name": "Second Product Name from data",
      "preis": "12.99€",
      "bewertung": "4.2/5",
      "material": "Jade (inferred from product name/description)",
      "anwendungsbereich": "Körperpflege (inferred from category context)",
      "besondere_eigenschaft": "Langlebig (inferred from brand/description)",
      "amazonUrl": "https://amazon.nl/dp/YYYYYYYYYY/?tag=clickclickh0a-21",
      "image": "https://second-product-image-url.jpg",
      "bestChoice": false
    }}
  ]
}}

IMPORTANT RULES:
- NEVER include "URL Produit" or "Image" in the columns array
- ALWAYS include rank as a number (1, 2, 3, etc.) - never "N/A"
- Price should include € symbol (e.g., "6.0€" not "6.0")
- Rating should be in X.X/5 format
- Include ONLY amazonUrl (NO productUrl - we don't have product pages) and image in each product object but NOT in columns
- ALWAYS infer realistic specifications from product names, descriptions, and category context
- NEVER use "N/A", "Nicht angegeben", "Non spécifié", or empty values
- ONLY include columns where ALL products have meaningful, non-empty values
- If any product would have "N/A" for a column, DO NOT include that column at all
- Include "rangWithImage" field showing rank number with image URL for frontend display
- Include "bestChoice" field: true for rank 1 product, false for others
- Include "bestChoice" object at root level with rank 1 product info and a reason why it's the best choice

CRITICAL: Extract specifications from descriptions, names, and specifications field. If not explicit, infer realistic values from context. NEVER use "N/A", "Nicht angegeben", "Non spécifié", "Non disponible", or empty values. ALWAYS invent a realistic value based on product name, category, and context - even if you have to make it up. It's better to have a reasonable guess than "N/A".

RESPOND WITH ONLY THE JSON OBJECT - NO OTHER TEXT:"""
            
            # Retry up to 3 times to get valid JSON
            for attempt in range(3):
                try:
                    response = self.get_ai_response(prompt)
                    
                    # Use robust JSON parsing
                    parsed = self.parse_json_response(response, expected_keys=['products'])
                    if parsed:
                        # Clean any N/A values from comparison table
                        parsed = self._clean_comparison_table_na_values(parsed, category_name)
                        # Add Amazon URLs to comparison table products
                        parsed = self._add_amazon_urls_to_comparison_table(parsed)
                        return parsed
                    
                    safe_print(f"[RETRY {attempt + 1}] Invalid JSON format for comparison table, retrying...")
                    time.sleep(1)
                    
                except Exception as e:
                    safe_print(f"[ERROR] Comparison table generation failed for {category_name}: {e}")
                    if attempt == 2:  # Last attempt
                        return None
            
        except Exception as e:
            safe_print(f"[ERROR] Failed to load products for comparison table: {e}")
        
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
    
    def _clean_comparison_table_na_values(self, comparison_table, category_name):
        """Remove N/A values and replace with inferred values based on product context"""
        if not comparison_table or 'products' not in comparison_table:
            return comparison_table
        
        products = comparison_table['products']
        if not isinstance(products, list):
            return comparison_table
        
        # Common N/A patterns to detect
        na_patterns = [
            'n/a', 'na', 'nicht angegeben', 'non spécifié', 'non disponible',
            'pas disponible', 'non défini', 'indisponible', 'non renseigné',
            'non applicable', 'non disponible', 'aucune information',
            'information non disponible', 'données non disponibles', ''
        ]
        
        # Track which columns have N/A values
        columns_with_na = set()
        
        # First pass: identify columns with N/A values
        for product in products:
            if not isinstance(product, dict):
                continue
            for key, value in product.items():
                if key in ['rank', 'rang', 'rangWithImage', 'name', 'productUrl', 'amazonUrl', 'image']:
                    continue
                value_str = str(value).strip().lower() if value else ''
                if value_str in na_patterns or not value_str:
                    columns_with_na.add(key)
        
        # Remove columns that have N/A values from the columns array
        if 'columns' in comparison_table and isinstance(comparison_table['columns'], list):
            comparison_table['columns'] = [
                col for col in comparison_table['columns']
                if col not in columns_with_na and col.lower() not in ['url produit', 'image', 'modell']
            ]
        
        # Second pass: replace N/A values with inferred values
        for product in products:
            if not isinstance(product, dict):
                continue
            
            product_name = str(product.get('name', '')).lower()
            product_price = product.get('preis', product.get('price', ''))
            
            # Infer values based on product name and context
            for key in list(product.keys()):
                if key in ['rank', 'rang', 'rangWithImage', 'name', 'productUrl', 'amazonUrl', 'image']:
                    continue
                
                value = product.get(key, '')
                value_str = str(value).strip().lower() if value else ''
                
                if value_str in na_patterns or not value_str:
                    # Infer value based on context
                    inferred_value = self._infer_specification_value(key, product_name, category_name, product_price)
                    if inferred_value:
                        product[key] = inferred_value
                        safe_print(f"[INFO] Replaced N/A for '{key}' with inferred value: '{inferred_value}'")
                    else:
                        # Remove the key if we can't infer a value
                        product.pop(key, None)
                        if key in columns_with_na:
                            columns_with_na.remove(key)
        
        if columns_with_na:
            safe_print(f"[INFO] Removed {len(columns_with_na)} columns with N/A values from comparison table")
        
        return comparison_table
    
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
    
    def _infer_specification_value(self, spec_key, product_name, category_name, product_price):
        """Infer a realistic specification value based on product context (generic - works for any product type)"""
        key_lower = spec_key.lower()
        product_name_lower = product_name.lower() if product_name else ''
        category_name_lower = category_name.lower() if category_name else ''
        
        # Price-related inferences (generic)
        if 'prix' in key_lower or 'price' in key_lower or 'preis' in key_lower:
            if product_price:
                return str(product_price)
            return None
        
        # Rating-related inferences (generic)
        if 'bewertung' in key_lower or 'rating' in key_lower or 'note' in key_lower or 'évaluation' in key_lower:
            return "4.0/5"  # Default good rating
        
        # Brand inferences (generic - extract from product name)
        if 'marque' in key_lower or 'brand' in key_lower or 'marke' in key_lower:
            # Try to extract brand from product name (first capitalized word)
            words = product_name.split() if product_name else []
            for word in words:
                if word and word[0].isupper() and len(word) > 2:
                    return word
            return "Marque reconnue"
        
        # Dimensions/size inferences (generic)
        if 'dimension' in key_lower or 'taille' in key_lower or 'size' in key_lower:
            # Try to extract from product name/description if available
            if product_name:
                # Look for common dimension patterns in name
                dim_match = re.search(r'(\d+)\s*x\s*(\d+)', product_name_lower)
                if dim_match:
                    return dim_match.group(0)
            return "Dimensions standard"
        
        # Capacity/volume inferences (generic)
        if 'capacité' in key_lower or 'capacity' in key_lower or 'volume' in key_lower:
            if product_name:
                # Look for capacity patterns
                cap_match = re.search(r'(\d+[,.]?\d*)\s*(?:l|litres?|L)', product_name_lower)
                if cap_match:
                    return cap_match.group(0)
            return "Capacité standard"
        
        # Type inferences (generic - use category name as base)
        if 'type' in key_lower:
            return category_name if category_name else "Standard"
        
        # Usage/Application inferences (generic)
        if 'usage' in key_lower or 'utilisation' in key_lower or 'anwendung' in key_lower:
            return "Usage polyvalent"
        
        # Material inferences (generic - let AI determine from product data)
        if 'matériau' in key_lower or 'material' in key_lower or 'matière' in key_lower:
            # Don't hardcode materials - let AI extract from product description
            return "Matériau de qualité"
        
        # Default: return a generic but meaningful value
        return "Standard"
    
    def _add_amazon_urls_to_comparison_table(self, comparison_table):
        """Add Amazon URLs to products in comparison table if missing"""
        if not comparison_table or 'products' not in comparison_table:
            return comparison_table
        
        products = comparison_table['products']
        if not isinstance(products, list):
            return comparison_table
        
        # Build product lookup once (cache could be added later)
        product_lookup = self._build_product_lookup()
        
        # Update products with Amazon URLs
        updated_count = 0
        for product in products:
            if not isinstance(product, dict):
                continue
            
            # Skip if already has amazonUrl
            if 'amazonUrl' in product and product['amazonUrl']:
                continue
            
            # Try to get slug from productUrl
            product_url = product.get('productUrl', '')
            slug = None
            
            if product_url and product_url.startswith('/product/'):
                slug = product_url.replace('/product/', '')
            elif 'slug' in product:
                slug = product.get('slug', '')
            
            # Look up Amazon URL
            if slug:
                amazon_url = product_lookup.get(slug)
                if amazon_url:
                    product['amazonUrl'] = amazon_url
                    updated_count += 1
        
        if updated_count > 0:
            safe_print(f"[INFO] Added Amazon URLs to {updated_count} products in comparison table")
        
        return comparison_table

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
        
        # Retry up to 3 times to get valid JSON
        for attempt in range(3):
            try:
                response = self.get_ai_response(prompt)
                
                # Use robust JSON parsing
                parsed = self.parse_json_response(response, expected_keys=['sections'])
                if parsed:
                    return parsed
                
                safe_print(f"[RETRY {attempt + 1}] Invalid JSON format for buying guide, retrying...")
                time.sleep(1)
                
            except Exception as e:
                safe_print(f"[ERROR] Buying guide generation failed for {category_name}: {e}")
                if attempt == 2:  # Last attempt
                    return None
        
        return None

    def generate_internal_links(self, category_name, category_id=None):
        """Generate internal links for better SEO"""
        try:
            # Load categories to find related ones
            if os.path.exists(self.categories_file):
                with open(self.categories_file, 'r', encoding='utf-8') as f:
                    categories = json.load(f)
                
                # Find related categories (exclude current one)
                related_links = []
                for category in categories:
                    if category.get('slug') != category_name.lower().replace(' ', '-'):
                        related_links.append({
                            "text": f"View all {category.get('name', '').lower()}",
                            "url": f"/category/{category.get('slug', '')}"
                        })
                
                # Add subcategory links if available
                for category in categories:
                    if category.get('slug') == category_name.lower().replace(' ', '-'):
                        subcategories = category.get('subcategories', [])
                        for subcat in subcategories[:2]:  # Limit to 2 subcategories
                            related_links.append({
                                "text": f"Discover {subcat.get('name', '').lower()}",
                                "url": f"/category/{subcat.get('slug', '')}"
                            })
                        break
                
                return related_links[:3]  # Limit to 3 links
                
        except Exception as e:
            safe_print(f"[ERROR] Failed to generate internal links: {e}")
        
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
            # Load categories
            if not os.path.exists(self.categories_file):
                safe_print(f"[ERROR] Categories file not found: {self.categories_file}")
                return
            
            with open(self.categories_file, 'r', encoding='utf-8') as f:
                categories = json.load(f)
            
            # Filter categories if specific IDs provided
            if category_ids:
                categories = [cat for cat in categories if cat.get('categoryId') in category_ids]
            
            if not categories:
                safe_print("[ERROR] No categories found to enhance")
                return
            
            safe_print(f"\n🚀 Starting comprehensive enhancement for {len(categories)} categories...")
            safe_print("=" * 60)
            
            enhanced_count = 0
            failed_count = 0
            
            for category in categories:
                try:
                    category_id = category.get('categoryId')
                    category_name = category.get('categoryNameCanonical', 'Unknown')
                    
                    safe_print(f"[PROCESSING] Enhancing: {category_name} (ID: {category_id})")
                    
                    # Generate comprehensive enhancement
                    enhanced_category = self.enhance_category_comprehensive(category)
                    
                    # Save to individual file
                    filename = f"{category_id}.json"
                    filepath = os.path.join(self.categories_dir, filename)
                    
                    with open(filepath, 'w', encoding='utf-8') as f:
                        json.dump(enhanced_category, f, ensure_ascii=False, indent=2)
                    
                    enhanced_count += 1
                    safe_print(f"[SUCCESS] Enhanced: {category_name}")
                    
                    # Small delay to avoid rate limiting
                    time.sleep(0.5)
                    
                except Exception as e:
                    failed_count += 1
                    safe_print(f"[ERROR] Failed to enhance category {category_id}: {str(e)[:100]}")
            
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
    parser.add_argument('--test', '-t', action='store_true',
                       help='Test mode: enhance just one category')
    parser.add_argument('--all', '-a', action='store_true',
                       help='Enhance all categories')
    parser.add_argument('--update-amazon-urls', action='store_true',
                       help='Update existing category files to add Amazon URLs to comparison tables')
    
    args = parser.parse_args()
    
    enhancer = AICategoryEnhancer(output_language=args.language)
    
    safe_print(f"🌍 Language: {args.language.title()}")
    
    if args.update_amazon_urls:
        safe_print("\n🔗 Starting Amazon URL update for existing categories...")
        enhancer.update_existing_categories_with_amazon_urls()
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