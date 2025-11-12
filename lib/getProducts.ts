import fs from 'fs';
import path from 'path';
import { Product } from './types';
import { memoryCache, CACHE_KEYS } from './cache';
import { parseEuropeanPrice } from './utils';
import { siteConfig } from './config';

const productsDirectory = path.join(process.cwd(), 'data/products');

// Helper to check if an item is published
const isPublished = (item: { publish?: boolean; publishAt?: string }): boolean => {
  // If explicitly set to false, check if publishAt makes it published
  if (item.publish === false && item.publishAt) {
    // If publishAt is set and is in the future, it's not published yet
    return new Date(item.publishAt) <= new Date();
  }
  
  // If explicitly set to false and no publishAt, it's unpublished
  if (item.publish === false) return false;
  
  // If publishAt is set and is in the future, it's not published yet
  if (item.publishAt && new Date(item.publishAt) > new Date()) {
    return false;
  }
  
  // If publish is explicitly true, or if it's undefined/null (backward compatibility), it's published
  return true;
};

// Cache products list for 10 minutes (reduces CPU significantly)
export const getProducts = (includeUnpublished = false): Product[] => {
  // Check cache first
  const cached = memoryCache.get<Product[]>(CACHE_KEYS.PRODUCTS_LIST);
  if (cached) {
    // Filter cached results if not including unpublished
    if (includeUnpublished) {
      return cached;
    }
    return cached.filter(isPublished);
  }

  try {
    // Check if products directory exists
    if (!fs.existsSync(productsDirectory)) {
      console.log(`Products directory not found at ${productsDirectory}`);
      return [];
    }

    // Recursively read all JSON files from products directory and subdirectories
    const products: Product[] = [];
    
    function readProductsRecursively(dir: string): void {
      const entries = fs.readdirSync(dir, { withFileTypes: true });
      
      for (const entry of entries) {
        const fullPath = path.join(dir, entry.name);
        
        if (entry.isDirectory()) {
          // Recursively read subdirectories
          readProductsRecursively(fullPath);
        } else if (entry.isFile() && entry.name.endsWith('.json')) {
          try {
            const fileContents = fs.readFileSync(fullPath, 'utf8');
            const productData = JSON.parse(fileContents);

            // Filter: Only include products with more than minReviews reviews (same as AI enhancer)
            const reviewCount = parseInt(String(productData.amazonReviewCount || productData.reviews?.totalReviews || 0));
            if (reviewCount <= siteConfig.products.minReviews) {
              continue; // Skip products with ≤ minReviews reviews
            }
            
            // Filter: Only include products with reviewAnalysis (AI-generated reviews)
            if (!productData.reviewAnalysis) {
              continue; // Skip products without AI-generated review analysis
            }

            // Add publish status from the data file
            const transformedProduct = transformProductData(productData, productData.slug || entry.name.replace('.json', ''));
            if (transformedProduct) {
              transformedProduct.publish = productData.publish;
              transformedProduct.publishAt = productData.publishAt;
              products.push(transformedProduct);
            }
          } catch (error) {
            console.error(`Error reading product file ${fullPath}:`, error);
          }
        }
      }
    }
    
    readProductsRecursively(productsDirectory);

    // Cache the result for 10 minutes
    memoryCache.set(CACHE_KEYS.PRODUCTS_LIST, products, 10 * 60 * 1000);

    if (includeUnpublished) {
      return products;
    }
    return products.filter(isPublished);
  } catch (error) {
    console.error('Error loading products:', error);
    return [];
  }
};

export const getProductBySlug = (slug: string, includeUnpublished = false, includeLowReviewProducts = false): Product | null => {
  // Check cache first
  const cacheKey = CACHE_KEYS.PRODUCTS_BY_SLUG(slug);
  const cached = memoryCache.get<Product>(cacheKey);
  if (cached) {
    // Check publish status if not including unpublished
    if (!includeUnpublished && !isPublished(cached)) {
      return null;
    }
    return cached;
  }

  try {
    // Optimized: Try to load from index first, fallback to scan
    // This reduces CPU by avoiding full directory scans
    const indexPath = path.join(process.cwd(), 'data', 'indices', 'product-slug-index.json');
    
    if (fs.existsSync(indexPath)) {
      try {
        const index = JSON.parse(fs.readFileSync(indexPath, 'utf-8'));
        const fileName = index[slug];
        
        if (fileName) {
          const filePath = path.join(productsDirectory, fileName);
          if (fs.existsSync(filePath)) {
            const fileContents = fs.readFileSync(filePath, 'utf8');
            const productData = JSON.parse(fileContents);
            
            // Filter: Only return products with more than minReviews reviews (same as AI enhancer)
            // This filter applies regardless of includeUnpublished status
            const reviewCount = parseInt(String(productData.amazonReviewCount || productData.reviews?.totalReviews || 0));
            if (!includeLowReviewProducts && reviewCount <= siteConfig.products.minReviews) {
              return null; // Skip products with ≤ minReviews reviews (only allow if explicitly requested)
            }
            
            // Filter: Only return products with reviewAnalysis (AI-generated reviews)
            if (!includeLowReviewProducts && !productData.reviewAnalysis) {
              return null; // Skip products without AI-generated review analysis
            }
            
            // Transform and cache
            const product = transformProductData(productData, slug);
            if (product) {
              product.publish = productData.publish;
              product.publishAt = productData.publishAt;
              
              // Check publish status
              if (!includeUnpublished && !isPublished(product)) {
                return null;
              }
              
              memoryCache.set(cacheKey, product, 10 * 60 * 1000);
              return product;
            }
          }
        }
      } catch (indexError) {
        // Fall through to full scan if index fails
        console.warn('Index lookup failed, falling back to scan:', indexError);
      }
    }

    // Fallback: Full directory scan (slower, but works if no index) - recursively search subdirectories
    if (!fs.existsSync(productsDirectory)) {
      console.log(`Products directory not found at ${productsDirectory}`);
      return null;
    }

    function searchProductRecursively(dir: string): Product | null {
      const entries = fs.readdirSync(dir, { withFileTypes: true });
      
      for (const entry of entries) {
        const fullPath = path.join(dir, entry.name);
        
        if (entry.isDirectory()) {
          // Recursively search subdirectories
          const found = searchProductRecursively(fullPath);
          if (found) return found;
        } else if (entry.isFile() && entry.name.endsWith('.json')) {
          try {
            const fileContents = fs.readFileSync(fullPath, 'utf8');
            const productData = JSON.parse(fileContents);

            // Check if this is the product we're looking for
            const productSlug = productData.slug || entry.name.replace('.json', '');
            if (productSlug === slug) {
              // Filter: Only return products with more than minReviews reviews (same as AI enhancer)
              // This filter applies regardless of includeUnpublished status
              const reviewCount = parseInt(String(productData.amazonReviewCount || productData.reviews?.totalReviews || 0));
              if (!includeLowReviewProducts && reviewCount <= siteConfig.products.minReviews) {
                return null; // Skip products with ≤ minReviews reviews (only allow if explicitly requested)
              }
              
              // Filter: Only return products with reviewAnalysis (AI-generated reviews)
              if (!includeLowReviewProducts && !productData.reviewAnalysis) {
                return null; // Skip products without AI-generated review analysis
              }
              
              // Transform and cache
              const product = transformProductData(productData, productSlug);
              if (product) {
                product.publish = productData.publish;
                product.publishAt = productData.publishAt;
                
                // Check publish status
                if (!includeUnpublished && !isPublished(product)) {
                  return null;
                }
                
                memoryCache.set(cacheKey, product, 10 * 60 * 1000);
                return product;
              }
            }
          } catch (error) {
            console.error(`Error reading product file ${fullPath}:`, error);
          }
        }
      }
      
      return null;
    }
    
    return searchProductRecursively(productsDirectory);
  } catch (error) {
    console.error('Error loading product by slug:', error);
    return null;
  }
};

// Helper function to transform product data (reduces code duplication)
function transformProductData(productData: any, slug: string): Product | null {
  if (!productData.productId || (!productData.name && !productData.originalAmazonTitle)) {
    return null;
  }

  return {
    productId: productData.productId,
    slug: slug,
    title: productData.name || productData.originalAmazonTitle || 'Product',
    shortDescription: productData.shortDescription || productData.description?.substring(0, 200) || '',
    longDescription: productData.description || '',
    categoryIds: [],
    basePrice: parseEuropeanPrice(productData.price),
    compareAtPrice: typeof productData.compareAtPrice === 'number' ? productData.compareAtPrice : parseEuropeanPrice(productData.compareAtPrice),
    onSale: (typeof productData.compareAtPrice === 'number' ? productData.compareAtPrice : parseEuropeanPrice(productData.compareAtPrice)) > 0,
    salePercentage: productData.salePercentage,
    variations: productData.variations || [],
    imagePaths: productData.images || [`/products/${slug}.jpg`],
    features: productData.features || [],
    specifications: productData.specifications || {},
    seo: productData.seo || {
      title: productData.name || productData.originalAmazonTitle || 'Product',
      description: productData.shortDescription || 'Premium product',
      keywords: productData.tags || []
    },
    reviews: productData.reviews || {
      averageRating: productData.amazonRating || 4.6,
      totalReviews: productData.amazonReviewCount || 15,
      breakdown: { 5: 10, 4: 3, 3: 1, 2: 1, 1: 0 }
    },
    tags: productData.tags || [],
    // AI enhanced fields
    faq: productData.faq || [],
    reviewAnalysis: productData.reviewAnalysis || null,
    quickReview: productData.quickReview || null,
    relatedProducts: productData.relatedProducts || [],
    crossSellProducts: productData.crossSellProducts || [],
    featured: productData.featured || false,
    createdAt: productData.createdAt || new Date().toISOString(),
    updatedAt: productData.updatedAt || new Date().toISOString(),
    
    // Amazon affiliate fields
    amazonUrl: productData.amazonUrl || `https://amazon.fr/dp/PLACEHOLDER?tag=friteuseexp-21`,
    amazonASIN: productData.amazonASIN || productData.productId,
    originalAmazonTitle: productData.originalAmazonTitle,
    amazonPrice: parseEuropeanPrice(productData.amazonPrice || productData.price),
    amazonRating: productData.amazonRating,
    amazonReviewCount: productData.amazonReviewCount,
    affiliateId: productData.affiliateId || 'friteuseexp-21',
    // Publish fields will be added in the calling function
  };
} 