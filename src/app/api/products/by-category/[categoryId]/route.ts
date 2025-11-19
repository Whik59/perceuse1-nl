import { NextRequest, NextResponse } from 'next/server';
import fs from 'fs';
import path from 'path';
import { memoryCache, CACHE_KEYS } from '../../../../../../lib/cache';
import { siteConfig } from '../../../../../../lib/config';
import { parseEuropeanPrice } from '../../../../../../lib/utils';

// Disable this route for static export - data is now in /api-data/
export const dynamic = 'force-static';
export const runtime = 'nodejs';

// Required for static export - return empty array to prevent route generation
export async function generateStaticParams(): Promise<Array<{ categoryId: string }>> {
  return [];
}

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ categoryId: string }> }
) {
  try {
    const resolvedParams = await params;
    const categoryId = parseInt(resolvedParams.categoryId);

    // Check if category-products mapping exists - use cache to reduce file reads
    const categoryMapCacheKey = CACHE_KEYS.CATEGORY_PRODUCTS_MAP;
    let categoryProductsData: Record<string, string[]> = {};
    
    const cached = memoryCache.get<Record<string, string[]>>(categoryMapCacheKey);
    if (cached) {
      categoryProductsData = cached;
    } else {
      const categoryProductsPath = path.join(process.cwd(), 'data', 'indices', 'category-products.json');
      
      if (fs.existsSync(categoryProductsPath)) {
        categoryProductsData = JSON.parse(fs.readFileSync(categoryProductsPath, 'utf-8'));
        // Cache for 10 minutes
        memoryCache.set(categoryMapCacheKey, categoryProductsData, 10 * 60 * 1000);
      } else {
        console.log(`Category-products mapping not found`);
        return NextResponse.json([], {
          headers: {
            'Cache-Control': 'public, s-maxage=1800, stale-while-revalidate=3600',
          }
        });
      }
    }
    
    const productIds: string[] = categoryProductsData[categoryId.toString()] || [];
    
    if (productIds.length === 0) {
      return NextResponse.json([], {
        headers: {
          'Cache-Control': 'public, s-maxage=1800, stale-while-revalidate=3600',
        }
      });
    }
    
    const productsDir = path.join(process.cwd(), 'data', 'products');
    
    // Check if products directory exists
    if (!fs.existsSync(productsDir)) {
      console.log(`Products directory not found at ${productsDir}`);
      return NextResponse.json([]);
    }
    
    // Helper to check if a product is published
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
    
    const products = [];
    
    // Helper function to recursively search for a product file
    function findProductFile(productId: string, dir: string): string | null {
      const entries = fs.readdirSync(dir, { withFileTypes: true });
      const fileName = `${productId.toLowerCase()}.json`;
      
      for (const entry of entries) {
        const fullPath = path.join(dir, entry.name);
        
        if (entry.isDirectory()) {
          // Recursively search subdirectories
          const found = findProductFile(productId, fullPath);
          if (found) return found;
        } else if (entry.isFile() && entry.name === fileName) {
          return fullPath;
        }
      }
      
      return null;
    }
    
    for (const productId of productIds) {
      try {
        // Search for product file recursively in subdirectories
        const filePath = findProductFile(productId, productsDir);
        
        if (filePath && fs.existsSync(filePath)) {
          const productData = JSON.parse(fs.readFileSync(filePath, 'utf-8'));
          
          // Check if product is published
          if (!isPublished(productData)) {
            continue; // Skip unpublished products
          }
          
          // Filter: Only show products with more than minReviews reviews (same as AI enhancer)
          // Note: This filter applies to the product list API, but top3Products in categoryContent
          // are displayed separately and come from the AI-generated category content
          const reviewCount = parseInt(String(productData.amazonReviewCount || productData.reviews?.totalReviews || 0));
          if (reviewCount <= siteConfig.products.minReviews) {
            continue; // Skip products with ≤ minReviews reviews
          }
          
          // Note: We don't filter by reviewAnalysis here because this API is used for category product lists
          // Individual product pages have stricter filtering (require reviewAnalysis)
          
          // Transform the scraped data to match the expected Product interface
          const transformedProduct = {
            productId: productData.productId, // Keep as string for now
            slug: productData.slug || productData.productId.toLowerCase(),
            title: productData.name || productData.originalAmazonTitle || 'Product',
            shortDescription: productData.shortDescription || productData.description?.substring(0, 200) || '',
            longDescription: productData.description || '',
            categoryIds: [categoryId], // Use the current category ID
            basePrice: parseEuropeanPrice(productData.price),
            compareAtPrice: typeof productData.compareAtPrice === 'number' ? productData.compareAtPrice : parseEuropeanPrice(productData.compareAtPrice),
            onSale: productData.compareAtPrice > 0,
            variations: [],
            imagePaths: productData.images || [],
           videos: productData.videos || [],
            features: productData.features || [],
            specifications: productData.specifications || {},
            faq: productData.faq || [],
            seo: productData.seo || {
              title: productData.name || 'Product',
              description: productData.shortDescription || 'Premium product',
              keywords: productData.tags || []
            },
            reviews: productData.reviews || {
              averageRating: productData.amazonRating || 4.5,
              totalReviews: productData.amazonReviewCount || 0,
              breakdown: { 5: 80, 4: 15, 3: 3, 2: 1, 1: 1 }
            },
            tags: productData.tags || [],
            relatedProducts: [],
            crossSellProducts: [],
            featured: false,
            createdAt: new Date().toISOString(),
            updatedAt: new Date().toISOString(),
            
            // Amazon affiliate fields
            amazonUrl: productData.amazonUrl || '',
            amazonASIN: productData.amazonASIN || productData.productId,
            originalAmazonTitle: productData.originalAmazonTitle,
            amazonPrice: parseEuropeanPrice(productData.amazonPrice || productData.price),
            amazonRating: productData.amazonRating,
            amazonReviewCount: productData.amazonReviewCount,
            affiliateId: productData.affiliateId || 'friteuseexp-21'
          };
          
          products.push(transformedProduct);
        }
      } catch (error) {
        console.error(`Error loading product ${productId}:`, error);
      }
    }

    return NextResponse.json(products, {
      headers: {
        'Cache-Control': 'public, s-maxage=1800, stale-while-revalidate=3600',
        'CDN-Cache-Control': 'public, s-maxage=3600',
        'Cloudflare-CDN-Cache-Control': 'public, s-maxage=3600',
      }
    });
  } catch (error) {
    console.error('Error fetching products by category:', error);
    return NextResponse.json({ error: 'Failed to fetch products' }, { status: 500 });
  }
} 