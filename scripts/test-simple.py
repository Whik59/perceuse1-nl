#!/usr/bin/env python3
"""
Simple test script to scrape products for "chaise doree argentee"
Just a basic test, nothing fancy
"""

import sys
import os

# Add scripts directory to path
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, script_dir)

# Import scraper
import importlib.util
spec = importlib.util.spec_from_file_location("amazon_product_scraper", os.path.join(script_dir, "amazon-product-scraper.py"))
amazon_scraper_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(amazon_scraper_module)

AmazonScraper = amazon_scraper_module.AmazonScraper
safe_print = amazon_scraper_module.safe_print

def main():
    safe_print("=" * 70)
    safe_print("SIMPLE TEST - Scraping 'chaise doree argentee'")
    safe_print("=" * 70)
    
    # Initialize scraper for France
    scraper = AmazonScraper(market='fr')
    
    # Simple search
    keyword = "chaise doree argentee"
    safe_print(f"\n[SEARCH] Searching for: '{keyword}'")
    safe_print(f"[TARGET] Getting 5 products\n")
    
    # Search products
    products = scraper.search_products(keyword, page=1)
    
    if not products:
        safe_print("[ERROR] No products found!")
        return
    
    safe_print(f"[OK] Found {len(products)} products on search page")
    
    # Display all products found on the page in order
    safe_print(f"\n" + "=" * 70)
    safe_print(f"[LISTING] All products found on search page (in order):")
    safe_print("=" * 70)
    
    for i, product in enumerate(products, 1):
        title = product.get('title', 'Unknown')
        asin = product.get('asin', 'N/A')
        price = product.get('price', 'N/A')
        rating = product.get('rating', 0)
        url = product.get('url', 'N/A')[:80] + "..." if len(product.get('url', '')) > 80 else product.get('url', 'N/A')
        
        # Mark which ones will be processed in detail
        marker = " >>> [WILL PROCESS]" if i <= 5 else ""
        
        safe_print(f"\n{i}. {title[:70]}{'...' if len(title) > 70 else ''}{marker}")
        safe_print(f"    ASIN: {asin}")
        safe_print(f"    Price: {price}")
        safe_print(f"    Rating: {rating}/5" if rating > 0 else "    Rating: N/A")
        safe_print(f"    URL: {url}")
    
    safe_print(f"\n" + "=" * 70)
    safe_print(f"[INFO] Total products on page: {len(products)}")
    safe_print(f"[INFO] Will process first 5 products in detail")
    safe_print("=" * 70)
    
    # Get detailed info for first 5 products
    safe_print(f"\n[PROCESSING] Getting detailed info for first 5 products...\n")
    all_products = []
    for i, product in enumerate(products[:5], 1):
        safe_print(f"[PROCESSING] Product {i}/5: {product.get('title', 'Unknown')[:50]}...")
        
        # Get detailed product info
        detailed = scraper.get_detailed_product_info(product)
        if detailed:
            all_products.append(detailed)
            safe_print(f"  [OK] Got detailed info: {len(detailed.get('images', []))} images")
        else:
            safe_print(f"  [WARNING] Could not get detailed info")
    
    safe_print(f"\n" + "=" * 70)
    safe_print(f"[RESULTS] Detailed info scraped for {len(all_products)} products")
    safe_print("=" * 70)
    
    for i, product in enumerate(all_products, 1):
        safe_print(f"\n{i}. {product.get('title', 'Unknown')[:60]}")
        safe_print(f"   ASIN: {product.get('asin', 'N/A')}")
        safe_print(f"   Price: {product.get('price', 'N/A')}")
        safe_print(f"   Rating: {product.get('rating', 0)}/5")
        safe_print(f"   Images: {len(product.get('images', []))}")
        safe_print(f"   Reviews: {product.get('review_count', 0)}")
    
    safe_print("\n[SUCCESS] Test completed!")

if __name__ == "__main__":
    main()

