import { NextRequest, NextResponse } from 'next/server';
import { getCategoryBySlug } from '../../../../../lib/getCategories';

// Disable this route for static export - data is now in /api-data/
export const dynamic = 'force-static';

// Required for static export
export async function generateStaticParams(): Promise<Array<{ slug: string[] }>> {
  return [];
}

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ slug: string[] }> }
) {
  try {
    const resolvedParams = await params;
    const slugArray = resolvedParams.slug;
    const fullSlug = slugArray.join('/');

    // Use getCategoryBySlug which loads SEO data from individual files
    const category = getCategoryBySlug(fullSlug, true);
    
    if (category) {
      return NextResponse.json(category, {
        headers: {
          'Cache-Control': 'public, s-maxage=3600, stale-while-revalidate=86400',
          'CDN-Cache-Control': 'public, s-maxage=86400',
        'Cloudflare-CDN-Cache-Control': 'public, s-maxage=86400',
        }
      });
    }
    
    return NextResponse.json({ error: 'Category not found' }, { status: 404 });
  } catch (error) {
    console.error('Error loading category:', error);
    return NextResponse.json({ error: 'Failed to load category' }, { status: 500 });
  }
}
