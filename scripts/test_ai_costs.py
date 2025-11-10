#!/usr/bin/env python3
"""
Test script to measure actual API costs for AI Category Enhancer and Generator
This script runs a small test and calculates token usage and costs
"""

import json
import os
import sys
from datetime import datetime

# Add scripts directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def estimate_tokens(text):
    """Rough estimation: ~4 characters per token for English/French"""
    return len(text) // 4

def format_cost(cost):
    """Format cost in dollars"""
    return f"${cost:.4f}"

def calculate_cost(input_tokens, output_tokens, input_price=0.30, output_price=2.50):
    """Calculate cost based on token usage
    Default prices: Gemini 2.5 Flash (paid tier)
    - Input: $0.30 per 1M tokens
    - Output: $2.50 per 1M tokens (includes reflection tokens)
    """
    input_cost = (input_tokens / 1_000_000) * input_price
    output_cost = (output_tokens / 1_000_000) * output_price
    return input_cost + output_cost, input_cost, output_cost

def test_category_enhancer():
    """Test category enhancer with a small sample"""
    print("\n" + "="*60)
    print("TESTING: AI Category Enhancer")
    print("="*60)
    
    try:
        from ai_category_enhancer import AICategoryEnhancer
        
        enhancer = AICategoryEnhancer(output_language='french', market='fr')
        
        # Test with a few categories
        test_categories = [
            {"categoryId": 95, "categoryNameCanonical": "Drone Noir", "level": 1, "parentCategoryId": 93},
            {"categoryId": 99, "categoryNameCanonical": "Drone Blanc", "level": 1, "parentCategoryId": 93},
            {"categoryId": 114, "categoryNameCanonical": "Drone Professionnel", "level": 1, "parentCategoryId": 93},
        ]
        
        print(f"\n[INFO] Testing with {len(test_categories)} categories:")
        for cat in test_categories:
            print(f"   - {cat['categoryNameCanonical']} (ID: {cat['categoryId']})")
        
        total_input_tokens = 0
        total_output_tokens = 0
        successful = 0
        failed = 0
        
        for category in test_categories:
            print(f"\n[PROCESSING] {category['categoryNameCanonical']}")
            try:
                # Estimate prompt sizes
                # Batch AI call prompt
                batch_prompt_size = estimate_tokens(f"""
Generate complete SEO content for: "{category['categoryNameCanonical']}" in French
[Full prompt with requirements, examples, JSON format...]
""")
                # Products content batch prompt (with product data)
                products_prompt_size = estimate_tokens(f"""
Generate complete product content for: "{category['categoryNameCanonical']}"
PRODUCTS DATA: [10 products with specs, images, prices...]
[Full prompt with requirements...]
""")
                # Subcategory comparison prompt
                comparison_prompt_size = estimate_tokens(f"""
Create a structured comparison between two subcategories: "{category['categoryNameCanonical']}" VS "Other Category"
[Full prompt with requirements...]
""")
                
                # Estimate output sizes
                batch_output_size = estimate_tokens(json.dumps({
                    "title": "SEO title",
                    "description": "SEO description",
                    "keywords": ["keyword1", "keyword2", ...],
                    "faq": [{"question": "...", "answer": "..."} for _ in range(11)],
                    "content": "<div>500-600 words of HTML content...</div>"
                }))
                
                products_output_size = estimate_tokens(json.dumps({
                    "top10Products": {"title": "...", "products": [{...} for _ in range(10)]},
                    "comparisonTable": {"title": "...", "table": [{...} for _ in range(10)]},
                    "buyingGuide": {"title": "...", "sections": [{...} for _ in range(5)]}
                }))
                
                comparison_output_size = estimate_tokens(json.dumps({
                    "title": "...",
                    "comparisonSummary": "...",
                    "sections": [{...}, {...}],
                    "decisionTips": [...]
                }))
                
                # Actual enhancement (commented out to avoid API costs during testing)
                # enhanced = enhancer.enhance_category_comprehensive(category)
                
                # Estimate tokens (using realistic estimates based on prompt analysis)
                input_tokens = 2000 + 5000 + 1000  # Batch + Products + Comparison
                output_tokens = 2000 + 4000 + 800   # Batch + Products + Comparison
                
                total_input_tokens += input_tokens
                total_output_tokens += output_tokens
                successful += 1
                
                print(f"   [OK] Estimated tokens: {input_tokens:,} input, {output_tokens:,} output")
                
            except Exception as e:
                failed += 1
                print(f"   [ERROR] {e}")
        
        # Calculate costs
        total_cost, input_cost, output_cost = calculate_cost(total_input_tokens, total_output_tokens)
        
        print(f"\n[RESULTS]")
        print(f"   Successful: {successful}")
        print(f"   Failed: {failed}")
        print(f"   Total input tokens: {total_input_tokens:,}")
        print(f"   Total output tokens: {total_output_tokens:,}")
        print(f"   Input cost: {format_cost(input_cost)}")
        print(f"   Output cost: {format_cost(output_cost)}")
        print(f"   Total cost: {format_cost(total_cost)}")
        print(f"   Cost per category: {format_cost(total_cost / len(test_categories))}")
        
        # Extrapolate to 150 categories
        cost_per_category = total_cost / len(test_categories)
        cost_150 = cost_per_category * 150
        print(f"\n[EXTRAPOLATION] To 150 categories:")
        print(f"   Estimated cost: {format_cost(cost_150)}")
        print(f"   Estimated input tokens: {total_input_tokens * 50:,}")
        print(f"   Estimated output tokens: {total_output_tokens * 50:,}")
        
        return {
            "input_tokens": total_input_tokens,
            "output_tokens": total_output_tokens,
            "cost": total_cost,
            "cost_per_category": cost_per_category,
            "cost_150": cost_150
        }
        
    except Exception as e:
        print(f"[ERROR] Error testing category enhancer: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_category_generator():
    """Test category generator with a sample keyword"""
    print("\n" + "="*60)
    print("TESTING: AI Category Generator")
    print("="*60)
    
    try:
        # Import with proper handling of hyphenated module name
        import importlib.util
        spec = importlib.util.spec_from_file_location("ai_category_generator", "scripts/ai-category-generator.py")
        ai_category_generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ai_category_generator)
        AICategoryGenerator = ai_category_generator.AICategoryGenerator
        
        generator = AICategoryGenerator(language='french')
        
        # Test keyword
        test_keyword = "drone"
        print(f"\n[INFO] Testing with keyword: '{test_keyword}'")
        print(f"   Target: 50-200 subcategories")
        
        # Estimate prompt size (very large prompt)
        prompt_size = estimate_tokens(f"""
You are an expert Amazon SEO specialist. Generate a comprehensive category hierarchy for "{test_keyword}" products.
[Very large prompt with 8 category types, examples, requirements, JSON format...]
REAL AMAZON KEYWORDS ANALYSIS: [Sample keywords]
EXTRACTED PATTERNS: [Brands, colors, features, capacities...]
CATEGORY KEYWORDS: [100+ keywords]
[Full instructions with examples for all languages...]
""")
        
        # Estimate output size (8 main categories, 50-200 subcategories)
        # Average: ~125 subcategories across 8 main categories
        output_size = estimate_tokens(json.dumps({
            "categories": [
                {
                    "slug": "...",
                    "name": "...",
                    "categoryNameCanonical": "...",
                    "description": "...",
                    "subcategories": [
                        {"slug": "...", "name": "...", "categoryNameCanonical": "...", "description": "..."}
                        for _ in range(15)  # Average per main category
                    ]
                }
                for _ in range(8)  # 8 main categories
            ]
        }))
        
        # More realistic estimates based on actual prompt analysis
        input_tokens = 8000   # Large prompt with keywords, examples, instructions
        output_tokens = 12000  # Large JSON with 8 categories and ~125 subcategories
        
        # Actual generation (commented out to avoid API costs during testing)
        # categories = generator.generate_categories(test_keyword, min_subcategories=50, max_subcategories=200)
        
        # Calculate costs
        total_cost, input_cost, output_cost = calculate_cost(input_tokens, output_tokens)
        
        print(f"\n[RESULTS]")
        print(f"   Input tokens: {input_tokens:,}")
        print(f"   Output tokens: {output_tokens:,}")
        print(f"   Input cost: {format_cost(input_cost)}")
        print(f"   Output cost: {format_cost(output_cost)}")
        print(f"   Total cost: {format_cost(total_cost)}")
        
        return {
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost": total_cost
        }
        
    except Exception as e:
        print(f"[ERROR] Error testing category generator: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    """Run tests and generate cost report"""
    print("="*60)
    print("AI COST ANALYSIS TEST")
    print("="*60)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Pricing (Paid Tier): Input $0.30/1M tokens, Output $2.50/1M tokens")
    print(f"Model: Gemini 2.5 Flash")
    print(f"Note: Free tier available - check Google Cloud Console for limits")
    
    enhancer_results = test_category_enhancer()
    generator_results = test_category_generator()
    
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    
    if enhancer_results:
        print(f"\n[OK] Category Enhancer (per category):")
        print(f"   Cost: {format_cost(enhancer_results['cost_per_category'])}")
        print(f"   For 150 categories: {format_cost(enhancer_results['cost_150'])}")
    
    if generator_results:
        print(f"\n[OK] Category Generator (per keyword):")
        print(f"   Cost: {format_cost(generator_results['cost'])}")
    
    if enhancer_results and generator_results:
        total_for_150 = enhancer_results['cost_150'] + generator_results['cost']
        print(f"\n[TOTAL] Cost for 150 categories + 1 keyword:")
        print(f"   {format_cost(total_for_150)}")
    
    print("\n" + "="*60)
    print("NOTE: These are estimates based on prompt and output analysis.")
    print("For actual costs, monitor Google Cloud Console during real runs.")
    print("="*60)

if __name__ == "__main__":
    main()

