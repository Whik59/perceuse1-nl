# Step 1: Discover keywords for main categories
python scripts/amazon-keyword-scraper.py "sofa" --market de 
python scripts/ai-category-generator.py "sofa" --language german --min-categories 35 --max-categories 50




# Step 3: Scrape actual products
python scripts/amazon-product-scraper.py --country de
 python scripts\create-category-products-index.py



# Step 5: Enhance with AI

python scripts/ai-product-enhancer.py --language german --mode ultra-fast --workers 40



python scripts/ai_category_enhancer.py --language german --all




python scripts/generate_sitemap.py 



git remote -v



git remote remove origin; git remote add origin https://github.com/Whik59/perceuse2-nl; git add .; git commit -m "german template"; git push --force origin main

# Create private repo and push (PowerShell - Windows):
# 1. Get GitHub token from: https://github.com/settings/tokens
# 2. Replace YOUR_GITHUB_TOKEN below:
# $token = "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"; $repo = "canapé-fr"; Invoke-WebRequest -Uri "https://api.github.com/user/repos" -Method POST -Headers @{"Authorization"="token $token"; "Accept"="application/vnd.github.v3+json"} -Body (ConvertTo-Json @{name=$repo; private=$true}) -ContentType "application/json"; git remote remove origin; git remote add origin git@github.com:Whik59/$repo.git; git add .; git commit -m "update"; git push -u origin main

# Or simpler: Create repo manually on GitHub.com first (private), then:
git remote remove origin; git remote add origin git@github.com:Whik59/perceuse2-nl.git; git add .; git commit -m "update"; git push -u origin main

python scripts/pipeline.py "canapé" "fr" --language fr --min-categories 2 --max-categories 2 --start-date "2025-11-03T08:00:00Z" --daily-categories 5 --daily-products 20

