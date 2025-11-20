/**
 * Generate static JSON files for API routes
 * This allows client components to import data directly instead of fetching from API
 * Required for Cloudflare Pages static export
 */

const fs = require('fs');
const path = require('path');

const OUTPUT_DIR = path.join(process.cwd(), 'public', 'api-data');

// Ensure output directory exists
if (!fs.existsSync(OUTPUT_DIR)) {
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
}

// Generate categories.json
function generateCategoriesData() {
  try {
    const categoriesPath = path.join(process.cwd(), 'data', 'categories.json');
    if (fs.existsSync(categoriesPath)) {
      const categories = JSON.parse(fs.readFileSync(categoriesPath, 'utf8'));
      
      // Flatten categories for easier client-side access
      const flattened = [];
      categories.forEach(cat => {
        flattened.push({
          ...cat,
          level: 0,
          parentCategoryId: null
        });
        if (cat.subcategories) {
          cat.subcategories.forEach(sub => {
            flattened.push({
              ...sub,
              level: 1,
              parentCategoryId: cat.categoryId
            });
          });
        }
      });
      
      const outputPath = path.join(OUTPUT_DIR, 'categories.json');
      fs.writeFileSync(outputPath, JSON.stringify(flattened, null, 2));
      console.log('✅ Generated categories.json');
    }
  } catch (error) {
    console.error('❌ Error generating categories data:', error);
  }
}

// Generate category-by-slug mapping
function generateCategorySlugMap() {
  try {
    const categoriesPath = path.join(process.cwd(), 'data', 'categories.json');
    if (fs.existsSync(categoriesPath)) {
      const categories = JSON.parse(fs.readFileSync(categoriesPath, 'utf8'));
      
      const slugMap = {};
      
      // Process main categories and subcategories
      categories.forEach(cat => {
        if (cat.slug) {
          slugMap[cat.slug] = {
            ...cat,
            level: 0,
            parentCategoryId: null
          };
        }
        if (cat.subcategories) {
          cat.subcategories.forEach(sub => {
            if (sub.slug) {
              slugMap[sub.slug] = {
                ...sub,
                level: 1,
                parentCategoryId: cat.categoryId
              };
            }
          });
        }
      });
      
      // Also check individual category files
      const categoriesDir = path.join(process.cwd(), 'data', 'categories');
      if (fs.existsSync(categoriesDir)) {
        const files = fs.readdirSync(categoriesDir);
        files.forEach(file => {
          if (file.endsWith('.json')) {
            try {
              const filePath = path.join(categoriesDir, file);
              const categoryData = JSON.parse(fs.readFileSync(filePath, 'utf8'));
              if (categoryData.slug) {
                slugMap[categoryData.slug] = categoryData;
              }
            } catch (e) {
              // Skip invalid files
            }
          }
        });
      }
      
      const outputPath = path.join(OUTPUT_DIR, 'category-slug-map.json');
      fs.writeFileSync(outputPath, JSON.stringify(slugMap, null, 2));
      console.log('✅ Generated category-slug-map.json');
    }
  } catch (error) {
    console.error('❌ Error generating category slug map:', error);
  }
}

// Generate products list
function generateProductsList() {
  try {
    const productsDir = path.join(process.cwd(), 'data', 'products');
    if (!fs.existsSync(productsDir)) {
      console.log('⚠️  Products directory not found');
      return;
    }
    
    const products = [];
    
    // Recursively scan products directory
    function scanDirectory(dir, relativePath = '') {
      const entries = fs.readdirSync(dir, { withFileTypes: true });
      
      entries.forEach(entry => {
        const fullPath = path.join(dir, entry.name);
        const relPath = relativePath ? `${relativePath}/${entry.name}` : entry.name;
        
        if (entry.isDirectory()) {
          scanDirectory(fullPath, relPath);
        } else if (entry.isFile() && entry.name.endsWith('.json')) {
          try {
            const productData = JSON.parse(fs.readFileSync(fullPath, 'utf8'));
            // Only include essential fields to reduce file size
            products.push({
              productId: productData.productId,
              slug: productData.slug,
              name: productData.name,
              categoryIds: productData.categoryIds || [],
              imageUrl: productData.imageUrl,
              price: productData.price,
              rating: productData.rating,
              amazonReviewCount: productData.amazonReviewCount
            });
          } catch (e) {
            console.warn(`⚠️  Skipping invalid product file: ${relPath}`);
          }
        }
      });
    }
    
    scanDirectory(productsDir);
    
    const outputPath = path.join(OUTPUT_DIR, 'products-list.json');
    fs.writeFileSync(outputPath, JSON.stringify(products, null, 2));
    console.log(`✅ Generated products-list.json (${products.length} products)`);
  } catch (error) {
    console.error('❌ Error generating products list:', error);
  }
}

// Generate category content files (for category pages)
function generateCategoryContent() {
  try {
    const categoriesDir = path.join(process.cwd(), 'data', 'categories');
    const contentOutputDir = path.join(OUTPUT_DIR, 'category-content');
    
    if (!fs.existsSync(categoriesDir)) {
      console.log('⚠️  Categories directory not found');
      return;
    }
    
    // Ensure output directory exists
    if (!fs.existsSync(contentOutputDir)) {
      fs.mkdirSync(contentOutputDir, { recursive: true });
    }
    
    let fileCount = 0;
    const files = fs.readdirSync(categoriesDir);
    
    files.forEach(file => {
      if (file.endsWith('.json')) {
        try {
          const filePath = path.join(categoriesDir, file);
          const categoryData = JSON.parse(fs.readFileSync(filePath, 'utf8'));
          
          // Only generate if category has content
          if (categoryData.slug && categoryData.content) {
            // Create nested directory structure if slug has slashes
            const slugParts = categoryData.slug.split('/');
            const fileName = slugParts.pop() + '.json';
            const subDir = slugParts.length > 0 ? path.join(contentOutputDir, ...slugParts) : contentOutputDir;
            
            // Ensure subdirectory exists
            if (!fs.existsSync(subDir)) {
              fs.mkdirSync(subDir, { recursive: true });
            }
            
            // Format content as expected by CategoryPage
            const contentData = {
              content: {
                slug: categoryData.slug,
                title: categoryData.seo?.title || categoryData.categoryNameCanonical || categoryData.name || '',
                description: categoryData.description || '',
                keywords: categoryData.seo?.keywords || [],
                seoTitle: categoryData.seo?.title || categoryData.categoryNameCanonical || categoryData.name || '',
                source: categoryData.content,
                faq: categoryData.faq || [],
                top3Products: categoryData.top3Products || null,
                subcategoryComparison: categoryData.subcategoryComparison || null,
                buyingGuide: categoryData.buyingGuide || null,
                comparisonTable: categoryData.comparisonTable || null,
                internalLinks: categoryData.internalLinks || []
              }
            };
            
            const outputPath = path.join(subDir, fileName);
            fs.writeFileSync(outputPath, JSON.stringify(contentData, null, 2));
            fileCount++;
          }
        } catch (e) {
          console.warn(`⚠️  Skipping invalid category file: ${file}`, e.message);
        }
      }
    });
    
    console.log(`✅ Generated ${fileCount} category-content files`);
  } catch (error) {
    console.error('❌ Error generating category content:', error);
  }
}

// Main execution
console.log('🚀 Generating static API data files...\n');
generateCategoriesData();
generateCategorySlugMap();
generateProductsList();
generateCategoryContent();
console.log('\n✅ Static API data generation complete!');
console.log(`📁 Output directory: ${OUTPUT_DIR}`);

