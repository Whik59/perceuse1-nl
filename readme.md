# Step 1: Discover keywords for main categories
python scripts/amazon-keyword-scraper.py "sofa" --market de 

python scripts/ai-category-generator.py "airfryer" --min-subcategories 50 --max-subcategories 200 --language french





# Step 3: Scrape actual products
python scripts/amazon-product-scraper.py --country de
 python scripts\create-category-products-index.py



# Step 5: Enhance with AI

python scripts/ai-product-enhancer.py --language dutch --mode ultra-fast --workers 40



python scripts/ai_category_enhancer.py --language french --all

python scripts/generate_logo.py "canapé" "france" --english-keyword "sofa"

npx tsx scripts/schedule-publish.ts --resetSchedule true --startDate "2025-11-10T08:00:00Z" --dailyCategories 5 --dailyProducts 50 --intervalMinutes 0




python scripts/generate_sitemap.py 



git remote -v





git remote remove origin; git remote add origin git@github.com:Whik59/ecouteurs-de.git; git add .; git commit -m "new template"; git push -u origin main

python scripts/pipeline.py "kopfhoerer" "de" --language german --min-subcategories 80 --max-subcategories 150 --start-date "2025-11-08T08:00:00Z" --daily-categories 7  --english-keyword "headset" --min-reviews 500
