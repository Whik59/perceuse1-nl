# Step 1: Discover keywords for main categories
python scripts/amazon-keyword-scraper.py "sofa" --market de 

python scripts/ai-category-generator.py "airfryer" --min-subcategories 50 --max-subcategories 200 --language french





# Step 3: Scrape actual products
python scripts/amazon-product-scraper.py --country de
 python scripts\create-category-products-index.py



# Step 5: Enhance with AI

python scripts/ai-product-enhancer.py --language german --mode ultra-fast --workers 40



python scripts/ai_category_enhancer.py --language german --all

python scripts/generate_logo.py "canapé" "france" --english-keyword "sofa"




python scripts/generate_sitemap.py 



git remote -v



git remote remove origin; git remote add origin https://github.com/Whik59/perceuse-fr; git add .; git commit -m "update"; git push --force origin main

git remote remove origin; git remote add origin git@github.com:Whik59/perceuse-fr.git; git add .; git commit -m "test canapé"; git push -u origin main

python scripts/pipeline.py "perceuse" "fr" --language french --min-categories 30 --max-categories 35 --start-date "2025-11-03T08:00:00Z" --daily-categories 5 --daily-products 20 --english-keyword "drill"

