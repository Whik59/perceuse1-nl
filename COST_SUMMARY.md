# AI Cost Summary - Updated with Official Pricing

## Official Gemini 2.5 Flash Pricing (September 2025)

### Paid Tier
- **Input**: $0.30 per 1M tokens (text/image/video)
- **Output**: $2.50 per 1M tokens (includes reflection tokens)

### Free Tier
- **Input**: Free
- **Output**: Free (including reflection tokens)
- **Limits**: Subject to Google's free tier limitations

---

## Cost Estimates for 150 Categories

### Category Enhancer
**Per Subcategory** (Level > 0):
- Input: ~8,000 tokens
- Output: ~6,800 tokens
- **Cost per category**: ~$0.0194

**Per Main Category** (Level 0):
- Input: ~2,000 tokens
- Output: ~2,000 tokens
- **Cost per category**: ~$0.0056

**For 150 Categories (Realistic Mix: 105 sub + 45 main)**:
- **Best case**: **$2.29**
- **Worst case (with retries)**: **$3.44**

### Category Generator
**Per Keyword**:
- Input: ~8,000 tokens
- Output: ~12,000 tokens
- **Cost per keyword**: ~$0.032 - $0.065

**For 1 Keyword**:
- **Best case**: **$0.032**
- **Worst case (with retries)**: **$0.065**

---

## Total Cost for Complete Setup

### Paid Tier
**Generate 1 keyword + Enhance 150 categories**:
- **Best case**: $2.22 + $0.032 = **~$2.25**
- **Worst case**: $4.37 + $0.065 = **~$4.44**

### Free Tier
**$0.00** (if within free tier limits)

---

## Cost Breakdown

### Per Category
- **Main category**: ~$0.008 - $0.012
- **Subcategory**: ~$0.015 - $0.029

### Cost Comparison
- **Manual content creation**: $50-200 per category = $7,500-$30,000 for 150 categories
- **AI generation (paid tier)**: $2.22-$4.44 for 150 categories
- **Savings**: **99.97%** compared to manual creation

---

## What You Get

### Category Enhancer (per category)
- SEO titles and descriptions
- Keywords (8-12 per category)
- 11 FAQ questions with answers
- 500-600 word HTML content
- Top 10 products with reviews
- Comparison tables
- Buying guides (5 sections)
- Subcategory comparisons
- Internal and competitor links

### Category Generator (per keyword)
- 8 main categories organized by type
- 50-200 subcategories total (average ~125)
- SEO-optimized category names and descriptions
- Hierarchical structure ready for Amazon affiliate site
- All content in target language

---

## Recommendations

1. **Check Free Tier**: Monitor Google Cloud Console to see if you're within free tier limits
2. **Start Small**: Test with 5-10 categories first to verify actual costs
3. **Monitor Usage**: Track token usage in Google Cloud Console
4. **Batch Processing**: Scripts already optimize API calls (batch processing reduces calls significantly)
5. **Cache Results**: Re-running scripts only processes new/updated categories

---

## Testing

To verify actual costs, run a small test:

```bash
# Test Category Enhancer (3 categories)
python scripts/ai_category_enhancer.py --language french --category-ids 95,99,114

# Test Category Generator (1 keyword)
python scripts/ai-category-generator.py drone --language french --min-subcategories 50 --max-subcategories 200

# Run Cost Estimation Script
python scripts/test_ai_costs.py
```

Then check Google Cloud Console for actual token usage and costs.

---

## Notes

- All costs are estimates based on prompt analysis
- Actual costs may vary based on:
  - Product data size
  - Generated content length
  - Retry rates
  - Free tier usage
- Free tier may cover all costs if within limits
- Prices are based on official Google AI Studio pricing (September 2025)

