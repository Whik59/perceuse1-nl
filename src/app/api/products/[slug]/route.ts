import { NextRequest, NextResponse } from 'next/server';
import fs from 'fs';
import path from 'path';
import { getProductBySlug } from '../../../../../lib/getProducts';
import { memoryCache, CACHE_KEYS } from '../../../../../lib/cache';
import { siteConfig } from '../../../../../lib/config';

// Disable this route for static export - data is now in /api-data/
export const dynamic = 'force-static';
export const runtime = 'nodejs';

// Required for static export - return empty array to prevent route generation
export async function generateStaticParams(): Promise<Array<{ slug: string }>> {
  return [];
}

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ slug: string }> }
) {
  try {
    const resolvedParams = await params;
    const slug = resolvedParams.slug;

    // Use getProductBySlug which handles recursive directory scanning and caching
    // Don't include low review products - only show products with > minReviews reviews
    const product = getProductBySlug(slug, false, false);
    
    if (!product) {
      return NextResponse.json({ error: 'Product not found' }, { status: 404 });
    }
    
    // Additional filter: Check review count and reviewAnalysis
    const reviewCount = product.amazonReviewCount || product.reviews?.totalReviews || 0;
    if (reviewCount <= siteConfig.products.minReviews) {
      return NextResponse.json({ error: 'Product not found' }, { status: 404 });
    }
    
    // Also check if reviewAnalysis exists (product was enhanced by AI)
    if (!product.reviewAnalysis) {
      return NextResponse.json({ error: 'Product not found' }, { status: 404 });
    }
    
    // Load the category-products mapping to find which categories contain this product
    // Use cache to avoid repeated file reads
    const categoryIds: number[] = [];
    const categoryMapCacheKey = CACHE_KEYS.CATEGORY_PRODUCTS_MAP;
    let categoryProductsData: Record<string, string[]> = {};
    
    try {
      const cached = memoryCache.get<Record<string, string[]>>(categoryMapCacheKey);
      if (cached) {
        categoryProductsData = cached;
      } else {
        const categoryProductsPath = path.join(process.cwd(), 'data', 'indices', 'category-products.json');
        if (fs.existsSync(categoryProductsPath)) {
          categoryProductsData = JSON.parse(fs.readFileSync(categoryProductsPath, 'utf-8'));
          // Cache for 10 minutes
          memoryCache.set(categoryMapCacheKey, categoryProductsData, 10 * 60 * 1000);
        }
      }
      
      // Find all categories that contain this product
      // product.productId might be a string, so convert it
      const productIdString = String(product.productId);
      for (const [categoryId, productList] of Object.entries(categoryProductsData)) {
        if ((productList as string[]).includes(productIdString)) {
          categoryIds.push(parseInt(categoryId));
        }
      }
    } catch (error) {
      console.error('Error loading category mapping:', error);
    }
    
    // Use the product returned by getProductBySlug (which already includes reviewAnalysis, quickReview, faq)
    // Just update categoryIds and ensure all fields are properly formatted
    const transformedProduct = {
      ...product,
      categoryIds: categoryIds.length > 0 ? categoryIds : product.categoryIds || [],
      // Ensure productId is properly formatted (it might be a string or number)
      productId: product.productId,
    };

    return NextResponse.json(transformedProduct, {
      headers: {
        'Cache-Control': 'public, s-maxage=3600, stale-while-revalidate=86400',
        'CDN-Cache-Control': 'public, s-maxage=86400',
        'Cloudflare-CDN-Cache-Control': 'public, s-maxage=86400',
      }
    });
  } catch (error) {
    console.error('Error fetching product:', error);
    return NextResponse.json({ error: 'Failed to fetch product' }, { status: 500 });
  }
} 