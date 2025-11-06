#!/usr/bin/env python3
"""
Test script to scrape 5 products from a specific subcategory
Usage: python scripts/test-scrape-category.py --category "chaise pour enfant" --country fr
"""

import sys
import os
import json
from datetime import datetime

# Add scripts directory to path to import scraper
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, script_dir)

# Import directly from the module file (handle hyphen in filename)
import importlib.util
spec = importlib.util.spec_from_file_location("amazon_product_scraper", os.path.join(script_dir, "amazon-product-scraper.py"))
amazon_scraper_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(amazon_scraper_module)

AmazonScraper = amazon_scraper_module.AmazonScraper
safe_print = amazon_scraper_module.safe_print

def find_category_by_name(categories, category_name):
    """Find a category by name (case-insensitive partial match)"""
    category_name_lower = category_name.lower()
    
    for cat in categories:
        cat_name = cat.get('name', '').lower()
        if category_name_lower in cat_name or cat_name in category_name_lower:
            return cat
    
    return None

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Test script to scrape products from a specific category')
    parser.add_argument('--category', '-c', default='chaise pour enfant',
                       help='Category name to scrape (default: "chaise pour enfant")')
    parser.add_argument('--country', default='fr',
                       choices=['fr', 'de', 'es', 'it', 'nl', 'pl', 'se', 'com'],
                       help='Target country (default: fr)')
    parser.add_argument('--count', '-n', type=int, default=5,
                       help='Number of products to scrape (default: 5)')
    
    args = parser.parse_args()
    
    safe_print("=" * 70)
    safe_print("TEST SCRAPER - Single Category Product Scraping")
    safe_print("=" * 70)
    safe_print(f"[TARGET] Category: '{args.category}'")
    safe_print(f"[TARGET] Country: {args.country.upper()}")
    safe_print(f"[TARGET] Products to scrape: {args.count}")
    safe_print("")
    
    # Initialize scraper
    scraper = AmazonScraper(market=args.country)
    
    if not scraper.categories:
        safe_print("[ERROR] No categories found! Make sure data/categories.json exists.")
        return 1
    
    safe_print(f"[OK] Loaded {len(scraper.categories)} categories")
    
    # Find the target category
    target_category = find_category_by_name(scraper.categories, args.category)
    
    if not target_category:
        safe_print(f"[ERROR] Category '{args.category}' not found!")
        safe_print("\n[INFO] Available categories (first 20):")
        for i, cat in enumerate(scraper.categories[:20], 1):
            level_indicator = "MAIN" if cat['level'] == 0 else "SUB"
            safe_print(f"  {i}. [{level_indicator}] {cat.get('name', 'Unknown')}")
        if len(scraper.categories) > 20:
            safe_print(f"  ... and {len(scraper.categories) - 20} more")
        return 1
    
    # Display category info
    safe_print(f"\n[FOUND] Category found:")
    safe_print(f"  Name: {target_category.get('name', 'Unknown')}")
    safe_print(f"  ID: {target_category.get('categoryId', 'Unknown')}")
    safe_print(f"  Level: {target_category.get('level', 'Unknown')} ({'Main' if target_category.get('level') == 0 else 'Subcategory'})")
    safe_print(f"  Slug: {target_category.get('slug', 'Unknown')}")
    safe_print(f"  Needs products: {target_category.get('needs_products', False)}")
    safe_print(f"  Recommended products: {target_category.get('recommended_products', 0)}")
    
    # Check if it's a main category (which doesn't have products)
    if target_category.get('level') == 0:
        safe_print(f"\n[WARNING] This is a main category (organizational only - no products)")
        safe_print(f"[INFO] Looking for subcategories under this main category...")
        
        # Find subcategories
        parent_id = target_category.get('categoryId')
        subcategories = [cat for cat in scraper.categories 
                        if cat.get('parentId') == parent_id and cat.get('level') == 1]
        
        if not subcategories:
            safe_print("[ERROR] No subcategories found under this main category!")
            return 1
        
        safe_print(f"[FOUND] {len(subcategories)} subcategories found. Using first one:")
        target_category = subcategories[0]
        safe_print(f"  -> {target_category.get('name', 'Unknown')}")
    
    # Temporarily override recommended_products for this test
    original_recommended = target_category.get('recommended_products', 5)
    target_category['recommended_products'] = args.count
    
    safe_print(f"\n[START] Scraping {args.count} products from '{target_category.get('name')}'...")
    safe_print("=" * 70)
    
    try:
        # Scrape products
        products = scraper.scrape_category_products(target_category)
        
        safe_print("\n" + "=" * 70)
        safe_print("[RESULTS] Scraping completed!")
        safe_print("=" * 70)
        safe_print(f"[SUCCESS] Scraped {len(products)} products")
        
        if products:
            safe_print("\n[PRODUCTS] Scraped products:")
            for i, product in enumerate(products, 1):
                title = product.get('title', 'Unknown')[:60]
                price = product.get('price', 'N/A')
                rating = product.get('rating', 0)
                asin = product.get('asin', 'Unknown')
                safe_print(f"  {i}. {title}...")
                safe_print(f"     ASIN: {asin} | Price: {price} | Rating: {rating}/5")
            
            # Save test results
            test_results = {
                'test_info': {
                    'category_name': target_category.get('name'),
                    'category_id': target_category.get('categoryId'),
                    'category_slug': target_category.get('slug'),
                    'country': args.country,
                    'requested_count': args.count,
                    'scraped_count': len(products),
                    'test_date': datetime.now().isoformat()
                },
                'products': products
            }
            
            output_file = f"test_scrape_{args.country}_{target_category.get('slug', 'category').replace('/', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(test_results, f, indent=2, ensure_ascii=False)
            
            safe_print(f"\n[SAVE] Test results saved to: {output_file}")
            safe_print(f"[INFO] Individual product files saved in: data/products/{target_category.get('slug', 'category')}/")
        else:
            safe_print("\n[WARNING] No products were scraped!")
            safe_print("[INFO] This could be due to:")
            safe_print("  - No products found for this category")
            safe_print("  - All products were filtered out")
            safe_print("  - Amazon blocking requests")
        
        return 0
        
    except Exception as e:
        safe_print(f"\n[ERROR] Scraping failed: {e}")
        import traceback
        safe_print(traceback.format_exc())
        return 1

if __name__ == "__main__":
    exit(main())

