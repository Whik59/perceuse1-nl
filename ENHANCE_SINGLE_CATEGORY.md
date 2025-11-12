# How to Enhance a Single Category

## Overview

You can enhance a single category (or multiple specific categories) using the `ai_category_enhancer.py` script.

## Methods

### Method 1: By Category ID (Recommended)

Enhance a specific category by its ID:

```bash
python scripts/ai_category_enhancer.py --language french --category-ids "2"
```

Enhance multiple categories:

```bash
python scripts/ai_category_enhancer.py --language french --category-ids "2,4,6"
```

### Method 2: Test Mode (First Category)

Test enhancement on the first category in your list:

```bash
python scripts/ai_category_enhancer.py --language french --test
```

This will:
- Enhance the first category
- Show you the results
- Ask if you want to save it

### Method 3: Find Category ID from Slug

If you know the category slug but not the ID:

1. **Check `data/categories.json`**:
   ```bash
   # Find the category by slug
   cat data/categories.json | grep -A 5 "your-slug"
   ```

2. **Or check the category file directly**:
   ```bash
   # List all category files
   ls data/categories/
   
   # Check a specific file
   cat data/categories/2.json | grep -E "categoryId|slug"
   ```

## Examples

### Example 1: Enhance Category ID 2

```bash
python scripts/ai_category_enhancer.py --language french --category-ids "2"
```

### Example 2: Enhance Multiple Categories

```bash
python scripts/ai_category_enhancer.py --language french --category-ids "2,5,10,15"
```

### Example 3: Test Mode (Interactive)

```bash
python scripts/ai_category_enhancer.py --language french --test
```

## Finding Category Information

### Option 1: Check categories.json

```bash
# View all categories
cat data/categories.json | jq '.[] | {id: .categoryId, name: .name, slug: .slug}'
```

### Option 2: Check Individual Category Files

```bash
# List all category IDs
ls data/categories/ | sed 's/.json//'

# View a specific category
cat data/categories/2.json | jq '{id: .categoryId, name: .name, slug: .slug}'
```

### Option 3: Search by Name

```bash
# Search for a category by name
grep -r "Category Name" data/categories.json
```

## What Gets Enhanced

When you enhance a category, the script generates:

- ✅ **SEO-optimized title and description**
- ✅ **Keywords and synonyms**
- ✅ **FAQ (11 questions)**
- ✅ **Top 10 products with reviews**
- ✅ **Comparison table**
- ✅ **Buying guide**
- ✅ **Subcategory comparison** (if applicable)
- ✅ **Internal links**
- ✅ **Competitor links**

## Output Location

Enhanced categories are saved to:
```
data/categories/{categoryId}.json
```

For example, category ID 2 is saved to:
```
data/categories/2.json
```

## View Enhanced Category

After enhancement, you can view the category at:
```
http://localhost:3000/category/{slug}
```

## Full Command Reference

```bash
python scripts/ai_category_enhancer.py \
  --language french \
  --category-ids "2" \
  --market fr
```

### Available Options

- `--language` / `-l`: Output language (default: french)
  - Options: `german`, `spanish`, `french`, `italian`, `dutch`, `polish`, `swedish`, `english`, etc.
  
- `--market` / `-m`: Amazon market code (auto-detected from language)
  - Options: `fr`, `de`, `es`, `it`, `nl`, `pl`, `se`, `com`
  
- `--category-ids`: Comma-separated list of category IDs
  - Example: `"2,4,6"`
  
- `--test` / `-t`: Test mode (enhances first category interactively)
  
- `--all` / `-a`: Enhance all categories

## Troubleshooting

### Category Not Found

If you get "No categories found with IDs: X":

1. Check if the category ID exists:
   ```bash
   ls data/categories/ | grep "^X.json$"
   ```

2. Verify the category is in `categories.json`:
   ```bash
   cat data/categories.json | jq '.[] | select(.categoryId == X)'
   ```

### Enhancement Fails

1. **Check API configuration**:
   ```bash
   cat scripts/ai-config.json
   ```

2. **Check logs** for error messages

3. **Try test mode first**:
   ```bash
   python scripts/ai_category_enhancer.py --language french --test
   ```

## Quick Reference

| Command | Description |
|---------|-------------|
| `--category-ids "2"` | Enhance category ID 2 |
| `--category-ids "2,4,6"` | Enhance categories 2, 4, and 6 |
| `--test` | Test mode (first category) |
| `--all` | Enhance all categories |
| `--language french` | Set output language |

## Example Workflow

1. **Find the category you want to enhance**:
   ```bash
   cat data/categories.json | jq '.[] | select(.slug == "your-slug") | .categoryId'
   ```

2. **Enhance it**:
   ```bash
   python scripts/ai_category_enhancer.py --language french --category-ids "2"
   ```

3. **Check the result**:
   ```bash
   cat data/categories/2.json | jq '.description'
   ```

4. **View in browser**:
   ```
   http://localhost:3000/category/your-slug
   ```

