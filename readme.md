# Step 1: Discover keywords for main categories
python scripts/amazon-keyword-scraper.py "sofa" --market de 

python scripts/ai-category-generator.py "airfryer" --min-subcategories 50 --max-subcategories 200 --language french





# Step 3: Scrape actual products
python scripts/amazon-product-scraper.py --country de
 python scripts\create-category-products-index.py



# Step 5: Enhance with AI

python scripts/ai-product-enhancer.py --language dutch --mode ultra-fast --workers 40



python scripts/ai_category_enhancer.py --language german --all

python scripts/generate_logo.py "canapé" "france" --english-keyword "sofa"

python scripts/remove_publish_flags.py




python scripts/generate_sitemap.py 



git remote -v





git remote remove origin; git remote add origin git@github.com:Whik59/espressomaschine-de.git; git add .; git commit -m "cloudflare template changes folder"; git push -u origin main

python scripts/pipeline.py "espressomaschine" "de" --language german --min-subcategories 70 --max-subcategories 90   --english-keyword "expresso machines" --min-reviews 800


python urlsitemap.py "https://produkttests-espressomachine.de/sitemap.xml"





