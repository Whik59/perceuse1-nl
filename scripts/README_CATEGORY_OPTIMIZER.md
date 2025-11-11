# AI Category Optimizer

## Overview

The `ai-category-optimizer.py` script automatically analyzes and optimizes your `categories.json` file to improve SEO performance. It uses Gemini 2.5 Flash to identify issues like:

- **Cannibalization**: Duplicate or semantically similar categories
- **Low-value categories**: Categories with low search volume
- **Invalid categories**: Categories that don't make sense (e.g., invalid brands)
- **Merge opportunities**: Categories that should be merged

## Features

✅ **Automatic Analysis**: AI-powered analysis of category structure  
✅ **Cannibalization Detection**: Identifies duplicate/similar categories  
✅ **SEO Value Assessment**: Categorizes by search volume and commercial intent  
✅ **Invalid Brand Detection**: Removes brands that don't exist  
✅ **Smart Merging**: Merges similar categories intelligently  
✅ **Backup Creation**: Creates automatic backups before making changes  
✅ **Dry Run Mode**: Test changes without applying them  
✅ **Detailed Reports**: Comprehensive analysis reports  

## Usage

### Basic Usage

```bash
# Optimize categories for drones in French
python scripts/ai-category-optimizer.py --product-type "drone" --language french

# Dry run (preview changes without applying)
python scripts/ai-category-optimizer.py --product-type "drone" --language french --dry-run

# Apply changes (default behavior)
python scripts/ai-category-optimizer.py --product-type "drone" --language french --no-dry-run
```

### Advanced Usage

```bash
# Custom input/output files
python scripts/ai-category-optimizer.py --product-type "drone" --language french --input "data/categories.json" --output "data/categories_optimized.json"

# Different product types
python scripts/ai-category-optimizer.py --product-type "airfryer" --language french
python scripts/ai-category-optimizer.py --product-type "aspirateur" --language french
```

### Manual Execution

The optimizer is designed to be run manually after category generation. It is **NOT** integrated into the pipeline:

```bash
# Step 1: Generate categories using pipeline
python scripts/pipeline.py "drone" fr --language french

# Step 2: Optimize categories manually (optional but recommended)
python scripts/ai-category-optimizer.py --product-type "drone" --language french --no-dry-run
```

## What It Does

### 1. Analysis Phase

The script analyzes your category structure and identifies:

- **Cannibalization Issues**: Categories that compete with each other
  - Example: "Drone Grand" vs "Drone Grande Taille"
  - Example: "Drone Pas Cher" vs "Drone Économique"

- **Low-Value Categories**: Categories with low search volume
  - Example: "Drone en Plastique" (people don't search by material)
  - Example: "Drone pour Adolescent" (too niche)

- **Invalid Categories**: Categories that don't make sense
  - Example: "Drone Hoover" (Hoover doesn't make drones)
  - Example: "Drone Samsung" (Samsung doesn't make drones in France)

- **Merge Opportunities**: Categories that should be merged
  - Example: Merge "Drone Pas Cher" and "Drone Économique"

### 2. Optimization Phase

The script applies optimizations:

- **Removes** invalid categories
- **Merges** duplicate categories
- **Removes** low-value categories
- **Keeps** high-value categories
- **Optimizes** category structure

### 3. Output

The script generates:

- **Optimized `categories.json`**: Updated category structure
- **Backup file**: Original file backed up with timestamp
- **Analysis report**: Detailed JSON report of all changes
- **Console report**: Human-readable summary

## Output Files

### Backup File
```
data/categories_backup_20250103_143022.json
```

### Analysis Report
```
data/category_analysis_20250103_143022.json
```

### Optimized Categories
```
data/categories.json (overwritten)
```

## Example Output

```
[START] AI Category Optimizer
================================================================================
Product Type: drone
Language: french
Categories File: data/categories.json
Dry Run: False
================================================================================

[OK] Loaded 8 main categories
[BACKUP] Categories backed up to: data/categories_backup_20250103_143022.json

[STEP 1] Analyzing category structure...
[ANALYSIS] Analyzing category structure for 'drone'...
[ANALYSIS] Total: 8 main categories, 62 subcategories

[STEP 2] Generating optimized categories...
[GENERATION] Generating optimized category structure...
[GENERATION] Generated 8 optimized main categories

================================================================================
CATEGORY OPTIMIZATION REPORT
================================================================================

📊 STATISTICS:
   Main categories: 8 → 8
   Subcategories: 62 → 55
   Reduction: 7 subcategories (11.3%)

⚠️  CANNIBALIZATION ISSUES FOUND: 3
   - Drone Pas Cher vs Drone Économique
     → Keep 'Drone Pas Cher', remove 'Drone Économique'
   - Drone Haut de Gamme vs Drone Premium
     → Keep 'Drone Premium', remove 'Drone Haut de Gamme'
   - Drone Grand vs Drone Grande Taille
     → Keep 'Drone Grande Taille', remove 'Drone Grand'

❌ INVALID CATEGORIES: 2
   - Hoover - Hoover doesn't make drones - invalid brand
   - Samsung - Samsung doesn't make drones in France - invalid brand

📉 LOW VALUE CATEGORIES: 2
   - Drone pour Adolescent (LOW) - Very low search volume, too niche
   - Drone pour Adulte (LOW) - Too generic, low search volume

🔀 MERGE RECOMMENDATIONS: 2
   - Merge Drone Économique into Drone Pas Cher
   - Merge Drone Haut de Gamme, Drone Luxe into Drone Premium

[STEP 3] Saving optimized categories...
[SAVE] Optimized categories saved to: data/categories.json
[SUCCESS] Categories optimized and saved!
[INFO] Backup available at: data/categories_backup_20250103_143022.json

🎉 Optimization complete!
```

## Command-Line Arguments

| Argument | Short | Description | Default |
|----------|-------|-------------|---------|
| `--product-type` | `-p` | Product type (e.g., drone, airfryer) | `drone` |
| `--language` | `-l` | Language (french, german, spanish, etc.) | `french` |
| `--dry-run` | | Preview changes without applying | `False` |
| `--no-dry-run` | | Apply changes (default) | `True` |
| `--input` | `-i` | Input categories file | `data/categories.json` |
| `--output` | `-o` | Output categories file | Overwrites input |

## Supported Languages

- French (`french`)
- German (`german`)
- Spanish (`spanish`)
- Italian (`italian`)
- Dutch (`dutch`)
- Polish (`polish`)
- Swedish (`swedish`)
- English (`english`)

## Best Practices

1. **Always use dry-run first**: Test changes before applying
   ```bash
   python scripts/ai-category-optimizer.py --product-type "drone" --dry-run
   ```

2. **Review the analysis report**: Check `data/category_analysis_*.json` for details

3. **Backup is automatic**: Original file is backed up before changes

4. **Run after category generation**: Optimize after generating new categories

5. **Regular optimization**: Re-run optimizer after major category changes

## Troubleshooting

### Issue: "Categories file not found"
**Solution**: Ensure you're running from the project root directory, or specify the full path with `--input`

### Issue: "AI request failed"
**Solution**: Check your API key and internet connection. The script will retry automatically.

### Issue: "Failed to parse JSON"
**Solution**: The script has multiple fallback strategies. If it fails, check the console output for details.

### Issue: "No changes applied"
**Solution**: This might mean your categories are already optimized, or the analysis found no issues.

## Workflow Recommendation

The optimizer should be run manually after category generation:

```bash
# 1. Generate categories using pipeline
python scripts/pipeline.py "drone" fr --language french

# 2. Review generated categories (optional)
# Check data/categories.json

# 3. Optimize categories manually
python scripts/ai-category-optimizer.py --product-type "drone" --language french --no-dry-run

# 4. Review optimization results
# Check data/category_analysis_*.json for detailed report
```

## Cost Estimation

The optimizer uses Gemini 2.5 Flash API:
- **Analysis phase**: ~1 API call (analyze structure)
- **Optimization phase**: ~1 API call (generate optimized structure)
- **Total**: ~2 API calls per run
- **Estimated cost**: ~$0.001-0.002 per run (very affordable)

## Examples

### Example 1: Optimize Drone Categories
```bash
python scripts/ai-category-optimizer.py --product-type "drone" --language french --no-dry-run
```

### Example 2: Preview Changes for Airfryer
```bash
python scripts/ai-category-optimizer.py --product-type "airfryer" --language french --dry-run
```

### Example 3: Optimize with Custom Files
```bash
python scripts/ai-category-optimizer.py --product-type "drone" --input "data/categories.json" --output "data/categories_optimized.json" --no-dry-run
```

## Notes

- The optimizer creates automatic backups before making changes
- Dry-run mode allows you to preview changes without applying them
- The script handles multiple JSON parsing strategies for robustness
- Analysis reports are saved for review
- The optimizer works with any product type (drone, airfryer, etc.)
