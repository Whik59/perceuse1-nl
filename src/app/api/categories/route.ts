import { NextResponse } from 'next/server';
import { getCategories } from '../../../../lib/getCategories';

// Disable this route for static export - data is now in /api-data/
export const dynamic = 'force-static';
export const runtime = 'nodejs';

export async function GET() {
  try {
    // getCategories already has caching built-in
    const categories = await getCategories(true);
    
    // Generate a version based on file modification time to help with cache invalidation
    const fs = await import('fs');
    const path = await import('path');
    const categoriesFilePath = path.join(process.cwd(), 'data/categories.json');
    let version = Date.now().toString();
    try {
      const stats = fs.statSync(categoriesFilePath);
      version = stats.mtimeMs.toString();
    } catch (e) {
      // If we can't get file stats, use timestamp
    }
    
    return NextResponse.json(categories, {
      headers: {
        'Cache-Control': 'public, s-maxage=300, stale-while-revalidate=3600', // Reduced from 1 hour to 5 minutes
        'CDN-Cache-Control': 'public, s-maxage=300',
        'Cloudflare-CDN-Cache-Control': 'public, s-maxage=300',
        'X-Categories-Version': version, // Add version header for client-side cache invalidation
      }
    });
  } catch (error) {
    console.error('Error loading categories:', error);
    return NextResponse.json({ error: 'Failed to load categories' }, { status: 500 });
  }
} 