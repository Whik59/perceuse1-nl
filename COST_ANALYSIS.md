# AI Category Enhancer - Cost Analysis for 150 Products

## Overview
This document analyzes the cost of running `ai_category_enhancer.py` for 150 categories/products using Google Gemini 2.5 Flash API.

## API Calls Per Category

### For Subcategories (Level > 0) - Main Cost
Each subcategory makes **3 API calls**:

1. **`enhance_category_batch_ai`** (1 call)
   - Generates: title, description, keywords, FAQ (11 questions), content (500-600 words HTML)
   - Input tokens: ~2,000 tokens (prompt + category context)
   - Output tokens: ~2,000 tokens (JSON with all content)
   - Retries: Up to 2 attempts (worst case: 2 calls)

2. **`generate_products_content_batch`** (1 call)
   - Generates: Top 10 products review + Comparison Table + Buying Guide
   - Input tokens: ~5,000 tokens (prompt + 10 products data with specs)
   - Output tokens: ~4,000 tokens (large JSON with reviews, table, guide)
   - Retries: Up to 2 attempts (worst case: 2 calls)

3. **`generate_subcategory_comparison`** (1 call, optional)
   - Generates: Comparison between sibling subcategories (e.g., "Ninja vs Moulinex")
   - Input tokens: ~1,000 tokens (prompt + category names)
   - Output tokens: ~800 tokens (JSON comparison)
   - Retries: Up to 2 attempts (worst case: 2 calls)
   - Note: Only generated if sibling subcategories exist

### For Main Categories (Level 0) - Lower Cost
Each main category makes **1 API call**:
- Only `enhance_category_batch_ai` (no product content, no comparison)

## Token Usage Estimation

### Per Subcategory (Best Case - No Retries)
- **Input tokens**: 2,000 + 5,000 + 1,000 = **8,000 tokens**
- **Output tokens**: 2,000 + 4,000 + 800 = **6,800 tokens**
- **Total**: 14,800 tokens per category

### Per Subcategory (Worst Case - With Retries)
- Assumes 50% retry rate (1.5x multiplier)
- **Input tokens**: 8,000 × 1.5 = **12,000 tokens**
- **Output tokens**: 6,800 × 1.5 = **10,200 tokens**
- **Total**: 22,200 tokens per category

### Per Main Category (Level 0)
- **Input tokens**: ~2,000 tokens
- **Output tokens**: ~2,000 tokens
- **Total**: 4,000 tokens per category

## Scenario Analysis for 150 Categories

### Scenario 1: All 150 are Subcategories (Worst Case)
- **Best case (no retries)**:
  - Input: 150 × 8,000 = 1,200,000 tokens
  - Output: 150 × 6,800 = 1,020,000 tokens
  - **Total: 2,220,000 tokens**

- **Worst case (with retries)**:
  - Input: 150 × 12,000 = 1,800,000 tokens
  - Output: 150 × 10,200 = 1,530,000 tokens
  - **Total: 3,330,000 tokens**

### Scenario 2: Mixed (100 subcategories + 50 main categories)
- **Subcategories (100)**:
  - Input: 100 × 8,000 = 800,000 tokens
  - Output: 100 × 6,800 = 680,000 tokens
- **Main categories (50)**:
  - Input: 50 × 2,000 = 100,000 tokens
  - Output: 50 × 2,000 = 100,000 tokens
- **Total (best case)**: 1,680,000 tokens
- **Total (worst case with retries)**: 2,520,000 tokens

### Scenario 3: Realistic (Assuming 30% are main categories)
- **Subcategories (105)**:
  - Input: 105 × 8,000 = 840,000 tokens
  - Output: 105 × 6,800 = 714,000 tokens
- **Main categories (45)**:
  - Input: 45 × 2,000 = 90,000 tokens
  - Output: 45 × 2,000 = 90,000 tokens
- **Total (best case)**: 1,734,000 tokens
- **Total (worst case with retries)**: 2,601,000 tokens

## Google Gemini 2.5 Flash Pricing (Official)

**Source**: Google AI Studio - Gemini 2.5 Flash Preview (September 2025)

### Paid Tier Pricing (per million tokens in USD)
- **Input**: $0.30 (text/image/video), $1.00 (audio)
- **Output** (reflection tokens included): **$2.50**
- **Context Caching**: $0.03 (text/image/video), $0.10 (audio)
- **Storage**: $1 per 1,000,000 tokens per hour
- **Google Search Grounding**: Free up to 500 RPD (shared with Flash-Lite), then $35 / 1,000 anchored queries

### Free Tier
- **Input**: Free
- **Output**: Free (including reflection tokens)
- **Limits**: Subject to Google's free tier limitations

### Cost Calculation Formula
```
Total Cost = (Input Tokens / 1,000,000 × $0.30) + (Output Tokens / 1,000,000 × $2.50)
```

**Note**: These calculations use the paid tier pricing. If you're within free tier limits, costs may be $0.

## Cost Estimates for 150 Categories

### Scenario 1: All Subcategories
- **Best case**: 
  - Input cost: 1.2M × $0.30 / 1M = **$0.36**
  - Output cost: 1.02M × $2.50 / 1M = **$2.55**
  - **Total: ~$2.91**

- **Worst case (with retries)**:
  - Input cost: 1.8M × $0.30 / 1M = **$0.54**
  - Output cost: 1.53M × $2.50 / 1M = **$3.83**
  - **Total: ~$4.37**

### Scenario 2: Mixed (100 sub + 50 main)
- **Best case**:
  - Input cost: 0.9M × $0.30 / 1M = **$0.27**
  - Output cost: 0.78M × $2.50 / 1M = **$1.95**
  - **Total: ~$2.22**

- **Worst case (with retries)**:
  - Input cost: 1.35M × $0.30 / 1M = **$0.405**
  - Output cost: 1.17M × $2.50 / 1M = **$2.93**
  - **Total: ~$3.34**

### Scenario 3: Realistic (105 sub + 45 main)
- **Best case**:
  - Input cost: 0.93M × $0.30 / 1M = **$0.279**
  - Output cost: 0.804M × $2.50 / 1M = **$2.01**
  - **Total: ~$2.29**

- **Worst case (with retries)**:
  - Input cost: 1.395M × $0.30 / 1M = **$0.419**
  - Output cost: 1.206M × $2.50 / 1M = **$3.02**
  - **Total: ~$3.44**

## Summary

### Expected Cost Range for 150 Categories
- **Minimum (all main categories)**: ~$1.20
- **Realistic (mixed)**: **$2.22 - $3.44**
- **Maximum (all subcategories with retries)**: ~$4.37

### Cost Per Category
- **Main category**: ~$0.008 - $0.012
- **Subcategory**: ~$0.015 - $0.029

## Cost Optimization Strategies

1. **Batch Processing**: The script already uses batch AI calls to combine multiple operations (e.g., Top 10 + Comparison + Buying Guide in one call), reducing API calls from 5+ to 3.

2. **Retry Logic**: Currently set to 2 attempts max. Consider reducing to 1 retry for non-critical content to save costs.

3. **Skip Optional Content**: 
   - Skip `generate_subcategory_comparison` if not needed (saves ~1,800 tokens per category)
   - This would reduce cost by ~12-15%

4. **Cache Results**: The script saves results to JSON files. Re-running will only process new/updated categories.

5. **Rate Limiting**: The script includes `time.sleep(0.5)` delays. These don't affect cost but help avoid rate limits.

## Additional Considerations

1. **Free Tier**: Google Gemini may offer a free tier (e.g., 15 requests per minute, 1,500 requests per day). Check current limits.

2. **Rate Limits**: Be aware of API rate limits that may require additional delays.

3. **Error Handling**: Failed API calls that require retries will increase costs.

4. **Token Counting**: Actual token usage may vary based on:
   - Product data size (number of products, description length)
   - Category name length
   - Generated content length (AI may generate more/less than expected)

## Recommendation

**Estimated cost for 150 categories: $2.22 - $4.37** (paid tier)

**Free Tier**: If you're within Google's free tier limits, costs may be $0. Check your usage in Google Cloud Console.

This is still very cost-effective for the comprehensive SEO content generated:
- SEO titles and descriptions
- Keywords
- 11 FAQ questions per category
- 500-600 word HTML content
- Top 10 products with reviews
- Comparison tables
- Buying guides
- Subcategory comparisons
- Internal and competitor links

The cost per category is approximately **$0.015 - $0.029**, making this an extremely cost-effective solution for generating high-quality SEO content at scale.

**Cost Comparison**:
- Manual content creation: $50-200 per category = $7,500-$30,000 for 150 categories
- AI generation: $2.22-$4.37 for 150 categories
- **Savings: 99.97% compared to manual creation**

## Verification Steps

To get more accurate costs:
1. Run the enhancer on a small sample (e.g., 5 categories)
2. Monitor actual token usage in Google Cloud Console
3. Calculate average tokens per category
4. Extrapolate to 150 categories

## AI Category Generator - Cost Analysis

### Overview
The `ai-category-generator.py` script generates category hierarchies (main categories + subcategories) from a single keyword using Google Gemini 2.5 Flash API.

### API Calls Per Keyword
Each keyword makes **1 API call**:
- **`generate_categories`** (1 call)
  - Generates: 8 main categories with 50-200 subcategories total
  - Input tokens: ~8,000 tokens (very large prompt with keywords, examples, instructions)
  - Output tokens: ~12,000 tokens (large JSON with 8 categories and ~125 subcategories average)
  - Retries: Up to 3 attempts (worst case: 3 calls)

### Token Usage Estimation

#### Per Keyword (Best Case - No Retries)
- **Input tokens**: ~8,000 tokens
- **Output tokens**: ~12,000 tokens
- **Total**: 20,000 tokens per keyword

#### Per Keyword (Worst Case - With Retries)
- Assumes retry on first attempt (2x multiplier)
- **Input tokens**: 8,000 × 2 = **16,000 tokens**
- **Output tokens**: 12,000 × 2 = **24,000 tokens**
- **Total**: 40,000 tokens per keyword

### Cost Estimates for Category Generator

#### Single Keyword Generation
- **Best case**:
  - Input cost: 8,000 × $0.30 / 1,000,000 = **$0.0024**
  - Output cost: 12,000 × $2.50 / 1,000,000 = **$0.03**
  - **Total: ~$0.0324**

- **Worst case (with retries)**:
  - Input cost: 16,000 × $0.30 / 1,000,000 = **$0.0048**
  - Output cost: 24,000 × $2.50 / 1,000,000 = **$0.06**
  - **Total: ~$0.0648**

### Cost Per Keyword
- **Best case**: ~$0.032
- **Worst case**: ~$0.065

### What You Get Per Keyword
For ~$0.032 - $0.065, you get:
- 8 main categories organized by type (Price, Color, Functionality, Brand, Capacity, Material, Usage, Style)
- 50-200 subcategories total (average ~125)
- SEO-optimized category names and descriptions
- Hierarchical structure ready for Amazon affiliate site
- All content in target language (French, German, Spanish, etc.)

## Combined Cost Analysis

### Total Cost for Complete Setup
If you generate categories for 1 keyword and enhance 150 categories:

**Category Generator (1 keyword)**:
- Best case: $0.032
- Worst case: $0.065

**Category Enhancer (150 categories)**:
- Best case: $2.22
- Worst case: $4.37

**TOTAL COST (Paid Tier)**:
- **Best case**: $2.22 + $0.032 = **~$2.25**
- **Worst case**: $4.37 + $0.065 = **~$4.44**

**TOTAL COST (Free Tier)**:
- **$0.00** (if within free tier limits)

### Cost Breakdown
- Category generation: ~1.4% of total cost
- Category enhancement: ~98.6% of total cost

## Important Notes

### Free Tier Considerations
- Google Gemini 2.5 Flash offers a **free tier** with free input and output
- Free tier has usage limits (check Google Cloud Console for current limits)
- If you're within free tier limits, **all costs may be $0**
- Monitor your usage in Google Cloud Console to track remaining free tier quota

### Pricing Notes
- Prices are based on official Google AI Studio pricing for Gemini 2.5 Flash Preview (September 2025)
- Token counts are estimates based on prompt sizes and expected output
- Real-world usage may differ due to:
  - Variable product data sizes
  - AI-generated content length variations
  - Retry rates
  - Optional content generation (subcategory comparisons)
  - Number of subcategories generated (50-200 range)
  - Reflection tokens (included in output pricing)

### Cost Optimization Tips
1. **Use Free Tier**: If possible, stay within free tier limits to avoid costs
2. **Monitor Usage**: Check Google Cloud Console regularly to track token usage
3. **Batch Processing**: The scripts already use batch calls to minimize API requests
4. **Cache Results**: Re-running scripts only processes new/updated categories
5. **Skip Optional Content**: Consider skipping subcategory comparisons if not needed (saves ~12-15%)

## Testing Instructions

To verify actual costs:

1. **Test Category Enhancer**:
   ```bash
   python scripts/ai_category_enhancer.py --language french --category-ids 95,99,114
   ```
   Then check Google Cloud Console for actual token usage.

2. **Test Category Generator**:
   ```bash
   python scripts/ai-category-generator.py drone --language french --min-subcategories 50 --max-subcategories 200
   ```
   Then check Google Cloud Console for actual token usage.

3. **Run Cost Test Script**:
   ```bash
   python scripts/test_ai_costs.py
   ```
   This will provide estimates based on prompt analysis (no actual API calls).

