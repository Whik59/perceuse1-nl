#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Calculate cost estimation for category enhancement with Gemini Flash 2.5 vs Pro 2.5
"""
import sys

def safe_print(message):
    """Safe print that handles encoding issues"""
    try:
        print(message)
    except UnicodeEncodeError:
        print(message.encode('utf-8', errors='ignore').decode('utf-8'))

# Gemini 2.5 Flash Pricing (Updated 2025)
# Source: Google AI Studio official pricing
FLASH_INPUT_COST_PER_1M = 0.30  # $0.30 per 1M input tokens (text/image/video)
FLASH_OUTPUT_COST_PER_1M = 2.50  # $2.50 per 1M output tokens

# Gemini 2.5 Pro Pricing (Updated 2025)
# Source: Google AI Studio official pricing
PRO_INPUT_COST_PER_1M = 1.25  # $1.25 per 1M input tokens (for requests < 200K tokens)
PRO_OUTPUT_COST_PER_1M = 10.00  # $10.00 per 1M output tokens (for requests <= 200K tokens)
# Note: For requests > 200K tokens: Input $2.50/M, Output $15.00/M

# Token estimation per subcategory (OPTIMIZED - reduced from 5 to 3 API calls)
# 1. enhance_category_batch_ai: title, description, keywords, FAQ (11), content (500-600 words)
BATCH_INPUT_TOKENS = 1500  # Prompt ~1500 tokens
BATCH_OUTPUT_TOKENS = 2200  # JSON with title, description, 12 keywords, 11 FAQ, 600-word content

# 2. generate_products_content_batch: OPTIMIZED - Top 10 + Comparison Table + Buying Guide in ONE call
# Input: Large prompt (~1500 tokens) + product data (~10 products * 400 tokens = 4000 tokens)
# This replaces 3 separate calls (Top 10, Comparison, Buying Guide)
PRODUCTS_BATCH_INPUT_TOKENS = 5500  # Comprehensive prompt + product data for 10 products
PRODUCTS_BATCH_OUTPUT_TOKENS = 5000  # Top 10 reviews (3500) + Comparison table (800) + Buying guide (700)

# 3. generate_subcategory_comparison: Subcategory comparison
SUBCAT_COMP_INPUT_TOKENS = 500  # Prompt
SUBCAT_COMP_OUTPUT_TOKENS = 1200  # 300-400 word comparison

# Total per subcategory (OPTIMIZED: Reduced from 5 to 3 API calls = 40% reduction)
TOKENS_PER_SUBCATEGORY_INPUT = (
    BATCH_INPUT_TOKENS +
    PRODUCTS_BATCH_INPUT_TOKENS +
    SUBCAT_COMP_INPUT_TOKENS
)

TOKENS_PER_SUBCATEGORY_OUTPUT = (
    BATCH_OUTPUT_TOKENS +
    PRODUCTS_BATCH_OUTPUT_TOKENS +
    SUBCAT_COMP_OUTPUT_TOKENS
)

def calculate_cost(num_subcategories, input_tokens_per_subcat, output_tokens_per_subcat, 
                   input_cost_per_1m, output_cost_per_1m, model_name):
    """Calculate total cost for enhancing subcategories"""
    total_input_tokens = num_subcategories * input_tokens_per_subcat
    total_output_tokens = num_subcategories * output_tokens_per_subcat
    
    input_cost = (total_input_tokens / 1_000_000) * input_cost_per_1m
    output_cost = (total_output_tokens / 1_000_000) * output_cost_per_1m
    total_cost = input_cost + output_cost
    
    safe_print(f"\n{'='*60}")
    safe_print(f"{model_name} - Cost for {num_subcategories} Subcategories")
    safe_print(f"{'='*60}")
    safe_print(f"Input tokens:  {total_input_tokens:,} tokens ({total_input_tokens/1_000_000:.3f}M)")
    safe_print(f"Output tokens: {total_output_tokens:,} tokens ({total_output_tokens/1_000_000:.3f}M)")
    safe_print(f"\nInput cost:  ${input_cost:.4f}")
    safe_print(f"Output cost: ${output_cost:.4f}")
    safe_print(f"{'-'*60}")
    safe_print(f"TOTAL COST: ${total_cost:.4f}")
    safe_print(f"Cost per subcategory: ${total_cost/num_subcategories:.4f}")
    
    return total_cost

def main():
    num_subcategories = 100
    
    safe_print("Category Enhancement Cost Calculator")
    safe_print("="*60)
    safe_print(f"Number of subcategories: {num_subcategories}")
    safe_print(f"\nToken usage per subcategory:")
    safe_print(f"  Input:  {TOKENS_PER_SUBCATEGORY_INPUT:,} tokens")
    safe_print(f"  Output: {TOKENS_PER_SUBCATEGORY_OUTPUT:,} tokens")
    safe_print(f"\nAPI calls per subcategory: 3 (OPTIMIZED - reduced from 5)")
    safe_print("  1. Batch AI (title, description, keywords, FAQ, content)")
    safe_print("  2. Products Content Batch (Top 10 + Comparison Table + Buying Guide) - OPTIMIZED!")
    safe_print("  3. Subcategory comparison")
    safe_print("\n  OPTIMIZATION: Combined 3 separate calls into 1 batch call (40% reduction)")
    
    # Calculate Flash cost
    flash_cost = calculate_cost(
        num_subcategories,
        TOKENS_PER_SUBCATEGORY_INPUT,
        TOKENS_PER_SUBCATEGORY_OUTPUT,
        FLASH_INPUT_COST_PER_1M,
        FLASH_OUTPUT_COST_PER_1M,
        "Gemini 2.5 Flash"
    )
    
    # Calculate Pro cost
    pro_cost = calculate_cost(
        num_subcategories,
        TOKENS_PER_SUBCATEGORY_INPUT,
        TOKENS_PER_SUBCATEGORY_OUTPUT,
        PRO_INPUT_COST_PER_1M,
        PRO_OUTPUT_COST_PER_1M,
        "Gemini 2.5 Pro"
    )
    
    # Comparison
    safe_print(f"\n{'='*60}")
    safe_print("COST COMPARISON")
    safe_print(f"{'='*60}")
    safe_print(f"Gemini 2.5 Flash: ${flash_cost:.4f}")
    safe_print(f"Gemini 2.5 Pro:  ${pro_cost:.4f}")
    safe_print(f"{'-'*60}")
    savings = pro_cost - flash_cost
    savings_percent = (savings / pro_cost) * 100 if pro_cost > 0 else 0
    safe_print(f"Savings with Flash: ${savings:.4f} ({savings_percent:.1f}% cheaper)")
    safe_print(f"Flash is {pro_cost/flash_cost:.2f}x more cost-effective")
    
    # Scale to different numbers
    safe_print(f"\n{'='*60}")
    safe_print("COST SCALING BY NUMBER OF SUBCATEGORIES")
    safe_print(f"{'='*60}")
    safe_print(f"{'Subcategories':<15} {'Flash Cost':<15} {'Pro Cost':<15} {'Savings':<15}")
    safe_print(f"{'-'*60}")
    for num in [10, 50, 100, 200, 500, 1000]:
        flash = (num * TOKENS_PER_SUBCATEGORY_INPUT / 1_000_000 * FLASH_INPUT_COST_PER_1M +
                num * TOKENS_PER_SUBCATEGORY_OUTPUT / 1_000_000 * FLASH_OUTPUT_COST_PER_1M)
        pro = (num * TOKENS_PER_SUBCATEGORY_INPUT / 1_000_000 * PRO_INPUT_COST_PER_1M +
              num * TOKENS_PER_SUBCATEGORY_OUTPUT / 1_000_000 * PRO_OUTPUT_COST_PER_1M)
        savings = pro - flash
        
        safe_print(f"{num:<15} ${flash:<14.2f} ${pro:<14.2f} ${savings:<14.2f}")
    
    safe_print(f"\nRecommendation: Use Gemini 2.5 Flash for cost savings with similar quality!")

if __name__ == "__main__":
    main()

