#!/usr/bin/env python3
"""
Automated Pipeline Script
Runs all scripts in the correct order with customizable parameters.
"""

import subprocess
import sys
import argparse
import os
import shutil
from pathlib import Path

# Load environment variables from .env file (if it exists)
def load_env_file():
    """Load .env file manually without requiring python-dotenv"""
    env_path = Path('.env')
    if not env_path.exists():
        # Try parent directory
        env_path = Path('..') / '.env'
    
    if env_path.exists():
        try:
            with open(env_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip().strip('"').strip("'")
                        # Only set if not already in environment
                        if key not in os.environ:
                            os.environ[key] = value
        except Exception:
            pass  # Silently fail if .env can't be read

load_env_file()

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n🚀 {description}")
    print(f"Running: {command}")
    print("-" * 50)
    
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=False)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed with exit code {e.returncode}")
        return False
    except Exception as e:
        print(f"❌ {description} failed with error: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description='Run the complete pipeline')
    parser.add_argument('keyword', help='Main keyword (e.g., "sofa", "chair", "table")')
    parser.add_argument('country', help='Country code (e.g., "de", "fr", "es")')
    parser.add_argument('--language', default='german', help='Language for AI processing (default: german)')
    parser.add_argument('--min-subcategories', type=int, default=50, help='Minimum number of total subcategories to generate (default: 50)')
    parser.add_argument('--max-subcategories', type=int, default=200, help='Maximum number of total subcategories to generate (default: 200)')
    parser.add_argument('--skip-keywords', action='store_true', help='Skip keyword scraping step')
    parser.add_argument('--skip-products', action='store_true', help='Skip product scraping step')
    parser.add_argument('--skip-product-enhancement', action='store_true', help='Skip product enhancement step')
    parser.add_argument('--skip-categories', action='store_true', help='Skip category enhancement step')
    parser.add_argument('--skip-data-clear', action='store_true', help='Skip clearing data folder at start (use when continuing after product enhancement)')
    parser.add_argument('--product-mode', default='ultra-fast', choices=['ultra-fast', 'fast', 'standard'],
                       help='Product enhancement mode (default: ultra-fast)')
    parser.add_argument('--product-workers', type=int, default=50,
                       help='Number of concurrent workers for product enhancement (default: 50)')
    # Get default from environment variable or use 800
    default_min_reviews = int(os.getenv('MIN_PRODUCT_REVIEWS', '800'))
    parser.add_argument('--min-reviews', type=int, default=default_min_reviews,
                       help=f'Minimum number of reviews required for product enhancement (default: {default_min_reviews} from env or 800)')
    
    # Publishing schedule parameters
    parser.add_argument('--start-date', type=str, help='Start date for publishing in ISO format (e.g., "2025-11-01T08:00:00Z")')
    parser.add_argument('--daily-categories', type=int, help='Number of categories to publish per day (default: 5)')
    parser.add_argument('--daily-products', type=int, help='Number of products to publish per day (default: 50)')
    parser.add_argument('--interval-minutes', type=int, default=0, help='Interval between publications in minutes. Use 0 to publish all daily items at once (default: 0 = once per day)')
    parser.add_argument('--english-keyword', type=str, help='English keyword for hero/logo generation (prevents AI misinterpretation, e.g., "sofa" instead of "canapé")')
    
    args = parser.parse_args()
    
    # Use environment variable if set, otherwise use command-line argument
    min_reviews = int(os.getenv('MIN_PRODUCT_REVIEWS', str(args.min_reviews)))
    
    # Determine market based on country
    market_map = {
        'de': 'de',
        'fr': 'fr', 
        'es': 'es',
        'it': 'it',
        'uk': 'uk',
        'us': 'us'
    }
    
    market = market_map.get(args.country.lower(), args.country.lower())
    
    print("🎯 Starting Pipeline")
    print(f"Keyword: {args.keyword}")
    print(f"Country: {args.country}")
    print(f"Market: {market}")
    print(f"Language: {args.language}")
    print("=" * 60)
    
    # Ensure we're in the project root directory
    if os.path.basename(os.getcwd()) == 'scripts':
        os.chdir('..')
        print("📁 Changed to project root directory")
    
    # Clear data folder before starting (unless skipped)
    if not args.skip_data_clear:
        data_path = 'data'
        if os.path.exists(data_path):
            print("🗑️  Clearing data folder...")
            try:
                # Remove all contents but keep the directory structure
                for item in os.listdir(data_path):
                    item_path = os.path.join(data_path, item)
                    if os.path.isdir(item_path):
                        shutil.rmtree(item_path)
                        print(f"  ✅ Removed directory: {item}/")
                    else:
                        os.remove(item_path)
                        print(f"  ✅ Removed file: {item}")
                print("✅ Data folder cleared successfully")
            except Exception as e:
                print(f"⚠️  Warning: Could not fully clear data folder: {e}")
                print("   Continuing anyway...")
        else:
            print("📁 Data folder does not exist, will be created")
    else:
        print("⏭️  Skipping data folder clearing (preserving existing data)")
    
    # Ensure data directory exists
    if not os.path.exists('data'):
        os.makedirs('data')
        print("📁 Created data directory")
    
    # Ensure products directory exists
    if not os.path.exists('data/products'):
        os.makedirs('data/products')
        print("📁 Created data/products directory")
    
    # Move data files from scripts/data/ to data/ if they exist
    scripts_data_path = 'scripts/data'
    if os.path.exists(scripts_data_path):
        import shutil
        print("📁 Moving data files from scripts/data/ to data/")
        
        # Move categories.json
        if os.path.exists(f'{scripts_data_path}/categories.json'):
            shutil.move(f'{scripts_data_path}/categories.json', 'data/categories.json')
            print("  ✅ Moved categories.json")
        
        # Move categories directory
        if os.path.exists(f'{scripts_data_path}/categories'):
            if os.path.exists('data/categories'):
                shutil.rmtree('data/categories')
            shutil.move(f'{scripts_data_path}/categories', 'data/categories')
            print("  ✅ Moved categories/ directory")
        
        # Move other data files
        for file in ['category_keywords.txt', 'keyword_structure.json', 'keywords.txt', 'subcategory_keywords.txt']:
            if os.path.exists(f'{scripts_data_path}/{file}'):
                shutil.move(f'{scripts_data_path}/{file}', f'data/{file}')
                print(f"  ✅ Moved {file}")
        
        # Move indices directory if it exists
        if os.path.exists(f'{scripts_data_path}/indices'):
            if os.path.exists('data/indices'):
                shutil.rmtree('data/indices')
            shutil.move(f'{scripts_data_path}/indices', 'data/indices')
            print("  ✅ Moved indices/ directory")
        
        # Remove empty scripts/data directory
        try:
            os.rmdir(scripts_data_path)
            print("  ✅ Removed empty scripts/data/ directory")
        except OSError:
            print("  ⚠️  scripts/data/ directory not empty, keeping it")
    
    success_count = 0
    total_steps = 0
    
    # Step 1: Keyword Discovery
    if not args.skip_keywords:
        total_steps += 1
        command = f'python scripts/amazon-keyword-scraper.py "{args.keyword}" --market {market}'
        if run_command(command, "Step 1: Keyword Discovery"):
            success_count += 1
        else:
            print("⚠️  Continuing with next step...")
    
    # Step 2: Category Generation
    if not args.skip_keywords:
        total_steps += 1
        command = f'python scripts/ai-category-generator.py "{args.keyword}" --language {args.language} --min-subcategories {args.min_subcategories} --max-subcategories {args.max_subcategories}'
        if run_command(command, "Step 2: Category Generation"):
            success_count += 1
        else:
            print("⚠️  Continuing with next step...")
    
    # Step 3: Product Scraping
    if not args.skip_products:
        total_steps += 1
        command = f'python scripts/amazon-product-scraper.py --country {args.country}'
        if run_command(command, "Step 3: Product Scraping"):
            success_count += 1
        else:
            print("⚠️  Continuing with next step...")
    
    # Step 4: Create Category-Products Index
    if not args.skip_products:
        total_steps += 1
        command = 'python scripts/create-category-products-index.py'
        if run_command(command, "Step 4: Create Category-Products Index"):
            success_count += 1
        else:
            print("⚠️  Continuing with next step...")
    
    # Step 5: AI Category Enhancement
    if not args.skip_categories:
        total_steps += 1
        command = f'python scripts/ai_category_enhancer.py --language {args.language} --all'
        if run_command(command, "Step 5: AI Category Enhancement"):
            success_count += 1
        else:
            print("⚠️  Continuing with next step...")
    
    # Step 6: AI Product Enhancement
    if not args.skip_products and not args.skip_product_enhancement:
        total_steps += 1
        command = f'python scripts/ai-product-enhancer.py --language {args.language} --mode {args.product_mode} --workers {args.product_workers} --min-reviews {min_reviews}'
        if run_command(command, "Step 6: AI Product Enhancement"):
            success_count += 1
        else:
            print("⚠️  Continuing with next step...")
    
    # Step 7: Generate Hero Images with Gemini Nano Banana
    total_steps += 1
    command_parts = [f'python scripts/generate_hero.py "{args.keyword}"']
    if args.english_keyword:
        command_parts.append(f'--english-keyword "{args.english_keyword}"')
    command = ' '.join(command_parts)
    if run_command(command, "Step 7: Generate Hero Images with Gemini Nano Banana"):
        success_count += 1
    else:
        print("⚠️  Continuing with next step...")
    
    # Step 8: Generate Logo with Gemini Nano Banana
    total_steps += 1
    command_parts = [f'python scripts/generate_logo.py "{args.keyword}" "{args.country}"']
    if args.english_keyword:
        command_parts.append(f'--english-keyword "{args.english_keyword}"')
    command = ' '.join(command_parts)
    if run_command(command, "Step 8: Generate Logo with Gemini Nano Banana"):
        success_count += 1
    else:
        print("⚠️  Continuing with next step...")
    
    # Step 9: Generate About Us Hero Image
    total_steps += 1
    command_parts = [f'python scripts/generate_about_image.py "{args.keyword}" --language {args.language}']
    if args.english_keyword:
        command_parts.append(f'--english-keyword "{args.english_keyword}"')
    command = ' '.join(command_parts)
    if run_command(command, "Step 9: Generate About Us Hero Image"):
        success_count += 1
    else:
        print("⚠️  Continuing with next step...")
    
    # Step 10: Generate Author Profile Picture
    total_steps += 1
    command = 'python scripts/generate_author_images.py'
    if run_command(command, "Step 10: Generate Author Profile Picture"):
        success_count += 1
    else:
        print("⚠️  Continuing with next step...")
    
    # Step 11: Schedule Publishing
    total_steps += 1
    command_parts = ['npx tsx scripts/schedule-publish.ts']
    
    # Add publishing schedule parameters if provided
    if args.start_date:
        command_parts.append(f'--startDate {args.start_date}')
    if args.daily_categories:
        command_parts.append(f'--dailyCategories {args.daily_categories}')
    if args.daily_products:
        command_parts.append(f'--dailyProducts {args.daily_products}')
    if args.interval_minutes:
        command_parts.append(f'--intervalMinutes {args.interval_minutes}')
    
    command = ' '.join(command_parts)
    if run_command(command, "Step 11: Schedule Publishing"):
        success_count += 1
    else:
        print("⚠️  Continuing with next step...")
    
    # Note: Sitemap is now generated dynamically by Next.js (src/app/sitemap.ts)
    # No need for static sitemap generation anymore
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 PIPELINE SUMMARY")
    print("=" * 60)
    print(f"✅ Successful steps: {success_count}/{total_steps}")
    print(f"❌ Failed steps: {total_steps - success_count}/{total_steps}")
    
    if success_count == total_steps:
        print("🎉 Pipeline completed successfully!")
        return 0
    elif success_count > 0:
        print("⚠️  Pipeline completed with some failures")
        return 1
    else:
        print("💥 Pipeline failed completely")
        return 2

if __name__ == "__main__":
    sys.exit(main())
