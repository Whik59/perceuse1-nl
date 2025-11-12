#!/usr/bin/env python3
"""
AI Category Generator using Gemini 2.5 Flash
Generates comprehensive category hierarchies based on keywords
"""

import json
import os
import re
import time
import google.generativeai as genai

def safe_print(message):
    """Thread-safe print function that handles encoding issues"""
    try:
        print(message)
    except UnicodeEncodeError:
        print(message.encode('utf-8', errors='ignore').decode('utf-8'))

class AICategoryGenerator:
    def __init__(self, api_key=None, language='french'):
        self.language = language
        self.api_key = api_key or "AIzaSyDvIvu_NDKRL_4JBNiNW45Z4PoufPNShc0"
        
        # Language mapping
        self.language_map = {
            'french': 'French',
            'german': 'German', 
            'spanish': 'Spanish',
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
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
        # Use Flash for category generation (cheaper, still high quality for structured data)
        self.model = genai.GenerativeModel('gemini-2.5-pro')
        
    def _parse_json_response(self, response):
        """Parse JSON response from AI with multiple fallback strategies"""
        # Strategy 1: Try direct parsing
        try:
            data = json.loads(response)
            categories = data.get('categories', [])
            if categories:
                return categories
        except json.JSONDecodeError:
            pass
        
        # Strategy 2: Extract JSON object by finding complete braces
        try:
            json_extract = self._extract_json_object(response)
            if json_extract:
                data = json.loads(json_extract)
                categories = data.get('categories', [])
                if categories:
                    safe_print(f"✅ Successfully parsed JSON after extraction")
                    return categories
        except (json.JSONDecodeError, Exception) as e:
            safe_print(f"⚠️ JSON extraction failed: {e}")
        
        # Strategy 3: Try regex fallback
        try:
            json_match = re.search(r'\{(?:[^{}]|(?:\{[^{}]*\}))*\}', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                categories = data.get('categories', [])
                if categories:
                    safe_print(f"✅ Successfully parsed JSON using fallback regex")
                    return categories
        except (json.JSONDecodeError, Exception):
            pass
        
        # All strategies failed - save debug info
        safe_print(f"❌ All JSON parsing strategies failed")
        safe_print(f"📄 Saving raw response for debugging...")
        debug_file = "data/category_generation_debug.json"
        os.makedirs(os.path.dirname(debug_file), exist_ok=True)
        with open(debug_file, 'w', encoding='utf-8') as f:
            f.write(response)
        safe_print(f"💾 Raw response saved to: {debug_file}")
        return []
    
    def _extract_json_object(self, text):
        """Extract complete JSON object from text by matching braces"""
        brace_count = 0
        in_string = False
        escape_next = False
        start_pos = text.find('{')
        
        if start_pos == -1:
            return None
        
        for i in range(start_pos, len(text)):
            char = text[i]
            
            if escape_next:
                escape_next = False
                continue
            
            if char == '\\':
                escape_next = True
                continue
            
            if char == '"' and not escape_next:
                in_string = not in_string
                continue
            
            if not in_string:
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        return text[start_pos:i + 1]
        
        return None
    
    def _get_category_names_for_language(self):
        """Get category type names in the target language (short and simple)"""
        category_names_map = {
            'french': {
                'type_usage': 'Par Type',
                'capacity': 'Par Taille',  # Will be adapted by AI based on product type
                'usage_material': 'Par Matériau',
                'price': 'Par Prix',
                'features': 'Par Fonctionnalité',
                'brands': 'Par Marque',
                'color': 'Par Style',
                'usage_intention': 'Par Usage',
                'accessories': 'Pièces et Accessoires'
            },
            'english': {
                'type_usage': 'By Type',
                'capacity': 'By Size',  # Will be adapted by AI based on product type
                'usage_material': 'By Material',
                'price': 'By Price',
                'features': 'By Features',
                'brands': 'By Brand',
                'color': 'By Style',
                'usage_intention': 'By Usage',
                'accessories': 'Parts and Accessories'
            },
            'german': {
                'type_usage': 'Nach Typ',
                'capacity': 'Nach Größe',  # Will be adapted by AI based on product type
                'usage_material': 'Nach Material',
                'price': 'Nach Preis',
                'features': 'Nach Funktionen',
                'brands': 'Nach Marke',
                'color': 'Nach Stil',
                'usage_intention': 'Nach Verwendung',
                'accessories': 'Teile und Zubehör'
            },
            'spanish': {
                'type_usage': 'Por Tipo',
                'capacity': 'Por Tamaño',  # Will be adapted by AI based on product type
                'usage_material': 'Por Material',
                'price': 'Por Precio',
                'features': 'Por Características',
                'brands': 'Por Marca',
                'color': 'Por Estilo',
                'usage_intention': 'Por Uso',
                'accessories': 'Piezas y Accesorios'
            },
            'italian': {
                'type_usage': 'Per Tipo',
                'capacity': 'Per Dimensione',  # Will be adapted by AI based on product type
                'usage_material': 'Per Materiale',
                'price': 'Per Prezzo',
                'features': 'Per Caratteristiche',
                'brands': 'Per Marca',
                'color': 'Per Stile',
                'usage_intention': 'Per Uso',
                'accessories': 'Parti e Accessori'
            },
            'dutch': {
                'type_usage': 'Op Type',
                'capacity': 'Op Grootte',  # Will be adapted by AI based on product type
                'usage_material': 'Op Materiaal',
                'price': 'Op Prijs',
                'features': 'Op Functionaliteit',
                'brands': 'Op Merk',
                'color': 'Op Stijl',
                'usage_intention': 'Op Gebruik',
                'accessories': 'Onderdelen en Accessoires'
            },
            'polish': {
                'type_usage': 'Według Typu',
                'capacity': 'Według Rozmiaru',  # Will be adapted by AI based on product type
                'usage_material': 'Według Materiału',
                'price': 'Według Ceny',
                'features': 'Według Funkcjonalności',
                'brands': 'Według Marki',
                'color': 'Według Stylu',
                'usage_intention': 'Według Użycia',
                'accessories': 'Części i Akcesoria'
            }
        }
        
        # Default to English if language not found
        return category_names_map.get(self.language, category_names_map['english'])
    
    def get_price_ranges(self, keyword):
        """
        Generate standardized price ranges for a product type.
        Returns a list of price range dictionaries with lowPrice, highPrice, and name templates.
        
        IMPORTANT: Prices are stored in CENTS (not euros) to avoid floating-point precision issues.
        - 5000 cents = 50 euros
        - 10000 cents = 100 euros
        - When displaying, divide by 100 to get euros
        - When comparing with product prices (which are in euros), convert category prices: priceRange / 100
        """
        # Default price ranges (in CENTS) - can be adjusted per product type
        # NOTE: All prices are in cents. 5000 = 50€, 10000 = 100€, etc.
        price_ranges = [
            {'lowPrice': 0, 'highPrice': 5000, 'nameKey': 'under_50'},      # Under 50€ (0-5000 cents)
            {'lowPrice': 5000, 'highPrice': 10000, 'nameKey': '50_100'},    # 50-100€
            {'lowPrice': 10000, 'highPrice': 15000, 'nameKey': '100_150'},  # 100-150€
            {'lowPrice': 15000, 'highPrice': 20000, 'nameKey': '150_200'},  # 150-200€
            {'lowPrice': 20000, 'highPrice': 30000, 'nameKey': '200_300'},  # 200-300€
            {'lowPrice': 30000, 'highPrice': 50000, 'nameKey': '300_500'},  # 300-500€
            {'lowPrice': 50000, 'highPrice': 100000, 'nameKey': '500_1000'}, # 500-1000€
            {'lowPrice': 100000, 'highPrice': None, 'nameKey': 'over_1000'}, # Over 1000€
        ]
        
        # Adjust ranges based on product type (keyword)
        keyword_lower = keyword.lower()
        
        # Low-price products (drones, small electronics, accessories)
        if any(term in keyword_lower for term in ['drone', 'accessoire', 'accessory', 'cable', 'casque', 'headphone']):
            price_ranges = [
                {'lowPrice': 0, 'highPrice': 5000, 'nameKey': 'under_50'},
                {'lowPrice': 5000, 'highPrice': 10000, 'nameKey': '50_100'},
                {'lowPrice': 10000, 'highPrice': 20000, 'nameKey': '100_200'},
                {'lowPrice': 20000, 'highPrice': 50000, 'nameKey': '200_500'},
                {'lowPrice': 50000, 'highPrice': 100000, 'nameKey': '500_1000'},
                {'lowPrice': 100000, 'highPrice': 200000, 'nameKey': '1000_2000'},
                {'lowPrice': 200000, 'highPrice': None, 'nameKey': 'over_2000'},
            ]
        # Mid-price products (appliances, furniture)
        elif any(term in keyword_lower for term in ['airfryer', 'aspirateur', 'blender', 'chaise', 'table', 'sofa', 'canapé']):
            price_ranges = [
                {'lowPrice': 0, 'highPrice': 5000, 'nameKey': 'under_50'},
                {'lowPrice': 5000, 'highPrice': 10000, 'nameKey': '50_100'},
                {'lowPrice': 10000, 'highPrice': 15000, 'nameKey': '100_150'},
                {'lowPrice': 15000, 'highPrice': 25000, 'nameKey': '150_250'},
                {'lowPrice': 25000, 'highPrice': 50000, 'nameKey': '250_500'},
                {'lowPrice': 50000, 'highPrice': 100000, 'nameKey': '500_1000'},
                {'lowPrice': 100000, 'highPrice': None, 'nameKey': 'over_1000'},
            ]
        # High-price products (premium electronics, luxury items)
        elif any(term in keyword_lower for term in ['premium', 'luxe', 'luxury', 'professionnel', 'professional']):
            price_ranges = [
                {'lowPrice': 0, 'highPrice': 10000, 'nameKey': 'under_100'},
                {'lowPrice': 10000, 'highPrice': 25000, 'nameKey': '100_250'},
                {'lowPrice': 25000, 'highPrice': 50000, 'nameKey': '250_500'},
                {'lowPrice': 50000, 'highPrice': 100000, 'nameKey': '500_1000'},
                {'lowPrice': 100000, 'highPrice': 200000, 'nameKey': '1000_2000'},
                {'lowPrice': 200000, 'highPrice': 500000, 'nameKey': '2000_5000'},
                {'lowPrice': 500000, 'highPrice': None, 'nameKey': 'over_5000'},
            ]
        
        # Name templates by language
        name_templates = {
            'french': {
                'under_50': '{keyword} moins de 50€',
                '50_100': '{keyword} entre 50€ et 100€',
                '100_150': '{keyword} entre 100€ et 150€',
                '150_200': '{keyword} entre 150€ et 200€',
                '200_300': '{keyword} entre 200€ et 300€',
                '300_500': '{keyword} entre 300€ et 500€',
                '500_1000': '{keyword} entre 500€ et 1000€',
                'over_1000': '{keyword} plus de 1000€',
                '100_200': '{keyword} entre 100€ et 200€',
                '200_500': '{keyword} entre 200€ et 500€',
                '1000_2000': '{keyword} entre 1000€ et 2000€',
                'over_2000': '{keyword} plus de 2000€',
                '150_250': '{keyword} entre 150€ et 250€',
                '250_500': '{keyword} entre 250€ et 500€',
                'under_100': '{keyword} moins de 100€',
                '100_250': '{keyword} entre 100€ et 250€',
                '2000_5000': '{keyword} entre 2000€ et 5000€',
                'over_5000': '{keyword} plus de 5000€',
            },
            'dutch': {
                'under_50': '{keyword} onder de 50€',
                '50_100': '{keyword} tussen 50€ en 100€',
                '100_150': '{keyword} tussen 100€ en 150€',
                '150_200': '{keyword} tussen 150€ en 200€',
                '200_300': '{keyword} tussen 200€ en 300€',
                '300_500': '{keyword} tussen 300€ en 500€',
                '500_1000': '{keyword} tussen 500€ en 1000€',
                'over_1000': '{keyword} boven de 1000€',
                '100_200': '{keyword} tussen 100€ en 200€',
                '200_500': '{keyword} tussen 200€ en 500€',
                '1000_2000': '{keyword} tussen 1000€ en 2000€',
                'over_2000': '{keyword} boven de 2000€',
                '150_250': '{keyword} tussen 150€ en 250€',
                '250_500': '{keyword} tussen 250€ en 500€',
                'under_100': '{keyword} onder de 100€',
                '100_250': '{keyword} tussen 100€ en 250€',
                '2000_5000': '{keyword} tussen 2000€ en 5000€',
                'over_5000': '{keyword} boven de 5000€',
            },
            'english': {
                'under_50': '{keyword} under $50',
                '50_100': '{keyword} $50-$100',
                '100_150': '{keyword} $100-$150',
                '150_200': '{keyword} $150-$200',
                '200_300': '{keyword} $200-$300',
                '300_500': '{keyword} $300-$500',
                '500_1000': '{keyword} $500-$1000',
                'over_1000': '{keyword} over $1000',
                '100_200': '{keyword} $100-$200',
                '200_500': '{keyword} $200-$500',
                '1000_2000': '{keyword} $1000-$2000',
                'over_2000': '{keyword} over $2000',
                '150_250': '{keyword} $150-$250',
                '250_500': '{keyword} $250-$500',
                'under_100': '{keyword} under $100',
                '100_250': '{keyword} $100-$250',
                '2000_5000': '{keyword} $2000-$5000',
                'over_5000': '{keyword} over $5000',
            },
            'german': {
                'under_50': '{keyword} unter 50€',
                '50_100': '{keyword} 50€-100€',
                '100_150': '{keyword} 100€-150€',
                '150_200': '{keyword} 150€-200€',
                '200_300': '{keyword} 200€-300€',
                '300_500': '{keyword} 300€-500€',
                '500_1000': '{keyword} 500€-1000€',
                'over_1000': '{keyword} über 1000€',
                '100_200': '{keyword} 100€-200€',
                '200_500': '{keyword} 200€-500€',
                '1000_2000': '{keyword} 1000€-2000€',
                'over_2000': '{keyword} über 2000€',
                '150_250': '{keyword} 150€-250€',
                '250_500': '{keyword} 250€-500€',
                'under_100': '{keyword} unter 100€',
                '100_250': '{keyword} 100€-250€',
                '2000_5000': '{keyword} 2000€-5000€',
                'over_5000': '{keyword} über 5000€',
            },
            'italian': {
                'under_50': '{keyword} sotto i 50€',
                '50_100': '{keyword} tra 50€ e 100€',
                '100_150': '{keyword} tra 100€ e 150€',
                '150_200': '{keyword} tra 150€ e 200€',
                '200_300': '{keyword} tra 200€ e 300€',
                '300_500': '{keyword} tra 300€ e 500€',
                '500_1000': '{keyword} tra 500€ e 1000€',
                'over_1000': '{keyword} oltre 1000€',
                '100_200': '{keyword} tra 100€ e 200€',
                '200_500': '{keyword} tra 200€ e 500€',
                '1000_2000': '{keyword} tra 1000€ e 2000€',
                'over_2000': '{keyword} oltre 2000€',
                '150_250': '{keyword} tra 150€ e 250€',
                '250_500': '{keyword} tra 250€ e 500€',
                'under_100': '{keyword} sotto i 100€',
                '100_250': '{keyword} tra 100€ e 250€',
                '2000_5000': '{keyword} tra 2000€ e 5000€',
                'over_5000': '{keyword} oltre 5000€',
            },
            'spanish': {
                'under_50': '{keyword} menos de 50€',
                '50_100': '{keyword} entre 50€ y 100€',
                '100_150': '{keyword} entre 100€ y 150€',
                '150_200': '{keyword} entre 150€ y 200€',
                '200_300': '{keyword} entre 200€ y 300€',
                '300_500': '{keyword} entre 300€ y 500€',
                '500_1000': '{keyword} entre 500€ y 1000€',
                'over_1000': '{keyword} más de 1000€',
                '100_200': '{keyword} entre 100€ y 200€',
                '200_500': '{keyword} entre 200€ y 500€',
                '1000_2000': '{keyword} entre 1000€ y 2000€',
                'over_2000': '{keyword} más de 2000€',
                '150_250': '{keyword} entre 150€ y 250€',
                '250_500': '{keyword} entre 250€ y 500€',
                'under_100': '{keyword} menos de 100€',
                '100_250': '{keyword} entre 100€ y 250€',
                '2000_5000': '{keyword} entre 2000€ y 5000€',
                'over_5000': '{keyword} más de 5000€',
            },
            'polish': {
                'under_50': '{keyword} poniżej 50€',
                '50_100': '{keyword} 50€-100€',
                '100_150': '{keyword} 100€-150€',
                '150_200': '{keyword} 150€-200€',
                '200_300': '{keyword} 200€-300€',
                '300_500': '{keyword} 300€-500€',
                '500_1000': '{keyword} 500€-1000€',
                'over_1000': '{keyword} powyżej 1000€',
                '100_200': '{keyword} 100€-200€',
                '200_500': '{keyword} 200€-500€',
                '1000_2000': '{keyword} 1000€-2000€',
                'over_2000': '{keyword} powyżej 2000€',
                '150_250': '{keyword} 150€-250€',
                '250_500': '{keyword} 250€-500€',
                'under_100': '{keyword} poniżej 100€',
                '100_250': '{keyword} 100€-250€',
                '2000_5000': '{keyword} 2000€-5000€',
                'over_5000': '{keyword} powyżej 5000€',
            },
        }
        
        # Get templates for current language (default to French)
        templates = name_templates.get(self.language, name_templates['french'])
        
        # Generate price range info with names
        result = []
        for price_range in price_ranges:
            name_key = price_range['nameKey']
            if name_key in templates:
                result.append({
                    'lowPrice': price_range['lowPrice'],
                    'highPrice': price_range['highPrice'],
                    'nameTemplate': templates[name_key],
                    'nameKey': name_key
                })
        
        return result
    
    def _extract_price_range_from_name(self, name, keyword):
        """
        Extract price range from category name (e.g., "drone entre 100€ et 200€" -> lowPrice: 10000, highPrice: 20000)
        Returns dict with lowPrice and highPrice in cents, or None if no price range found
        """
        name_lower = name.lower()
        keyword_lower = keyword.lower()
        
        # Remove keyword from name for easier parsing
        name_clean = name_lower.replace(keyword_lower, '').strip()
        
        # Pattern matching for price ranges
        # French: "moins de X€", "entre X€ et Y€", "plus de X€"
        # Dutch: "onder de X€", "tussen X€ en Y€", "boven de X€"
        # English: "under $X", "X-$Y", "over $X"
        # German: "unter X€", "X€-Y€", "über X€"
        # Italian: "sotto i X€", "tra X€ e Y€", "oltre X€"
        # Spanish: "menos de X€", "entre X€ y Y€", "más de X€"
        # Polish: "poniżej X€", "X€-Y€", "powyżej X€"
        
        price_range = None
        
        # Pattern 1: "moins de X€" or "onder de X€" or "under $X" or "unter X€" or "sotto i X€" or "menos de X€" or "poniżej X€" (under X)
        under_patterns = [
            r'moins\s+de\s+(\d+)',     # French: moins de 50€
            r'onder\s+de\s+(\d+)',     # Dutch: onder de 50€
            r'under\s+\$?(\d+)',       # English: under $50
            r'unter\s+(\d+)',          # German: unter 50€
            r'sotto\s+i\s+(\d+)',      # Italian: sotto i 50€
            r'menos\s+de\s+(\d+)',     # Spanish: menos de 50€
            r'poniżej\s+(\d+)',        # Polish: poniżej 50€
        ]
        for pattern in under_patterns:
            match = re.search(pattern, name_clean)
            if match:
                max_price = int(match.group(1)) * 100  # Convert to cents
                price_range = {'lowPrice': 0, 'highPrice': max_price}
                break
        
        # Pattern 2: "entre X€ et Y€" or "tussen X€ en Y€" or "X-$Y" or "X€-Y€" or "tra X€ e Y€" or "entre X€ y Y€" (between X and Y)
        if not price_range:
            between_patterns = [
                r'entre\s+(\d+)\s*€\s+et\s+(\d+)',    # French: entre 100€ et 200€
                r'tussen\s+(\d+)\s*€\s+en\s+(\d+)',   # Dutch: tussen 100€ en 200€
                r'(\d+)\s*-\s*\$?(\d+)',              # English: 100-$200
                r'(\d+)\s*€\s*-\s*(\d+)',             # German/Polish: 100€-200€
                r'tra\s+(\d+)\s*€\s+e\s+(\d+)',       # Italian: tra 100€ e 200€
                r'entre\s+(\d+)\s*€\s+y\s+(\d+)',     # Spanish: entre 100€ y 200€
            ]
            for pattern in between_patterns:
                match = re.search(pattern, name_clean)
                if match:
                    low_price = int(match.group(1)) * 100  # Convert to cents
                    high_price = int(match.group(2)) * 100  # Convert to cents
                    price_range = {'lowPrice': low_price, 'highPrice': high_price}
                    break
        
        # Pattern 3: "plus de X€" or "boven de X€" or "over $X" or "über X€" or "oltre X€" or "más de X€" or "powyżej X€" (over X)
        if not price_range:
            over_patterns = [
                r'plus\s+de\s+(\d+)',      # French: plus de 1000€
                r'boven\s+de\s+(\d+)',     # Dutch: boven de 1000€
                r'over\s+\$?(\d+)',        # English: over $1000
                r'über\s+(\d+)',           # German: über 1000€
                r'oltre\s+(\d+)',          # Italian: oltre 1000€
                r'más\s+de\s+(\d+)',       # Spanish: más de 1000€
                r'powyżej\s+(\d+)',        # Polish: powyżej 1000€
            ]
            for pattern in over_patterns:
                match = re.search(pattern, name_clean)
                if match:
                    min_price = int(match.group(1)) * 100  # Convert to cents
                    price_range = {'lowPrice': min_price, 'highPrice': None}  # None means no upper limit
                    break
        
        return price_range
    
    def _ensure_price_category_minimum(self, categories, keyword):
        """Ensure price category has at least 5 subcategories with price ranges"""
        price_category_names = self._get_category_names_for_language().get('price', '').lower()
        
        for category in categories:
            category_name = category.get('name', '').lower()
            if price_category_names and price_category_names in category_name:
                subcategories = category.get('subcategories', [])
                
                # Check if we have at least 5 subcategories with priceRange
                price_subcategories = [sub for sub in subcategories if sub.get('priceRange')]
                
                if len(price_subcategories) < 5:
                    safe_print(f"[WARNING] Price category '{category.get('name')}' has only {len(price_subcategories)} price range subcategories. Minimum required: 5")
                    
                    # Get price ranges for this product type
                    price_ranges = self.get_price_ranges(keyword)
                    
                    # Generate missing price range subcategories
                    existing_ranges = set()
                    for sub in price_subcategories:
                        price_range = sub.get('priceRange', {})
                        range_key = (price_range.get('lowPrice'), price_range.get('highPrice'))
                        existing_ranges.add(range_key)
                    
                    # Add missing price ranges
                    added_count = 0
                    for price_range_info in price_ranges:
                        range_key = (price_range_info['lowPrice'], price_range_info['highPrice'])
                        if range_key not in existing_ranges and len(price_subcategories) + added_count < 8:
                            # Generate name from template
                            name = price_range_info['nameTemplate'].format(keyword=keyword)
                            slug = self.create_slug(name)
                            
                            # Create description
                            low_price_display = price_range_info['lowPrice'] / 100
                            high_price_display = price_range_info['highPrice'] / 100 if price_range_info['highPrice'] else '∞'
                            description = f"{keyword} dans la gamme de prix {low_price_display}€ - {high_price_display}€"
                            
                            new_subcategory = {
                                'slug': slug,
                                'name': name,
                                'categoryNameCanonical': name,
                                'description': description,
                                'priceRange': {
                                    # NOTE: Prices are stored in CENTS (not euros)
                                    # 5000 = 50€, 10000 = 100€, etc.
                                    # Convert to euros by dividing by 100 when displaying/comparing
                                    'lowPrice': price_range_info['lowPrice'],
                                    'highPrice': price_range_info['highPrice']
                                }
                            }
                            
                            subcategories.append(new_subcategory)
                            price_subcategories.append(new_subcategory)
                            added_count += 1
                            safe_print(f"[ADDED] Added price subcategory: '{name}' ({low_price_display}€ - {high_price_display}€)")
                            
                            if len(price_subcategories) >= 5:
                                break
                    
                    # Update category with new subcategories
                    category['subcategories'] = subcategories
                    safe_print(f"[OK] Price category now has {len(price_subcategories)} price range subcategories")
                
                break  # Only process the first price category found
        
        return categories
    
    def create_slug(self, text):
        """Create SEO-friendly slug from text"""
        slug = text.lower()
        
        # Handle accented characters and special characters by language
        # Common accented characters
        slug = re.sub(r'[áàäâãāăą]', 'a', slug)
        slug = re.sub(r'[éèëêēĕėę]', 'e', slug)
        slug = re.sub(r'[íìïîīĭį]', 'i', slug)
        slug = re.sub(r'[óòöôõōŏő]', 'o', slug)
        slug = re.sub(r'[úùüûūŭůű]', 'u', slug)
        slug = re.sub(r'[ýỳÿŷ]', 'y', slug)
        slug = re.sub(r'[ñńņň]', 'n', slug)
        slug = re.sub(r'[çćĉċč]', 'c', slug)
        slug = re.sub(r'[ß]', 'ss', slug)
        
        # Polish characters
        slug = re.sub(r'[ł]', 'l', slug)  # ł → l
        slug = re.sub(r'[żź]', 'z', slug)  # ż, ź → z
        slug = re.sub(r'[ś]', 's', slug)  # ś → s
        slug = re.sub(r'[ć]', 'c', slug)  # ć → c (already handled above, but explicit)
        slug = re.sub(r'[ń]', 'n', slug)  # ń → n (already handled above, but explicit)
        
        # Remove special characters and replace spaces with hyphens
        slug = re.sub(r'[^a-z0-9\s-]', '', slug)
        slug = re.sub(r'[-\s]+', '-', slug)
        slug = slug.strip('-')
        
        return slug
    
    def normalize_category_name(self, name):
        """Normalize category name for comparison (remove common words, normalize synonyms)"""
        name_lower = name.lower().strip()
        
        # Remove common prefixes/suffixes that don't affect meaning (language-agnostic)
        # Remove articles (French, English, German, Spanish, Italian, Dutch, Polish)
        name_lower = re.sub(r'^(le|la|les|un|une|the|a|an|der|die|das|ein|eine|el|la|los|las|un|una|il|lo|la|gli|le|un|una|de|het|een|de|het|der|die|das|ein|eine)\s+', '', name_lower, flags=re.IGNORECASE)
        
        # Normalize French synonyms and equivalent expressions
        synonyms_map = {
            # Size synonyms
            'grand': ['grande taille', 'grand format', 'large', 'xl', 'xxl', 'xxxl'],
            'grande taille': ['grand', 'grand format', 'large', 'xl', 'xxl', 'xxxl'],
            'petit': ['petite taille', 'petit format', 'small', 'mini', 'compact'],
            'petite taille': ['petit', 'petit format', 'small', 'mini', 'compact'],
            'moyen': ['moyenne taille', 'medium', 'm'],
            'moyenne taille': ['moyen', 'medium', 'm'],
            
            # Material synonyms
            'inox': ['acier inoxydable', 'stainless steel', 'inoxydable'],
            'acier inoxydable': ['inox', 'stainless steel', 'inoxydable'],
            'plastique': ['polycarbonate', 'pvc', 'résine'],
            'metal': ['métal', 'acier', 'aluminium'],
            'métal': ['metal', 'acier', 'aluminium'],
            
            # Feature synonyms
            'connecté': ['connectée', 'wifi', 'bluetooth', 'smart', 'intelligent'],
            'connectée': ['connecté', 'wifi', 'bluetooth', 'smart', 'intelligent'],
            'automatique': ['auto', 'programmable'],
            'manuel': ['manuelle', 'manual'],
            'manuelle': ['manuel', 'manual'],
            
            # Price synonyms
            'pas cher': ['économique', 'budget', 'entrée de gamme', 'bas prix'],
            'économique': ['pas cher', 'budget', 'entrée de gamme', 'bas prix'],
            'haut de gamme': ['premium', 'luxe', 'luxueux', 'professionnel'],
            'premium': ['haut de gamme', 'luxe', 'luxueux', 'professionnel'],
            'luxe': ['haut de gamme', 'premium', 'luxueux', 'professionnel'],
        }
        
        # Check if name contains any synonym groups
        normalized = name_lower
        for key, synonyms in synonyms_map.items():
            if key in name_lower:
                # Replace with canonical form
                for synonym in synonyms:
                    normalized = normalized.replace(synonym, key)
                break
            # Also check if any synonym is in the name
            for synonym in synonyms:
                if synonym in name_lower:
                    # Replace synonym with canonical form
                    normalized = normalized.replace(synonym, key)
                    break
        
        return normalized.strip()
    
    def are_categories_similar(self, name1, name2):
        """Check if two category names are semantically similar (to avoid cannibalization)"""
        # Normalize both names
        norm1 = self.normalize_category_name(name1)
        norm2 = self.normalize_category_name(name2)
        
        # Exact match after normalization
        if norm1 == norm2:
            return True
        
        # Check if one is contained in the other (after removing common product keywords)
        # Extract potential product keywords (first word that's not an article or common word)
        common_words = {'pour', 'para', 'per', 'für', 'voor', 'for', 'avec', 'with', 'mit', 'con', 'met', 'de', 'du', 'des', 'of', 'the', 'le', 'la', 'les', 'un', 'une', 'der', 'die', 'das', 'ein', 'eine', 'el', 'los', 'las', 'il', 'lo', 'gli', 'het', 'een'}
        words1 = set(w for w in norm1.split() if w not in common_words and len(w) > 2)
        words2 = set(w for w in norm2.split() if w not in common_words and len(w) > 2)
        
        # Remove common product keywords (likely to be the first meaningful word)
        if words1 and words2:
            # Find common words that might be product keywords
            common_product_words = words1.intersection(words2)
            for product_word in common_product_words:
                norm1_clean = norm1.replace(product_word, '').strip()
                norm2_clean = norm2.replace(product_word, '').strip()
                
                # If one normalized name is contained in the other
                if norm1_clean and norm2_clean:
                    if norm1_clean in norm2_clean or norm2_clean in norm1_clean:
                        # But not if one is much longer (to avoid false positives)
                        length_diff = abs(len(norm1_clean) - len(norm2_clean))
                        if length_diff < 10:  # Similar length
                            return True
        
        # Check for French size synonyms specifically
        size_terms1 = set(re.findall(r'\b(grand|petit|moyen|large|small|xl|xxl|mini|compact)\b', norm1))
        size_terms2 = set(re.findall(r'\b(grand|petit|moyen|large|small|xl|xxl|mini|compact)\b', norm2))
        
        if size_terms1 and size_terms2:
            # Map to canonical forms
            size_map = {
                'grand': 'grand', 'grande taille': 'grand', 'grand format': 'grand', 'large': 'grand', 'xl': 'grand', 'xxl': 'grand',
                'petit': 'petit', 'petite taille': 'petit', 'mini': 'petit', 'compact': 'petit', 'small': 'petit',
                'moyen': 'moyen', 'moyenne taille': 'moyen', 'medium': 'moyen', 'm': 'moyen'
            }
            
            canonical1 = {size_map.get(term, term) for term in size_terms1}
            canonical2 = {size_map.get(term, term) for term in size_terms2}
            
            # If they share any canonical size term, they're similar
            if canonical1.intersection(canonical2):
                # Check if the rest of the name is similar
                norm1_no_size = norm1
                norm2_no_size = norm2
                for term in size_terms1.union(size_terms2):
                    norm1_no_size = norm1_no_size.replace(term, '').strip()
                    norm2_no_size = norm2_no_size.replace(term, '').strip()
                
                # If the remaining parts are very similar, it's a duplicate
                if norm1_no_size == norm2_no_size or not norm1_no_size or not norm2_no_size:
                    return True
        
        return False
    
    def get_ai_response(self, prompt, max_retries=3):
        """Get response from Gemini AI with retry logic"""
        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(prompt)
                return response.text.strip()
            except Exception as e:
                safe_print(f"[RETRY {attempt + 1}] AI request failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2)
                else:
                    raise Exception(f"AI request failed after {max_retries} attempts: {e}")
    
    def analyze_keywords(self, keyword):
        """Analyze existing keywords to understand search patterns and extract all brands, colors, features, etc."""
        # Try both possible paths depending on where script is run from
        keywords_file = "data/keywords.txt"
        if not os.path.exists(keywords_file):
            keywords_file = "../data/keywords.txt"
        try:
            with open(keywords_file, 'r', encoding='utf-8') as f:
                keywords = [line.strip() for line in f.readlines() if line.strip()]
            
            # Filter keywords related to our main keyword
            related_keywords = [kw for kw in keywords if keyword.lower() in kw.lower()]
            
            safe_print(f"📊 Found {len(related_keywords)} related keywords for '{keyword}'")
            
            # Extract comprehensive information from all keywords
            analysis = self._extract_keyword_patterns(related_keywords, keyword)
            
            # Print extracted patterns with priority info
            if analysis.get('brands'):
                safe_print(f"   🏷️  Brands extracted (HIGH PRIORITY): {len(analysis['brands'])} ({', '.join(analysis['brands'][:15])}{'...' if len(analysis['brands']) > 15 else ''})")
            if analysis.get('colors'):
                safe_print(f"   🎨 Colors extracted (filtered by frequency): {len(analysis['colors'])} ({', '.join(analysis['colors'][:8])}{'...' if len(analysis['colors']) > 8 else ''})")
            if analysis.get('capacities'):
                safe_print(f"   📏 Capacities extracted: {len(analysis['capacities'])} ({', '.join(analysis['capacities'][:10])})")
            if analysis.get('features'):
                safe_print(f"   ⚙️  Features extracted: {len(analysis['features'])} ({', '.join(analysis['features'][:10])})")
            
            return {
                'all_keywords': related_keywords,
                'sample_keywords': related_keywords[:50],  # Sample for context
                'analysis': analysis
            }
        except FileNotFoundError:
            safe_print(f"⚠️ Keywords file not found at {keywords_file}")
            return {'all_keywords': [], 'sample_keywords': [], 'analysis': {}}
    
    def _get_product_specific_brands(self, base_keyword):
        """Get product-specific brand lists for high search intent"""
        keyword_lower = base_keyword.lower()
        
        # Product-specific brand mappings (high search intent brands)
        # Format: {lowercase_match: proper_case_display}
        product_brands = {
            'drone': {
                'dji': 'DJI', 'parrot': 'Parrot', 'autel': 'Autel', 'skydio': 'Skydio', 
                'yuneec': 'Yuneec', 'hubsan': 'Hubsan', 'ryze': 'Ryze', 'potensic': 'Potensic', 
                'fimi': 'Fimi', 'eachine': 'Eachine', 'betafpv': 'BetaFPV', 'holy stone': 'Holy Stone', 
                'snaptain': 'Snaptain', 'contixo': 'Contixo', 'deerc': 'Deerc'
            },
            'aspirateur': {
                'dyson': 'Dyson', 'rowenta': 'Rowenta', 'philips': 'Philips', 'hoover': 'Hoover', 
                'miele': 'Miele', 'electrolux': 'Electrolux', 'bissell': 'Bissell', 'shark': 'Shark', 
                'black+decker': 'Black+Decker', 'black decker': 'Black+Decker', 'bosch': 'Bosch', 
                'samsung': 'Samsung'
            },
            'friteuse': {
                'philips': 'Philips', 'ninja': 'Ninja', 'cosori': 'Cosori', 'instant pot': 'Instant Pot', 
                'tower': 'Tower', 'tefal': 'Tefal', 'seb': 'SEB', 'moulinex': 'Moulinex', 
                'severin': 'Severin', 'taurus': 'Taurus', 'princess': 'Princess'
            },
            'blender': {
                'vitamix': 'Vitamix', 'ninja': 'Ninja', 'nutribullet': 'Nutribullet', 'philips': 'Philips', 
                'kenwood': 'Kenwood', 'kitchenaid': 'KitchenAid', 'moulinex': 'Moulinex', 'seb': 'SEB', 
                'braun': 'Braun', 'magimix': 'Magimix'
            },
            'chaise': {
                'ikea': 'IKEA', 'herman miller': 'Herman Miller', 'steelcase': 'Steelcase', 
                'hag': 'HAG', 'vitra': 'Vitra', 'knoll': 'Knoll'
            },
        }
        
        # Find matching product category
        for product_type, brands in product_brands.items():
            if product_type in keyword_lower:
                return brands  # Return dict {lowercase: proper_case}
        
        return {}
    
    def _extract_keyword_patterns(self, keywords, base_keyword):
        """Extract brands, colors, capacities, features, and materials from keywords with frequency-based prioritization"""
        base_word = base_keyword.lower().split()[0]
        
        # Use frequency counters instead of sets to prioritize high search intent
        brand_freq = {}  # {brand: count}
        color_freq = {}
        capacity_freq = {}
        feature_freq = {}
        material_freq = {}
        
        # Get product-specific high-intent brands
        product_specific_brands = self._get_product_specific_brands(base_keyword)
        
        # Common generic brand patterns (major international brands)
        major_brands = ['philips', 'bosch', 'siemens', 'samsung', 'lg', 'panasonic', 'braun', 
                       'black decker', 'dewalt', 'makita', 'milwaukee', 'ryobi', 'hitachi',
                       'xiaomi', 'dyson', 'hoover', 'miele', 'electrolux', 'whirlpool',
                       'kenwood', 'kitchenaid', 'cuisinart', 'ninja', 'moulinex', 'tefal',
                       'seb', 'severin', 'taurus', 'salter', 'princess', 'smeg', 'wmf']
        
        # Patterns to extract with frequency counting
        for kw in keywords:
            kw_lower = kw.lower()
            kw_original = kw  # Keep original for case detection
            
            # Extract brands - prioritize product-specific brands
            # 1. Check product-specific brands first (highest priority)
            # product_specific_brands is a dict: {lowercase_match: proper_case_display}
            for brand_lower, brand_proper in product_specific_brands.items():
                if brand_lower in kw_lower:
                    # Use the proper case version from the mapping
                    brand_freq[brand_proper] = brand_freq.get(brand_proper, 0) + 1
                    break  # Only count once per keyword
            
            # 2. Check major brands
            for brand in major_brands:
                if brand in kw_lower:
                    brand_variations = [brand, brand.title(), brand.capitalize()]
                    for bv in brand_variations:
                        if bv in kw_original or bv.lower() in kw_lower:
                            brand_key = bv.title() if bv.islower() else bv
                            brand_freq[brand_key] = brand_freq.get(brand_key, 0) + 1
                            break
            
            # 3. Extract capitalized words after base keyword (likely brand names)
            # Also handle multi-word brands (e.g., "Black Decker", "Holy Stone")
            words = kw.split()
            base_found = False
            common_words = {'avec', 'pour', 'sans', 'pour', 'avec', 'sans', 'de', 'du', 'des', 
                           'le', 'la', 'les', 'un', 'une', 'the', 'a', 'an', 'and', 'or', 'et'}
            
            for i, word in enumerate(words):
                word_lower = word.lower()
                if base_word in word_lower:
                    base_found = True
                    continue
                
                if base_found:
                    # Check if word looks like a brand (capitalized, length > 2, not a common word)
                    if word[0].isupper() and len(word) > 2 and word_lower not in common_words:
                        # Check for multi-word brands (e.g., "Black Decker", "Holy Stone")
                        # Look ahead to see if next word is also capitalized
                        if i + 1 < len(words):
                            next_word = words[i + 1]
                            if next_word[0].isupper() and len(next_word) > 2 and next_word.lower() not in common_words:
                                # Multi-word brand
                                multi_brand = f"{word} {next_word}"
                                brand_freq[multi_brand] = brand_freq.get(multi_brand, 0) + 1
                            else:
                                # Single word brand
                                brand_freq[word] = brand_freq.get(word, 0) + 1
                        else:
                            # Single word brand at end
                            brand_freq[word] = brand_freq.get(word, 0) + 1
            
            # Extract colors (only common/important ones, count frequency)
            color_patterns = ['blanc', 'noir', 'gris', 'rose', 'bleu', 'vert', 'rouge', 'beige',
                            'creme', 'chrome', 'inox', 'argent', 'transparent', 'pink', 'white',
                            'black', 'grey', 'silver', 'red', 'blue', 'green', 'yellow', 'orange',
                            'purple', 'violet', 'brown', 'marron', 'gold', 'or', 'bronze']
            for color in color_patterns:
                if color in kw_lower:
                    color_key = color.title() if color not in ['inox', 'chrome', 'or'] else color.capitalize()
                    color_freq[color_key] = color_freq.get(color_key, 0) + 1
            
            # Extract capacities/sizes
            capacity_patterns = re.findall(r'(\d+[,.]?\d*\s*(?:l|litres?|litre|kg|g|w|v|ah|mah|inch|cm|m))', kw_lower)
            for cap in capacity_patterns:
                capacity_freq[cap] = capacity_freq.get(cap, 0) + 1
            
            size_indicators = ['xl', 'xxl', 'xxxl', 'mini', 'compact', 'grand', 'large', 'petit', 
                             'small', 'medium', 'moyen', 'big', 'grande', 'standard']
            for size in size_indicators:
                if size in kw_lower:
                    size_key = size.title()
                    capacity_freq[size_key] = capacity_freq.get(size_key, 0) + 1
            
            # Extract features
            feature_patterns = ['double', 'dual', 'duo', 'triple', 'digital', 'smart', 'intelligent',
                              'connectée', 'connectee', 'connected', 'wifi', 'bluetooth', 'manuel', 'manual',
                              'automatique', 'automatic', 'programmable', 'rapide', 'fast', 'quick',
                              'silencieuse', 'silent', 'quiet', 'compact', 'portable', 'vertical', 'tower',
                              'stack', 'wireless', 'sans fil', 'filaire', 'corded', 'rechargeable',
                              'battery', 'batterie', 'ergonomique', 'ergonomic', 'pliable', 'folding',
                              'led', 'lcd', 'touch', 'tactile', 'remote', 'télécommande']
            for feature in feature_patterns:
                if feature in kw_lower:
                    feature_key = feature.title() if not feature.startswith('sans') else feature
                    feature_freq[feature_key] = feature_freq.get(feature_key, 0) + 1
            
            # Extract materials
            material_patterns = ['céramique', 'ceramic', 'verre', 'glass', 'inox', 'stainless', 'steel',
                               'silicone', 'plastique', 'plastic', 'metal', 'métal', 'aluminium', 'aluminum',
                               'bois', 'wood', 'cuir', 'leather', 'tissu', 'fabric', 'textile']
            for material in material_patterns:
                if material in kw_lower:
                    material_key = material.title() if material not in ['inox'] else material.capitalize()
                    material_freq[material_key] = material_freq.get(material_key, 0) + 1
        
        # Filter by minimum frequency threshold (prioritize high search intent)
        min_frequency = max(1, len(keywords) // 100)  # At least 1% of keywords or minimum 1
        
        # For brands: lower threshold (brands are very important)
        brand_min_freq = max(1, len(keywords) // 200)  # 0.5% or minimum 1
        
        # For colors: higher threshold (colors are less important than brands)
        color_min_freq = max(2, len(keywords) // 50)  # 2% or minimum 2
        
        # Filter and sort by frequency (descending)
        brands = [brand for brand, freq in sorted(brand_freq.items(), key=lambda x: x[1], reverse=True) 
                 if freq >= brand_min_freq]
        colors = [color for color, freq in sorted(color_freq.items(), key=lambda x: x[1], reverse=True) 
                 if freq >= color_min_freq]
        capacities = [cap for cap, freq in sorted(capacity_freq.items(), key=lambda x: x[1], reverse=True) 
                     if freq >= min_frequency]
        features = [feat for feat, freq in sorted(feature_freq.items(), key=lambda x: x[1], reverse=True) 
                   if freq >= min_frequency]
        materials = [mat for mat, freq in sorted(material_freq.items(), key=lambda x: x[1], reverse=True) 
                    if freq >= min_frequency]
        
        # Limit to top items to focus on high search intent
        # Keep all brands (they're important), but limit colors/features
        max_colors = 10  # Only keep top 10 colors
        max_features = 30  # Keep top 30 features
        max_capacities = 20  # Keep top 20 capacities
        
        colors = colors[:max_colors]
        features = features[:max_features]
        capacities = capacities[:max_capacities]
        
        return {
            'brands': brands,  # Already sorted by frequency
            'colors': colors,
            'capacities': capacities,
            'features': features,
            'materials': materials
        }
    
    def load_category_keywords(self):
        """Load category keywords from category_keywords.txt"""
        # Try both possible paths depending on where script is run from
        category_keywords_file = "data/category_keywords.txt"
        if not os.path.exists(category_keywords_file):
            category_keywords_file = "../data/category_keywords.txt"
        try:
            with open(category_keywords_file, 'r', encoding='utf-8') as f:
                category_keywords = [line.strip() for line in f.readlines() if line.strip()]
            
            safe_print(f"📊 Found {len(category_keywords)} category keywords")
            return category_keywords
        except FileNotFoundError:
            safe_print(f"⚠️ Category keywords file not found at {category_keywords_file}")
            return []
    
    def generate_categories(self, keyword, min_subcategories=50, max_subcategories=200):
        """Generate comprehensive category hierarchy organized by type (price, color, functionality, brand, etc.)"""
        language_name = self.language_map.get(self.language, self.language.title())
        
        # Analyze existing keywords first - get comprehensive analysis
        keyword_data = self.analyze_keywords(keyword)
        related_keywords = keyword_data.get('all_keywords', [])
        keyword_analysis = keyword_data.get('analysis', {})
        
        # Load category keywords
        category_keywords = self.load_category_keywords()
        
        # Get language-specific category names (needed for keyword context)
        category_names = self._get_category_names_for_language()
        
        # Create comprehensive keyword context for AI
        keyword_context = ""
        if related_keywords:
            # Use sample keywords for context
            sample_keywords = keyword_data.get('sample_keywords', related_keywords[:50])
            keyword_context = f"""
REAL AMAZON KEYWORDS ANALYSIS:
Total keywords found: {len(related_keywords)}
Sample keywords: {', '.join(sample_keywords[:30])}

EXTRACTED PATTERNS FROM ALL KEYWORDS:
"""
            
            # Add extracted patterns with priority emphasis
            if keyword_analysis.get('brands'):
                keyword_context += f"\n🔴 HIGH PRIORITY - BRANDS FOUND ({len(keyword_analysis['brands'])}): {', '.join(keyword_analysis['brands'][:40])}"
                if len(keyword_analysis['brands']) > 40:
                    keyword_context += f" ... and {len(keyword_analysis['brands']) - 40} more"
                keyword_context += "\n   ⚠️ CRITICAL: These brands are sorted by search frequency. The FIRST brands in this list are the MOST IMPORTANT and MUST be included."
            
            if keyword_analysis.get('colors'):
                keyword_context += f"\n🟡 COLORS FOUND ({len(keyword_analysis['colors'])} - filtered by frequency): {', '.join(keyword_analysis['colors'][:10])}"
                keyword_context += "\n   Note: Only high-frequency colors are shown. Prioritize brands over colors."
            
            if keyword_analysis.get('capacities'):
                keyword_context += f"\nCAPACITIES/SIZES FOUND ({len(keyword_analysis['capacities'])}): {', '.join(keyword_analysis['capacities'][:20])}"
            
            if keyword_analysis.get('features'):
                keyword_context += f"\nFEATURES FOUND ({len(keyword_analysis['features'])}): {', '.join(keyword_analysis['features'][:30])}"
            
            keyword_context += f"""

🔴 CRITICAL PRIORITY RULES:
1. BRANDS are the HIGHEST PRIORITY - You MUST include ALL brands from the list above in the "{category_names['brands']}" category
2. Brands are sorted by search frequency - the FIRST brands in the list are the MOST IMPORTANT
3. Do NOT miss any brands, especially the first ones in the list (they have the highest search intent)
4. Colors are LOWER PRIORITY than brands - only include colors if they have significant search volume
5. Focus on HIGH SEARCH INTENT keywords - prioritize what customers actually search for

MANDATORY: Include ALL these brands in "{category_names['brands']}" category: """
            if keyword_analysis.get('brands'):
                keyword_context += ', '.join(keyword_analysis['brands'][:30])
                if len(keyword_analysis['brands']) > 30:
                    keyword_context += f" and {len(keyword_analysis['brands']) - 30} more brands"
            keyword_context += "\n⚠️ Do NOT miss any brands from this list, especially the first ones (highest search intent)."
        
        # Create category keywords context
        category_keywords_context = ""
        if category_keywords:
            # Filter category keywords related to the main keyword
            filtered_category_keywords = [kw for kw in category_keywords if keyword.lower().split()[0] in kw.lower()]
            if not filtered_category_keywords:
                filtered_category_keywords = category_keywords  # Use all if no matches
            
            category_keywords_context = f"""
CATEGORY KEYWORDS TO USE FOR SUBCATEGORIES:
Here are category keywords that should be used to create subcategories:
{', '.join(filtered_category_keywords[:100])}

These keywords represent real search terms. Use them to create relevant subcategories under main category types.
"""
        
        prompt = f"""You are an expert Amazon SEO specialist and e-commerce analyst. Generate a comprehensive category hierarchy for "{keyword}" products in {language_name} organized by MAIN CATEGORY TYPES.

LANGUAGE: All category names, subcategory names, and descriptions MUST be in {language_name}.

{keyword_context}

{category_keywords_context}

ORGANIZATION STRUCTURE:
You MUST organize main categories into these logical groups (create main categories for each type):

Type 1: {category_names['type_usage']} (e.g., multifunction, portable, professional, domestic, specialized - adapt to the product type)
Type 2: ADAPTIVE SIZE/CAPACITY CATEGORY - CRITICAL: Choose the most appropriate name based on the product type "{keyword}":
  - For furniture (chairs, tables, sofas): Use "{category_names['capacity']}" meaning "By Size" (e.g., "Par Taille" in French, "By Size" in English)
  - For containers/appliances (airfryers, blenders, vacuum cleaners): Use "By Capacity/Volume" (e.g., "Par Capacité" in French, "By Capacity" in English)
  - For electronics (power tools): Use "By Power" (e.g., "Par Puissance" in French, "By Power" in English)
  - For clothing: Use "By Size" (e.g., "Par Taille" in French, "By Size" in English)
  - Adapt the category name to what makes sense for "{keyword}" products. The AI should intelligently choose: "Par Taille", "Par Capacité", "Par Volume", "Par Puissance", etc. based on the product type.
Type 3: {category_names['usage_material']} (e.g., wood, metal, plastic, fabric - adapt materials to product type)
Type 4: {category_names['price']} - CRITICAL: This category MUST ALWAYS be created with AT LEAST 5 SPECIFIC PRICE RANGE subcategories.
MANDATORY REQUIREMENTS:
1. Create MINIMUM 5 price range subcategories (required - can create up to 8)
2. Use SPECIFIC PRICE RANGES only - NO generic terms like "pas cher", "économique", "premium", "luxe"
3. Format: Use language-specific format:
   - French: "{keyword} moins de X€", "{keyword} entre X€ et Y€", "{keyword} plus de X€"
   - Dutch: "{keyword} onder de X€", "{keyword} tussen X€ en Y€", "{keyword} boven de X€"
   - English: "{keyword} under $X", "{keyword} $X-$Y", "{keyword} over $X"
   - German: "{keyword} unter X€", "{keyword} X€-Y€", "{keyword} über X€"
   - Italian: "{keyword} sotto i X€", "{keyword} tra X€ e Y€", "{keyword} oltre X€"
   - Spanish: "{keyword} menos de X€", "{keyword} entre X€ y Y€", "{keyword} más de X€"
   - Polish: "{keyword} poniżej X€", "{keyword} X€-Y€", "{keyword} powyżej X€"
4. Adjust ranges based on "{keyword}" typical prices:
   - Low-price products (drones, small electronics): Under 50€, 50-100€, 100-200€, 200-500€, 500-1000€, 1000-2000€, Over 2000€
   - Mid-price products (appliances, furniture): Under 50€, 50-100€, 100-150€, 150-250€, 250-500€, 500-1000€, Over 1000€
   - High-price products (premium): Under 100€, 100-250€, 250-500€, 500-1000€, 1000-2000€, 2000-5000€, Over 5000€
5. ALL subcategories MUST include "{keyword}" in the name
6. Cover the full price spectrum from budget to premium
7. Use {language_name} language for price range format:
   - Dutch: "onder/tussen/boven"
   - French: "moins/entre/plus"
   - English: "under/-/over"
   - German: "unter/-/über"
   - Italian: "sotto/tra/oltre"
   - Spanish: "menos/entre/más"
   - Polish: "poniżej/-/powyżej"

EXAMPLES ({language_name}):
- "{keyword} [language-specific: onder de/moins de/under] 50€"
- "{keyword} [language-specific: tussen/en/entre/et] 50€ [and connector] 100€"
- "{keyword} [language-specific: tussen/en/entre/et] 100€ [and connector] 200€"
- "{keyword} [language-specific: tussen/en/entre/et] 200€ [and connector] 500€"
- "{keyword} [language-specific: tussen/en/entre/et] 500€ [and connector] 1000€"
- "{keyword} [language-specific: boven de/plus de/over] 1000€"

This category is MANDATORY and MUST have at least 5 subcategories with specific price ranges.
Type 5: {category_names['features']} (e.g., with accessories, smart connected, digital, automatic - adapt to product type)
Type 6: {category_names['brands']} - 🔴 HIGHEST PRIORITY: Use ALL brands extracted from keywords (see BRANDS FOUND section above). 
  CRITICAL: Brands are sorted by search frequency - include ALL brands, especially the first ones which have the highest search intent.
  Do NOT miss any brands from the extracted list. This is the most important category for search intent.
Type 7: {category_names['color']} - LOWER PRIORITY: Only include colors if they have significant search volume (see COLORS FOUND section).
  If there are few high-frequency colors, you may skip this category or create a minimal version.
  Prioritize brands over colors - colors are less important for search intent.
Type 8: {category_names['usage_intention']} (e.g., for professional, for home, for specific use cases - adapt to product type)
Type 9: {category_names['accessories']} - OPTIONAL: This category should include parts and accessories for "{keyword}" products IF applicable.
IMPORTANT: If creating this category, ALL accessory subcategory names MUST include the product keyword "{keyword}" in their names.
  - Use appropriate prepositions: "pour" (French), "for" (English), "für" (German), "para" (Spanish), "per" (Italian), "voor" (Dutch), "dla" (Polish), "för" (Swedish)
  - Examples: "Replacement Parts for {keyword}", "Batteries for {keyword}", "Carrying Cases for {keyword}", etc.
  - CRITICAL: Replace "{{keyword}}" with the actual product keyword in ALL accessory subcategory names.
  - Only create this category if "{keyword}" products typically have accessories/parts (e.g., drones, appliances, tools, electronics).
  - Do NOT create this category for products that don't have accessories (e.g., simple furniture, basic items without parts).
  - If created, include 5-10 relevant accessory subcategories based on the product type.

CRITICAL ADAPTATION RULES:
- The category name for Type 2 (size/capacity) MUST be adapted to the product type "{keyword}":
  * For furniture items (chair, table, sofa, bed): Use "Par Taille" (French) / "By Size" (English) / equivalent in target language
  * For containers/appliances (airfryer, blender, vacuum): Use "Par Capacité" (French) / "By Capacity" (English) / equivalent
  * For power tools/electronics: Use "Par Puissance" (French) / "By Power" (English) / equivalent
  * The AI must intelligently choose the most appropriate term based on what customers actually search for "{keyword}" products
- All category names should be SHORT and SIMPLE - maximum 2-3 words
- Category names should reflect how customers actually search for "{keyword}" products on Amazon

CRITICAL: The labels "Type 1", "Type 2", etc. are ONLY for organization in these instructions. 
DO NOT include "A -", "B -", "Type 1", "Type 2", or any similar prefixes in the actual category names.
Category names should be clean and simple, e.g., just "{category_names['type_usage']}" not "A - {category_names['type_usage']}" or "Type 1: {category_names['type_usage']}".

CORE PRINCIPLES:
1. Organize main categories by TYPE (8-9 types above, accessories is optional), not by individual products
2. Each main category type should have MULTIPLE subcategories (minimum 3-8 per main category)
3. Use category keywords provided to create realistic subcategories
4. Focus on REAL Amazon search patterns and actual buyer behavior
5. Avoid novelty/gift categories and non-Amazon brands (e.g., Lidl, Carrefour, Aldi)
6. Use simple, direct naming that matches Amazon's category structure
7. All output MUST be in {language_name} language
8. Only create "{category_names['accessories']}" category if "{keyword}" products typically have accessories/parts

CATEGORY STRUCTURE RULES:
- Generate main categories organized by the 8-9 types above (accessories is optional based on product type)
- Each main category: 3-8 subcategories (use category keywords provided)
- TOTAL SUBCATEGORIES: Minimum {min_subcategories}, Maximum {max_subcategories}
- Subcategories should be based on the category keywords provided and real search intent
- Use consistent naming patterns throughout
- DO NOT create duplicate or overlapping categories
- DO NOT include "A -", "B -", "Type 1", "Type 2", or any organizational prefixes in category names
- Keep main category names SHORT and SIMPLE (e.g., "{category_names['brands']}" not "Modèles Spécifiques / Marques et Collections")
- Only include "{category_names['accessories']}" if "{keyword}" products have accessories (e.g., drones, tools, appliances)

NAMING PATTERNS TO FOLLOW:
Main Category: Use ONLY the clean type name in {language_name} (e.g., "{category_names['type_usage']}", "{category_names['capacity']}", "{category_names['price']}", etc.)
- DO NOT add prefixes like "A -", "B -", "Type 1:", etc.
- Just use the category name itself: "{category_names['type_usage']}" not "A - {category_names['type_usage']}"
Subcategory: Use category keywords and descriptive names from the extracted patterns and category keywords provided, all in {language_name}

EXAMPLES OF GOOD MAIN CATEGORIES (adapt to your product type "{keyword}"):
- "{category_names['type_usage']}" → subcategories based on product-specific usage types (use category keywords)
- ADAPTIVE SIZE/CAPACITY CATEGORY → The AI must choose the appropriate name:
  * For "{keyword}" (if it's furniture): Use "Par Taille" (French) / "By Size" (English) → subcategories: small, medium, large, XL, etc.
  * For "{keyword}" (if it's a container/appliance): Use "Par Capacité" (French) / "By Capacity" (English) → subcategories: 5L, 10L, XXL, etc.
  * For "{keyword}" (if it's a power tool): Use "Par Puissance" (French) / "By Power" (English) → subcategories: 1000W, 2000W, etc.
  * The AI must analyze "{keyword}" and choose the most appropriate category name that customers would use when searching
- "{category_names['usage_material']}" → subcategories: material types (wood, metal, plastic, etc.)
- "{category_names['price']}" → MANDATORY: This category MUST ALWAYS be created with AT LEAST 5 price range subcategories using SPECIFIC PRICE RANGES.
  CRITICAL REQUIREMENTS:
  1. Create MINIMUM 5 price range subcategories (can create up to 8 for better coverage)
  2. Use SPECIFIC PRICE RANGES in {language_name} format:
     - French: "{keyword} moins de X€", "{keyword} entre X€ et Y€", "{keyword} plus de X€"
     - Dutch: "{keyword} onder de X€", "{keyword} tussen X€ en Y€", "{keyword} boven de X€"
     - English: "{keyword} under $X", "{keyword} $X-$Y", "{keyword} over $X"
     - German: "{keyword} unter X€", "{keyword} X€-Y€", "{keyword} über X€"
     - Italian: "{keyword} sotto i X€", "{keyword} tra X€ e Y€", "{keyword} oltre X€"
     - Spanish: "{keyword} menos de X€", "{keyword} entre X€ y Y€", "{keyword} más de X€"
     - Polish: "{keyword} poniżej X€", "{keyword} X€-Y€", "{keyword} powyżej X€"
  3. Adjust price ranges based on typical "{keyword}" product prices:
     - For low-price products (drones, small electronics): Under 50€, 50-100€, 100-200€, 200-500€, 500-1000€, 1000-2000€, Over 2000€
     - For mid-price products (appliances, furniture): Under 50€, 50-100€, 100-150€, 150-250€, 250-500€, 500-1000€, Over 1000€
     - For high-price products (premium electronics): Under 100€, 100-250€, 250-500€, 500-1000€, 1000-2000€, 2000-5000€, Over 5000€
  4. ALL price subcategories MUST include the product keyword "{keyword}" and use SPECIFIC PRICE RANGES in {language_name}
  5. DO NOT use generic terms like "pas cher", "économique", "premium", "luxe" - ONLY use specific price ranges
  6. Create ranges that cover the full price spectrum from budget to premium for "{keyword}" products
  7. Ensure at least 5 subcategories are created (minimum requirement)
  8. Use {language_name} language connectors: "en" (Dutch), "et" (French), "and" (English), "-" (German/Polish), "e" (Italian), "y" (Spanish)
  
  EXAMPLE FORMATS:
  * French: "{keyword} moins de 50€", "{keyword} entre 50€ et 100€", "{keyword} plus de 1000€"
  * Dutch: "{keyword} onder de 50€", "{keyword} tussen 50€ en 100€", "{keyword} boven de 1000€"
  * English: "{keyword} under $50", "{keyword} $50-$100", "{keyword} over $1000"
  * German: "{keyword} unter 50€", "{keyword} 50€-100€", "{keyword} über 1000€"
  * Italian: "{keyword} sotto i 50€", "{keyword} tra 50€ e 100€", "{keyword} oltre 1000€"
  * Spanish: "{keyword} menos de 50€", "{keyword} entre 50€ y 100€", "{keyword} más de 1000€"
  * Polish: "{keyword} poniżej 50€", "{keyword} 50€-100€", "{keyword} powyżej 1000€"
  
  Use the appropriate format for {language_name} language.
- "{category_names['features']}" → subcategories: features from extracted features and category keywords
- "{category_names['brands']}" → 🔴 CRITICAL: ALL brands from the BRANDS FOUND list above (sorted by frequency - first ones are most important)
  * This is the HIGHEST PRIORITY category - do not miss any brands
  * Include ALL brands from the extracted list, especially the first ones (highest search intent)
  * Brands are more important than colors for search intent
- "{category_names['color']}" → LOWER PRIORITY: Only high-frequency colors from COLORS FOUND section
  * Only create this category if there are enough high-frequency colors
  * If colors have low search volume, skip or minimize this category
  * Prioritize brands over colors
- "{category_names['usage_intention']}" → subcategories: specific use cases and purchase intentions (use category keywords)
- "{category_names['accessories']}" → OPTIONAL: Only create if "{keyword}" products have accessories/parts. If created, ALL subcategory names MUST include "{keyword}" with appropriate preposition (e.g., "Hélices de Rechange pour {keyword}", "Batteries for {keyword}", etc.)

AVOID CANNIBALIZATION - CRITICAL RULES:
- DO NOT create similar categories that mean the same thing (e.g., "{keyword} grand" AND "{keyword} grande taille" - these are duplicates)
- DO NOT create variations like: "grand" and "grande taille", "petit" and "petite taille", "moyen" and "moyenne taille"
- DO NOT create synonyms: "pas cher" and "économique" for the same category, "haut de gamme" and "premium" for the same category
- DO NOT create overlapping size categories: if you have "Par Taille" with "grand", do NOT also create "grande taille" or "grand format" in the same or different category
- Choose ONE canonical form for each concept:
  * Size: Use either "grand" OR "grande taille" (not both), either "petit" OR "petite taille" (not both)
  * Price: Use either "pas cher" OR "économique" (not both), either "haut de gamme" OR "premium" (not both)
  * Material: Use either "inox" OR "acier inoxydable" (not both)
- Before creating a subcategory, check if a similar one already exists with the same meaning

AVOID:
- Novelty/gift categories
- Non-Amazon brands (Lidl, Carrefour, Aldi, etc.)
- Poetic or trendy names without search volume
- Duplicate or overlapping categories
- Overly specific micro-categories
- Semantic duplicates (categories that mean the same thing but use different words)

OUTPUT FORMAT (JSON):
{{
  "categories": [
    {{
      "slug": "category-slug",
      "name": "Category Name",
      "categoryNameCanonical": "Category Name",
      "description": "Brief description explaining the category type and its purpose",
      "subcategories": [
        {{
          "slug": "subcategory-slug",
          "name": "Subcategory Name", 
          "categoryNameCanonical": "Subcategory Name",
          "description": "Brief description of the subcategory"
        }}
      ]
    }}
  ]
}}

CRITICAL NAMING RULE FOR PRICE SUBCATEGORIES:
- For the "{category_names['price']}" category, ALL subcategory names MUST include the product keyword "{keyword}"
- Example: If keyword is "chaise" and language is French, subcategories should be:
  * "Chaise pas cher" (NOT just "Pas cher")
  * "Chaise haut de gamme" (NOT just "Haut de gamme")
  * "Chaise premium" (NOT just "Premium")
- This applies to ALL languages - always include "{keyword}" in price subcategory names

IMPORTANT REQUIREMENTS:
- You MUST generate main categories organized by the 8-9 types above (Type 9 "{category_names['accessories']}" is OPTIONAL - only create if "{keyword}" products have accessories/parts)
- Category names must be CLEAN and SHORT - NO prefixes like "A -", "B -", "Type 1:", etc.
- Use ONLY the short category type name (e.g., "{category_names['brands']}" not "Modèles Spécifiques / Marques et Collections")
- Keep names simple: "{category_names['brands']}", "{category_names['color']}", "{category_names['price']}", etc.
- TOTAL SUBCATEGORIES across all main categories: Minimum {min_subcategories}, Maximum {max_subcategories}
- Use the category keywords provided to create realistic subcategories
- Base categories on actual Amazon product listings and customer search patterns
- Focus on products that customers actually buy
- Each main category should have at least 3 subcategories
- CRITICAL: For "{category_names['accessories']}" category (if created), ALL subcategory names MUST include "{keyword}" with appropriate preposition based on {language_name} (e.g., "Hélices de Rechange pour {keyword}" in French, "Replacement Parts for {keyword}" in English, not just "Hélices de Rechange" or "Replacement Parts")

CRITICAL JSON FORMATTING RULES:
- ALL strings must be properly escaped (use \\" for quotes inside strings)
- NO trailing commas
- NO unclosed brackets or braces
- ALL descriptions must be on a single line or properly escaped
- Escape special characters: \\n for newlines, \\\\ for backslashes
- Keep JSON compact and valid - test it before sending
- Include "categoryNameCanonical" field (same as "name") for both categories and subcategories

Generate categories that reflect how customers actually search for "{keyword}" products on Amazon, organized by type and using the category keywords provided.

RESPOND WITH ONLY VALID JSON - NO MARKDOWN, NO EXPLANATIONS, NO CODE BLOCKS - JUST THE RAW JSON OBJECT:"""
        
        safe_print(f"🤖 Generating categories for keyword: '{keyword}'")
        safe_print(f"🌍 Language: {language_name}")
        safe_print(f"📊 Target subcategories: {min_subcategories}-{max_subcategories} subcategories")
        safe_print(f"📋 Organization: By type (Price, Color, Functionality, Brand, Capacity, Usage)")
        
        safe_print("=" * 60)
        
        try:
            response = self.get_ai_response(prompt)
            
            # Clean up response
            response = response.strip()
            
            # Remove markdown code blocks
            response = re.sub(r'```json\s*', '', response)
            response = re.sub(r'```', '', response)
            
            # Find JSON object in response (in case there's extra text)
            json_start = response.find('{')
            if json_start > 0:
                response = response[json_start:]
            
            # Parse JSON with error handling
            categories = self._parse_json_response(response)
            
            # Validate we got categories
            if not categories:
                safe_print(f"⚠️ No categories found in response")
                safe_print(f"💡 The AI response may be empty or malformed. Try:")
                safe_print(f"   1. Reducing the number of subcategories (try 50-100)")
                safe_print(f"   2. Running the script again")
                safe_print(f"   3. Checking the debug file to see what was returned")
                return []
            
            # Process and validate categories
            processed_categories = []
            total_subcategories = 0
            seen_subcategory_names = {}  # For exact matches
            seen_subcategory_normalized = {}  # For normalized/semantic matches
            
            for category in categories:
                # Clean category name - remove any organizational prefixes
                category_name = category['name']
                # Remove prefixes like "A -", "B -", "Type 1:", "Type 2:", etc.
                category_name = re.sub(r'^[A-F]\s*-\s*', '', category_name, flags=re.IGNORECASE)
                category_name = re.sub(r'^Type\s*\d+\s*:\s*', '', category_name, flags=re.IGNORECASE)
                category_name = category_name.strip()
                
                # Create slug if not provided
                category_slug = category.get('slug', self.create_slug(category_name))
                
                # Process subcategories
                subcategories = []
                for subcat in category.get('subcategories', []):
                    # Clean subcategory name too
                    subcat_name = subcat['name']
                    subcat_name = re.sub(r'^[A-F]\s*-\s*', '', subcat_name, flags=re.IGNORECASE)
                    subcat_name = re.sub(r'^Type\s*\d+\s*:\s*', '', subcat_name, flags=re.IGNORECASE)
                    subcat_name = subcat_name.strip()
                    
                    subcat_canonical = subcat.get('categoryNameCanonical', subcat_name).strip()
                    subcat_key = subcat_canonical.lower()
                    
                    # Check for exact duplicate
                    if subcat_key in seen_subcategory_names:
                        origin_category = seen_subcategory_names[subcat_key]
                        safe_print(f"[SKIP] Exact duplicate subcategory '{subcat_canonical}' found in '{category_name}' (already used in '{origin_category}'). Skipping to avoid cannibalization.")
                        continue
                    
                    # Check for semantic similarity (e.g., "drone grand" vs "drone grande taille")
                    is_duplicate = False
                    normalized_name = self.normalize_category_name(subcat_canonical)
                    
                    for seen_name, seen_category in seen_subcategory_normalized.items():
                        if self.are_categories_similar(subcat_canonical, seen_name):
                            safe_print(f"[SKIP] Similar subcategory '{subcat_canonical}' found in '{category_name}' (similar to '{seen_name}' in '{seen_category}'). Skipping to avoid cannibalization.")
                            is_duplicate = True
                            break
                    
                    if is_duplicate:
                        continue
                    
                    subcat_slug = subcat.get('slug', self.create_slug(subcat_name))
                    seen_subcategory_names[subcat_key] = category_name
                    seen_subcategory_normalized[subcat_canonical] = category_name
                    
                    # Fix accessory/parts names to include keyword if missing (generic detection)
                    # Get accessory category name for current language
                    category_names = self._get_category_names_for_language()
                    accessories_category_name = category_names.get('accessories', '').lower()
                    
                    # Check if this is an accessory/parts category by comparing with category name
                    category_lower = category_name.lower()
                    is_accessory_category = False
                    
                    # Check if category name contains accessory keywords or matches accessories category name
                    if accessories_category_name and accessories_category_name in category_lower:
                        is_accessory_category = True
                    else:
                        # Fallback: check for common accessory keywords in all languages
                        accessory_keywords_all_langs = [
                            'accessoires', 'accessories', 'accessori', 'accesorios', 'zubehör', 'accessoires',
                            'pièces', 'parts', 'pezzi', 'piezas', 'teile', 'onderdelen', 'części', 'akcesoria',
                            'spare', 'ersatz', 'reserve', 'zapasowe', 'ricambi', 'repuestos'
                        ]
                        is_accessory_category = any(keyword in category_lower for keyword in accessory_keywords_all_langs)
                    
                    # If it's an accessory category and keyword is missing, add it
                    if is_accessory_category:
                        keyword_lower = keyword.lower()
                        subcat_lower = subcat_canonical.lower()
                        
                        # Check if keyword is not in subcategory name
                        if keyword_lower not in subcat_lower:
                            # Get preposition based on language (generic approach)
                            prepositions = {
                                'french': 'pour',
                                'english': 'for',
                                'german': 'für',
                                'spanish': 'para',
                                'italian': 'per',
                                'dutch': 'voor',
                                'polish': 'dla',
                                'swedish': 'för',
                                'portuguese': 'para',
                                'russian': 'для',
                                'chinese': '的',
                                'japanese': 'の',
                                'korean': '용'
                            }
                            preposition = prepositions.get(self.language, 'for')
                            
                            subcat_canonical = f"{subcat_canonical} {preposition} {keyword}"
                            subcat_name = f"{subcat_name} {preposition} {keyword}"
                            
                            # Regenerate slug with updated name
                            subcat_slug = self.create_slug(subcat_name)
                            safe_print(f"[FIXED] Added keyword to accessory: '{subcat_canonical}'")
                    
                    # Check if this is a price category and add priceRange if it contains price information
                    price_category_names = self._get_category_names_for_language().get('price', '').lower()
                    is_price_category = price_category_names and price_category_names in category_lower
                    
                    subcat_data = {
                        'slug': subcat_slug,
                        'name': subcat_name,
                        'categoryNameCanonical': subcat_canonical,
                        'description': subcat.get('description', '')
                    }
                    
                    # Add priceRange for price categories
                    if is_price_category:
                        price_range = self._extract_price_range_from_name(subcat_canonical, keyword)
                        if price_range:
                            # NOTE: priceRange values are in CENTS (5000 = 50€, 10000 = 100€)
                            # Convert to euros by dividing by 100 when displaying/comparing
                            subcat_data['priceRange'] = price_range
                            low_price_display = price_range['lowPrice'] / 100
                            high_price_display = price_range['highPrice'] / 100 if price_range['highPrice'] else '∞'
                            safe_print(f"[PRICE] Added price range for '{subcat_canonical}': {low_price_display}€ - {high_price_display}€")
                    
                    subcategories.append(subcat_data)
                
                total_subcategories += len(subcategories)
                
                processed_categories.append({
                    'slug': category_slug,
                    'name': category_name,
                    'categoryNameCanonical': category.get('categoryNameCanonical', category_name),
                    'description': category.get('description', ''),
                    'subcategories': subcategories
                })
            
            # Validate subcategory count
            if total_subcategories < min_subcategories:
                safe_print(f"⚠️  WARNING: Only {total_subcategories} subcategories generated (minimum: {min_subcategories})")
            elif total_subcategories > max_subcategories:
                safe_print(f"⚠️  WARNING: {total_subcategories} subcategories generated (maximum: {max_subcategories})")
            else:
                safe_print(f"✅ Generated {len(processed_categories)} main categories with {total_subcategories} subcategories")
            
            # Ensure price category has at least 5 subcategories
            processed_categories = self._ensure_price_category_minimum(processed_categories, keyword)
            
            # Run post-generation analysis and optimization
            safe_print("\n🔍 Running post-generation analysis...")
            processed_categories = self.analyze_and_optimize_categories(processed_categories, keyword)
            
            # Re-check price category minimum after optimization (in case some were removed)
            processed_categories = self._ensure_price_category_minimum(processed_categories, keyword)
            
            return processed_categories
            
        except Exception as e:
            safe_print(f"❌ Error generating categories: {e}")
            return []
    
    def analyze_and_optimize_categories(self, categories, keyword):
        """Analyze and optimize generated categories for SEO issues"""
        safe_print("[ANALYSIS] Analyzing category structure...")
        
        optimized_categories = []
        issues_found = []
        fixes_applied = 0
        
        # Track all subcategory names across all categories for duplicate detection
        all_subcategory_names = {}
        
        for category in categories:
            category_name = category.get('name', '')
            subcategories = category.get('subcategories', [])
            optimized_subcategories = []
            
            for subcat in subcategories:
                subcat_name = subcat.get('name', '')
                subcat_canonical = subcat.get('categoryNameCanonical', subcat_name)
                
                # Check for duplicates across all categories
                subcat_key = subcat_canonical.lower().strip()
                
                if subcat_key in all_subcategory_names:
                    existing_category = all_subcategory_names[subcat_key]
                    issues_found.append(f"Duplicate subcategory '{subcat_canonical}' found in '{category_name}' (already exists in '{existing_category}')")
                    safe_print(f"[SKIP] Duplicate: '{subcat_canonical}' in '{category_name}' (exists in '{existing_category}')")
                    continue
                
                # Check for semantic similarity
                is_duplicate = False
                for existing_key, existing_cat in all_subcategory_names.items():
                    if self.are_categories_similar(subcat_canonical, existing_key):
                        issues_found.append(f"Similar subcategory '{subcat_canonical}' in '{category_name}' (similar to '{existing_key}' in '{existing_cat}')")
                        safe_print(f"[SKIP] Similar: '{subcat_canonical}' in '{category_name}' (similar to '{existing_key}' in '{existing_cat}')")
                        is_duplicate = True
                        break
                
                if is_duplicate:
                    continue
                
                # Register this subcategory
                all_subcategory_names[subcat_key] = category_name
                optimized_subcategories.append(subcat)
            
            # Only keep category if it has subcategories
            if optimized_subcategories:
                optimized_category = category.copy()
                optimized_category['subcategories'] = optimized_subcategories
                optimized_categories.append(optimized_category)
            else:
                issues_found.append(f"Empty category '{category_name}' removed")
                safe_print(f"[REMOVE] Empty category: '{category_name}'")
        
        # Report issues
        if issues_found:
            safe_print(f"\n[ANALYSIS] Found {len(issues_found)} issues:")
            for issue in issues_found[:10]:  # Show first 10
                safe_print(f"  - {issue}")
            if len(issues_found) > 10:
                safe_print(f"  ... and {len(issues_found) - 10} more issues")
        
        # Count fixes
        original_count = sum(len(cat.get('subcategories', [])) for cat in categories)
        optimized_count = sum(len(cat.get('subcategories', [])) for cat in optimized_categories)
        fixes_applied = original_count - optimized_count
        
        if fixes_applied > 0:
            safe_print(f"[ANALYSIS] Removed {fixes_applied} duplicate/similar subcategories")
            safe_print(f"[ANALYSIS] Final structure: {len(optimized_categories)} categories, {optimized_count} subcategories")
        else:
            safe_print(f"[ANALYSIS] No issues found - all categories are unique")
        
        return optimized_categories
    
    def save_categories(self, categories, output_file=None):
        """Save categories to JSON file"""
        if not output_file:
            # Try both possible paths depending on where script is run from
            output_file = "data/categories.json"
            if not os.path.exists("data"):
                output_file = "../data/categories.json"
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(categories, f, indent=2, ensure_ascii=False)
            
            safe_print(f"💾 Categories saved to: {output_file}")
            return output_file
            
        except Exception as e:
            safe_print(f"❌ Error saving categories: {e}")
            return None
    
    def print_summary(self, categories):
        """Print summary of generated categories"""
        total_categories = len(categories)
        total_subcategories = sum(len(cat['subcategories']) for cat in categories)
        
        safe_print("\n📊 GENERATION SUMMARY")
        safe_print("=" * 40)
        safe_print(f"Main Categories: {total_categories}")
        safe_print(f"Subcategories: {total_subcategories}")
        safe_print(f"Total Categories: {total_categories + total_subcategories}")
        
        # Show first few categories as examples
        safe_print("\n🔍 SAMPLE CATEGORIES:")
        for i, category in enumerate(categories[:5]):
            safe_print(f"\n{i+1}. {category['name']} ({category['slug']})")
            safe_print(f"   Description: {category['description']}")
            safe_print(f"   Subcategories ({len(category['subcategories'])}):")
            for subcat in category['subcategories'][:3]:
                safe_print(f"     - {subcat['name']} ({subcat['slug']})")
            if len(category['subcategories']) > 3:
                safe_print(f"     ... and {len(category['subcategories']) - 3} more")

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='AI Category Generator using Gemini 2.5 Flash')
    parser.add_argument('keyword', help='Main keyword to generate categories for')
    parser.add_argument('--language', '-l', default='french', 
                       choices=['french', 'german', 'spanish', 'italian', 'dutch', 'polish', 'swedish', 'english', 'portuguese', 'russian', 'chinese', 'japanese', 'korean'],
                       help='Output language (default: french)')
    parser.add_argument('--min-subcategories', type=int, default=50,
                       help='Minimum number of total subcategories (default: 50)')
    parser.add_argument('--max-subcategories', type=int, default=200,
                       help='Maximum number of total subcategories (default: 200)')
    parser.add_argument('--output', '-o', 
                       help='Output file path (default: auto-generated)')
    
    args = parser.parse_args()
    
    # Initialize generator
    generator = AICategoryGenerator(language=args.language)
    
    # Generate categories
    categories = generator.generate_categories(
        keyword=args.keyword,
        min_subcategories=args.min_subcategories,
        max_subcategories=args.max_subcategories
    )
    
    if categories:
        # Save to file
        output_file = generator.save_categories(categories, args.output)
        
        # Print summary
        generator.print_summary(categories)
        
        if output_file:
            safe_print(f"\n🎉 Success! Categories generated and saved to: {output_file}")
        else:
            safe_print("\n⚠️ Categories generated but could not save to file")
    else:
        safe_print("\n❌ Failed to generate categories")

if __name__ == "__main__":
    main()
