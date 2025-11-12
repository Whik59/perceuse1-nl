# Minimum Reviews Configuration

## Overview

The minimum review count threshold is now configurable via environment variable instead of being hardcoded. This allows you to match the `--min-reviews` parameter used in the pipeline script.

**Both Next.js and Python scripts now read from the same `.env` file!**

## Configuration

### Step 1: Create `.env` file

Create a `.env` file in the project root with:

```bash
MIN_PRODUCT_REVIEWS=300
```

### Step 2: Both scripts will use it automatically

- **Next.js app**: Reads from `MIN_PRODUCT_REVIEWS` environment variable (via `.env.local` or `.env`)
- **Python scripts**: Automatically load `.env` file and use `MIN_PRODUCT_REVIEWS`

### Alternative: Environment Variable

You can also set it as an environment variable:

```bash
# For example, if you run pipeline with --min-reviews 300
export MIN_PRODUCT_REVIEWS=300
```

Or in your `.env.local` file (for Next.js):
```
MIN_PRODUCT_REVIEWS=300
```

### Default Value

If not set, the default is **800** reviews (backward compatible).

### Priority Order

1. Environment variable (if already set)
2. `.env` file in project root
3. Command-line argument `--min-reviews`
4. Default: 800

## Usage

### Recommended: Use `.env` file

1. **Create `.env` file** in project root:
   ```bash
   MIN_PRODUCT_REVIEWS=300
   ```

2. **Run pipeline** (it will automatically use the value from `.env`):
   ```bash
   python scripts/pipeline.py "drone" "fr" \
     --language french \
     --min-subcategories 80 \
     --max-subcategories 150 \
     --start-date "2025-11-03T08:00:00Z" \
     --daily-categories 7 \
     --english-keyword "drone"
   ```
   
   **Note:** You can still override with `--min-reviews` if needed, but the `.env` value will be used as default.

3. **Next.js will also use the same value** from `.env` or `.env.local`

### Alternative: Command-line override

You can still override via command-line:

```bash
python scripts/pipeline.py "drone" "fr" \
  --language french \
  --min-reviews 300
```

But if `MIN_PRODUCT_REVIEWS` is set in `.env`, that will be the default.

### Files Updated

The following files now use `siteConfig.products.minReviews` instead of hardcoded 800:

- `lib/config.ts` - Configuration source
- `src/app/product/[slug]/page-server.tsx` - Server-side product page
- `src/app/product/[slug]/page.tsx` - Client-side product page
- `src/app/api/products/[slug]/route.ts` - Product API endpoint
- `src/app/api/products/by-category/[categoryId]/route.ts` - Category products API

## Verification

To verify your product is accessible:

1. Check that the product has more reviews than your `MIN_PRODUCT_REVIEWS` value
2. Ensure the product has `reviewAnalysis` (was enhanced by AI)
3. Visit: `/product/{product-slug}`

## Example

If you enhanced a product with 764 reviews using `--min-reviews 300`:

1. Set `MIN_PRODUCT_REVIEWS=300` in your environment
2. Restart your Next.js server
3. The product should now be accessible at `/product/einhell-accu-afvoerontstopper-te-da-18-760-solo-test-beoorde`

## Notes

- **Both Python and Next.js scripts now read from `.env` file automatically**
- The Python scripts (`ai-product-enhancer.py` and `pipeline.py`) automatically load `.env` file
- The Next.js app reads from `MIN_PRODUCT_REVIEWS` environment variable (via `.env.local` or `.env`)
- Command-line `--min-reviews` can still override the `.env` value
- **Single source of truth**: Create `.env` file once, both systems use it!

