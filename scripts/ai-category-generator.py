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
        self.model = genai.GenerativeModel('gemini-2.5-flash')
        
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
                'usage_intention': 'Par Usage'
            },
            'english': {
                'type_usage': 'By Type',
                'capacity': 'By Size',  # Will be adapted by AI based on product type
                'usage_material': 'By Material',
                'price': 'By Price',
                'features': 'By Features',
                'brands': 'By Brand',
                'color': 'By Style',
                'usage_intention': 'By Usage'
            },
            'german': {
                'type_usage': 'Nach Typ',
                'capacity': 'Nach Größe',  # Will be adapted by AI based on product type
                'usage_material': 'Nach Material',
                'price': 'Nach Preis',
                'features': 'Nach Funktionen',
                'brands': 'Nach Marke',
                'color': 'Nach Stil',
                'usage_intention': 'Nach Verwendung'
            },
            'spanish': {
                'type_usage': 'Por Tipo',
                'capacity': 'Por Tamaño',  # Will be adapted by AI based on product type
                'usage_material': 'Por Material',
                'price': 'Por Precio',
                'features': 'Por Características',
                'brands': 'Por Marca',
                'color': 'Por Estilo',
                'usage_intention': 'Por Uso'
            },
            'italian': {
                'type_usage': 'Per Tipo',
                'capacity': 'Per Dimensione',  # Will be adapted by AI based on product type
                'usage_material': 'Per Materiale',
                'price': 'Per Prezzo',
                'features': 'Per Caratteristiche',
                'brands': 'Per Marca',
                'color': 'Per Stile',
                'usage_intention': 'Per Uso'
            },
            'dutch': {
                'type_usage': 'Op Type',
                'capacity': 'Op Grootte',  # Will be adapted by AI based on product type
                'usage_material': 'Op Materiaal',
                'price': 'Op Prijs',
                'features': 'Op Functionaliteit',
                'brands': 'Op Merk',
                'color': 'Op Stijl',
                'usage_intention': 'Op Gebruik'
            },
            'polish': {
                'type_usage': 'Według Typu',
                'capacity': 'Według Rozmiaru',  # Will be adapted by AI based on product type
                'usage_material': 'Według Materiału',
                'price': 'Według Ceny',
                'features': 'Według Funkcjonalności',
                'brands': 'Według Marki',
                'color': 'Według Stylu',
                'usage_intention': 'Według Użycia'
            }
        }
        
        # Default to English if language not found
        return category_names_map.get(self.language, category_names_map['english'])
        
    def create_slug(self, text):
        """Create SEO-friendly slug from text"""
        slug = text.lower()
        
        # Handle accented characters
        slug = re.sub(r'[áàäâãāăą]', 'a', slug)
        slug = re.sub(r'[éèëêēĕėę]', 'e', slug)
        slug = re.sub(r'[íìïîīĭį]', 'i', slug)
        slug = re.sub(r'[óòöôõōŏő]', 'o', slug)
        slug = re.sub(r'[úùüûūŭůű]', 'u', slug)
        slug = re.sub(r'[ýỳÿŷ]', 'y', slug)
        slug = re.sub(r'[ñńņň]', 'n', slug)
        slug = re.sub(r'[çćĉċč]', 'c', slug)
        slug = re.sub(r'[ß]', 'ss', slug)
        
        # Remove special characters and replace spaces with hyphens
        slug = re.sub(r'[^a-z0-9\s-]', '', slug)
        slug = re.sub(r'[-\s]+', '-', slug)
        slug = slug.strip('-')
        
        return slug
    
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
            
            # Print extracted patterns
            if analysis.get('brands'):
                safe_print(f"   🏷️  Brands extracted: {len(analysis['brands'])} ({', '.join(analysis['brands'][:10])}{'...' if len(analysis['brands']) > 10 else ''})")
            if analysis.get('colors'):
                safe_print(f"   🎨 Colors extracted: {len(analysis['colors'])} ({', '.join(analysis['colors'][:10])})")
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
    
    def _extract_keyword_patterns(self, keywords, base_keyword):
        """Extract brands, colors, capacities, features, and materials from keywords (generic for any product)"""
        base_word = base_keyword.lower().split()[0]
        
        # Generic collections
        known_brands = set()
        colors = set()
        capacities = set()
        features = set()
        materials = set()
        
        # Common generic brand patterns (major international brands that appear across product categories)
        # These are major brands that could appear in any product category
        major_brands = ['philips', 'bosch', 'siemens', 'samsung', 'lg', 'panasonic', 'braun', 
                       'black decker', 'dewalt', 'makita', 'milwaukee', 'ryobi', 'hitachi',
                       'xiaomi', 'dyson', 'hoover', 'miele', 'electrolux', 'whirlpool',
                       'kenwood', 'kitchenaid', 'cuisinart', 'ninja', 'moulinex', 'tefal',
                       'seb', 'severin', 'taurus', 'salter', 'princess', 'smeg', 'wmf']
        
        # Patterns to extract
        for kw in keywords:
            kw_lower = kw.lower()
            kw_original = kw  # Keep original for case detection
            
            # Remove base keyword to get the modifier
            modifier = kw_lower.replace(base_word, '').strip()
            
            # Extract brands - look for:
            # 1. Words that appear after base keyword and are capitalized (likely brand names)
            # 2. Known major brands
            # 3. Words that appear consistently across multiple keywords (likely brands)
            
            # Split keyword and check for capitalized words after base keyword
            words = kw.split()
            base_found = False
            for word in words:
                word_lower = word.lower()
                if base_word in word_lower:
                    base_found = True
                    continue
                
                if base_found:
                    # Check if word looks like a brand (capitalized, or known major brand)
                    if word[0].isupper() and len(word) > 2:
                        # Could be a brand - add if it appears in multiple keywords
                        known_brands.add(word)
                    # Check against major brands
                    if word_lower in major_brands:
                        known_brands.add(word.title() if word.islower() else word)
            
            # Also check for major brands anywhere in keyword
            for brand in major_brands:
                if brand in kw_lower:
                    # Extract the brand name properly
                    brand_variations = [brand, brand.title(), brand.capitalize()]
                    for bv in brand_variations:
                        if bv in kw_original or bv.lower() in kw_lower:
                            known_brands.add(bv.title() if bv.islower() else bv)
            
            # Extract colors (generic color names)
            color_patterns = ['blanc', 'noir', 'gris', 'rose', 'bleu', 'vert', 'rouge', 'beige',
                            'creme', 'chrome', 'inox', 'argent', 'transparent', 'pink', 'white',
                            'black', 'grey', 'silver', 'red', 'blue', 'green', 'yellow', 'orange',
                            'purple', 'violet', 'brown', 'marron', 'gold', 'or', 'bronze']
            for color in color_patterns:
                if color in kw_lower:
                    colors.add(color.title() if color not in ['inox', 'chrome', 'or'] else color.capitalize())
            
            # Extract capacities/sizes (generic patterns)
            # Numbers with units (L, litres, kg, g, W, V, etc.)
            capacity_patterns = re.findall(r'(\d+[,.]?\d*\s*(?:l|litres?|litre|kg|g|w|v|ah|mah|inch|cm|m))', kw_lower)
            for cap in capacity_patterns:
                capacities.add(cap)
            # Size indicators
            size_indicators = ['xl', 'xxl', 'xxxl', 'mini', 'compact', 'grand', 'large', 'petit', 
                             'small', 'medium', 'moyen', 'big', 'grande', 'standard']
            for size in size_indicators:
                if size in kw_lower:
                    capacities.add(size.title())
            
            # Extract features (generic feature patterns)
            feature_patterns = ['double', 'dual', 'duo', 'triple', 'digital', 'smart', 'intelligent',
                              'connectée', 'connectee', 'connected', 'wifi', 'bluetooth', 'manuel', 'manual',
                              'automatique', 'automatic', 'programmable', 'rapide', 'fast', 'quick',
                              'silencieuse', 'silent', 'quiet', 'compact', 'portable', 'vertical', 'tower',
                              'stack', 'wireless', 'sans fil', 'filaire', 'corded', 'rechargeable',
                              'battery', 'batterie', 'ergonomique', 'ergonomic', 'pliable', 'folding',
                              'led', 'lcd', 'touch', 'tactile', 'remote', 'télécommande']
            for feature in feature_patterns:
                if feature in kw_lower:
                    features.add(feature.title() if not feature.startswith('sans') else feature)
            
            # Extract materials (generic material patterns)
            material_patterns = ['céramique', 'ceramic', 'verre', 'glass', 'inox', 'stainless', 'steel',
                               'silicone', 'plastique', 'plastic', 'metal', 'métal', 'aluminium', 'aluminum',
                               'bois', 'wood', 'cuir', 'leather', 'tissu', 'fabric', 'textile']
            for material in material_patterns:
                if material in kw_lower:
                    materials.add(material.title() if material not in ['inox'] else material.capitalize())
        
        return {
            'brands': sorted(list(known_brands)),
            'colors': sorted(list(colors)),
            'capacities': sorted(list(capacities)),
            'features': sorted(list(features)),
            'materials': sorted(list(materials))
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
            
            # Add extracted patterns
            if keyword_analysis.get('brands'):
                keyword_context += f"\nBRANDS FOUND ({len(keyword_analysis['brands'])}): {', '.join(keyword_analysis['brands'][:30])}"
                if len(keyword_analysis['brands']) > 30:
                    keyword_context += f" ... and {len(keyword_analysis['brands']) - 30} more"
            
            if keyword_analysis.get('colors'):
                keyword_context += f"\nCOLORS FOUND ({len(keyword_analysis['colors'])}): {', '.join(keyword_analysis['colors'])}"
            
            if keyword_analysis.get('capacities'):
                keyword_context += f"\nCAPACITIES/SIZES FOUND ({len(keyword_analysis['capacities'])}): {', '.join(keyword_analysis['capacities'][:20])}"
            
            if keyword_analysis.get('features'):
                keyword_context += f"\nFEATURES FOUND ({len(keyword_analysis['features'])}): {', '.join(keyword_analysis['features'][:30])}"
            
            keyword_context += f"""

IMPORTANT: You MUST include ALL brands found above in the "{category_names['brands']}" category, including: """
            if keyword_analysis.get('brands'):
                keyword_context += ', '.join(keyword_analysis['brands'][:20])
                if len(keyword_analysis['brands']) > 20:
                    keyword_context += f" and {len(keyword_analysis['brands']) - 20} more brands"
            keyword_context += "\nDo not miss any brands from the extracted list above."
        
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
Type 4: {category_names['price']} - CRITICAL: This category MUST be created with price-based subcategories. 
IMPORTANT: ALL price subcategories MUST include the product keyword "{keyword}" in their names. Examples for {language_name}:
  - French: "{keyword} pas cher", "{keyword} économique", "{keyword} entrée de gamme", "{keyword} milieu de gamme", "{keyword} haut de gamme", "{keyword} premium", "{keyword} luxe"
  - English: "{keyword} budget", "{keyword} affordable", "{keyword} entry-level", "{keyword} mid-range", "{keyword} high-end", "{keyword} premium", "{keyword} luxury"
  - German: "{keyword} günstig", "{keyword} budget", "{keyword} einstiegsmodell", "{keyword} mittelklasse", "{keyword} hochwertig", "{keyword} premium", "{keyword} luxus"
  - Spanish: "{keyword} barato", "{keyword} económico", "{keyword} gama de entrada", "{keyword} gama media", "{keyword} gama alta", "{keyword} premium", "{keyword} lujo"
  - Italian: "{keyword} economico", "{keyword} budget", "{keyword} fascia bassa", "{keyword} fascia media", "{keyword} fascia alta", "{keyword} premium", "{keyword} lusso"
  - Dutch: "{keyword} goedkoop", "{keyword} budget", "{keyword} instapmodel", "{keyword} middenklasse", "{keyword} hoogwaardig", "{keyword} premium", "{keyword} luxe"
  - Polish: "{keyword} tani", "{keyword} budżetowy", "{keyword} wejściowy", "{keyword} średnia klasa", "{keyword} wysokiej jakości", "{keyword} premium", "{keyword} luksusowy"
  CRITICAL: Replace "{keyword}" with the actual product keyword (e.g., "chaise", "airfryer", "aspirateur") in ALL price subcategory names.
  Translate appropriately to {language_name} and create 5-8 price-based subcategories, ALL including the product keyword.
Type 5: {category_names['features']} (e.g., with accessories, smart connected, digital, automatic - adapt to product type)
Type 6: {category_names['brands']} (use ALL brands extracted from keywords - see BRANDS FOUND section above)
Type 7: {category_names['color']} (e.g., white, black, colors, styles - adapt to product type)
Type 8: {category_names['usage_intention']} (e.g., for professional, for home, for specific use cases - adapt to product type)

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
1. Organize main categories by TYPE (8 types above), not by individual products
2. Each main category type should have MULTIPLE subcategories (minimum 3-8 per main category)
3. Use category keywords provided to create realistic subcategories
4. Focus on REAL Amazon search patterns and actual buyer behavior
5. Avoid novelty/gift categories and non-Amazon brands (e.g., Lidl, Carrefour, Aldi)
6. Use simple, direct naming that matches Amazon's category structure
7. All output MUST be in {language_name} language

CATEGORY STRUCTURE RULES:
- Generate main categories organized by the 8 types above
- Each main category: 3-8 subcategories (use category keywords provided)
- TOTAL SUBCATEGORIES: Minimum {min_subcategories}, Maximum {max_subcategories}
- Subcategories should be based on the category keywords provided and real search intent
- Use consistent naming patterns throughout
- DO NOT create duplicate or overlapping categories
- DO NOT include "A -", "B -", "Type 1", "Type 2", or any organizational prefixes in category names
- Keep main category names SHORT and SIMPLE (e.g., "{category_names['brands']}" not "Modèles Spécifiques / Marques et Collections")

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
- "{category_names['price']}" → MANDATORY: Create this main category with 5-8 price-based subcategories. 
  CRITICAL: ALL price subcategories MUST include the product keyword "{keyword}" in their names. Examples:
  * French: "{keyword} pas cher", "{keyword} économique", "{keyword} entrée de gamme", "{keyword} milieu de gamme", "{keyword} haut de gamme", "{keyword} premium", "{keyword} luxe", "{keyword} milieu-haut de gamme"
  * English: "{keyword} budget", "{keyword} affordable", "{keyword} entry-level", "{keyword} mid-range", "{keyword} high-end", "{keyword} premium", "{keyword} luxury", "{keyword} mid-high range"
  * German: "{keyword} günstig", "{keyword} budget", "{keyword} einstiegsmodell", "{keyword} mittelklasse", "{keyword} hochwertig", "{keyword} premium", "{keyword} luxus", "{keyword} mittel-oberklasse"
  * Spanish: "{keyword} barato", "{keyword} económico", "{keyword} gama de entrada", "{keyword} gama media", "{keyword} gama alta", "{keyword} premium", "{keyword} lujo", "{keyword} gama media-alta"
  * Italian: "{keyword} economico", "{keyword} budget", "{keyword} fascia bassa", "{keyword} fascia media", "{keyword} fascia alta", "{keyword} premium", "{keyword} lusso", "{keyword} fascia media-alta"
  * Dutch: "{keyword} goedkoop", "{keyword} budget", "{keyword} instapmodel", "{keyword} middenklasse", "{keyword} hoogwaardig", "{keyword} premium", "{keyword} luxe", "{keyword} midden-hoogwaardig"
  * Polish: "{keyword} tani", "{keyword} budżetowy", "{keyword} wejściowy", "{keyword} średnia klasa", "{keyword} wysokiej jakości", "{keyword} premium", "{keyword} luksusowy", "{keyword} średnio-wysoka klasa"
  CRITICAL: Replace "{keyword}" with the actual product keyword (e.g., "chaise", "airfryer", "aspirateur") in ALL price subcategory names.
  Translate to {language_name} and ensure this category is ALWAYS created with product keyword included in all subcategory names.
- "{category_names['features']}" → subcategories: features from extracted features and category keywords
- "{category_names['brands']}" → subcategories: ALL brands from the BRANDS FOUND list above (do not miss any)
- "{category_names['color']}" → subcategories: colors and styles from extracted colors (use category keywords if available)
- "{category_names['usage_intention']}" → subcategories: specific use cases and purchase intentions (use category keywords)

AVOID:
- Novelty/gift categories
- Non-Amazon brands (Lidl, Carrefour, Aldi, etc.)
- Poetic or trendy names without search volume
- Duplicate or overlapping categories
- Overly specific micro-categories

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
- You MUST generate main categories organized by the 8 types above
- Category names must be CLEAN and SHORT - NO prefixes like "A -", "B -", "Type 1:", etc.
- Use ONLY the short category type name (e.g., "{category_names['brands']}" not "Modèles Spécifiques / Marques et Collections")
- Keep names simple: "{category_names['brands']}", "{category_names['color']}", "{category_names['price']}", etc.
- TOTAL SUBCATEGORIES across all main categories: Minimum {min_subcategories}, Maximum {max_subcategories}
- Use the category keywords provided to create realistic subcategories
- Base categories on actual Amazon product listings and customer search patterns
- Focus on products that customers actually buy
- Each main category should have at least 3 subcategories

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
            seen_subcategory_names = {}
            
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
                    
                    if subcat_key in seen_subcategory_names:
                        origin_category = seen_subcategory_names[subcat_key]
                        safe_print(f"[SKIP] Duplicate subcategory '{subcat_canonical}' found in '{category_name}' (already used in '{origin_category}'). Skipping to avoid cannibalization.")
                        continue
                    
                    subcat_slug = subcat.get('slug', self.create_slug(subcat_name))
                    seen_subcategory_names[subcat_key] = category_name
                    
                    subcategories.append({
                        'slug': subcat_slug,
                        'name': subcat_name,
                        'categoryNameCanonical': subcat_canonical,
                        'description': subcat.get('description', '')
                    })
                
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
            
            return processed_categories
            
        except Exception as e:
            safe_print(f"❌ Error generating categories: {e}")
            return []
    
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
