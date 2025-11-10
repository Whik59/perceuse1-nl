import { NextResponse } from 'next/server';
import { getCategories } from '../../../../lib/getCategories';

// Use Node.js runtime (needed for file system)
export const runtime = 'nodejs';

export async function GET() {
  try {
    // getCategories already has caching built-in
    const categories = await getCategories(true);
    return NextResponse.json(categories, {
      headers: {
        'Cache-Control': 'public, s-maxage=3600, stale-while-revalidate=86400',
        'CDN-Cache-Control': 'public, s-maxage=86400',
        'Vercel-CDN-Cache-Control': 'public, s-maxage=86400',
      }
    });
  } catch (error) {
    console.error('Error loading categories:', error);
    return NextResponse.json({ error: 'Failed to load categories' }, { status: 500 });
  }
} 