# API Cost Analysis & Optimization Guide

## Current API Usage (200 Subcategories)

### Category Generator
- **Model**: `gemini-2.5-pro` (expensive)
- **Calls**: 1 call total ✅ (already optimized)
- **Cost**: ~$0.50 - $2.00 per generation (depends on prompt size)

### Category Enhancer (PER SUBCATEGORY)
- **Model**: `gemini-2.5-flash-preview-09-2025
` (cheaper)
- **Current calls per subcategory**:
  1. `enhance_category_description()` - 1 call
  2. `generate_category_content()` - 1 call
  3. `enhance_category_title()` - 1 call
  4. `enhance_category_keywords()` - 1 call
  5. `generate_category_faq()` - 1 call (up to 3 retries)
  6. `generate_comparison_table()` - 1 call (up to 3 retries)
  7. `generate_buying_guide()` - 1 call (up to 3 retries)

**Total per subcategory**: ~7 calls (up to 13 with retries)

### Current Cost Estimate (200 Subcategories)

**Category Generator**: 
- 1 call × $0.50-2.00 = **$0.50 - $2.00**

**Category Enhancer**:
- 200 subcategories × 7 calls = **1,400 calls minimum**
- With retries: up to **2,600 calls**
- Cost per call (Flash): ~$0.0001 - $0.0005 per call
- **Total: $0.14 - $1.30** (minimum) to **$0.26 - $1.30** (with retries)

**TOTAL ESTIMATED COST**: **$0.64 - $3.30** for 200 subcategories

## Optimization Strategy

### 1. Batch Multiple Operations (SAVES 60-70%)
Combine title, description, keywords, FAQ, and content into ONE call:
- **Before**: 5 separate calls
- **After**: 1 batch call
- **Savings**: 4 calls per subcategory = 800 calls saved for 200 subcategories

### 2. Reduce Retries (SAVES 20-30%)
Better prompts = fewer retries needed:
- **Before**: Up to 3 retries per call
- **After**: Better prompts = 1 retry max
- **Savings**: ~400-600 calls saved

### 3. Use Cheaper Model for Simple Tasks
- Keep Flash for most operations ✅ (already done)
- Consider using Flash for category generation too (if quality is acceptable)

### Optimized Cost Estimate (200 Subcategories)

**Category Generator**: 
- 1 call = **$0.50 - $2.00**

**Category Enhancer (Optimized)**:
- 200 subcategories × 3 calls = **600 calls** (instead of 1,400)
- Cost: **$0.06 - $0.30**

**TOTAL OPTIMIZED COST**: **$0.56 - $2.30** (saves ~$0.50-1.00)

## Implementation Plan

1. ✅ Use batch AI calls for SEO content (title, description, keywords, FAQ, content)
2. ✅ Combine comparison table + buying guide into one call (optional)
3. ✅ Improve prompts to reduce retries
4. ✅ Cache results to avoid re-generation

