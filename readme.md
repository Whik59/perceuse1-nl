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

python scripts/remove_publish_flags.py




python scripts/generate_sitemap.py 



git remote -v





git remote remove origin; git remote add origin git@github.com:Whik59/airfryer3-de.git; git add .; git commit -m "new template"; git push -u origin main

python scripts/pipeline.py "asciugacapelli" "it" --language italian --min-subcategories 40 --max-subcategories 60   --english-keyword "hair dryer" --min-reviews 500
