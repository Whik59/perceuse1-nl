import { NextRequest, NextResponse } from 'next/server';
import { revalidatePath } from 'next/cache';
import fs from 'fs';
import path from 'path';
import { memoryCache, CACHE_KEYS } from '../../../../lib/cache';

// This is a secret key to prevent unauthorized access.
// You MUST set this in your Vercel environment variables.
const PUBLISH_SECRET = process.env.PUBLISH_SECRET;

type QueueItem = {
  type: 'category' | 'product';
  slug: string;
  filePath: string;
  publishAt: string;
};

// Use Edge Runtime for quick responses
export const runtime = 'nodejs'; // Must be nodejs for fs access

// Helper function to normalize file paths
// Converts absolute Windows paths to relative paths that work in Vercel
function normalizeFilePath(filePath: string): string {
  // If it's already a relative path starting with 'data/', use it as-is
  if (filePath.startsWith('data/') || filePath.startsWith('./data/')) {
    return path.join(process.cwd(), filePath.replace(/^\.\//, ''));
  }

  // If it's an absolute path (Windows or Unix), extract the relative part
  // Look for 'data/' in the path and take everything from there
  const dataIndex = filePath.indexOf('data' + path.sep);
  if (dataIndex !== -1) {
    // Extract the relative path starting from 'data/'
    const relativePath = filePath.substring(dataIndex);
    return path.join(process.cwd(), relativePath);
  }

  // If we can't find 'data/', try to extract the filename and guess the path
  // For categories, if we can't resolve, default to data/categories.json
  const fileName = path.basename(filePath);
  if (fileName === 'categories.json' || filePath.includes('categories.json')) {
    return path.join(process.cwd(), 'data', 'categories.json');
  }

  // For products, try to reconstruct from filename
  if (fileName.endsWith('.json') && filePath.includes('products')) {
    return path.join(process.cwd(), 'data', 'products', fileName);
  }

  // Fallback: assume it's already relative to process.cwd()
  return path.isAbsolute(filePath) ? filePath : path.join(process.cwd(), filePath);
}

// Shared publish logic
async function processPublish() {
  // 1. Load the publish queue
  const queuePath = path.join(process.cwd(), 'data', 'publish-queue.json');
  if (!fs.existsSync(queuePath)) {
    return NextResponse.json({ message: 'Publish queue not found.' }, { status: 404 });
  }

  const queueData = JSON.parse(fs.readFileSync(queuePath, 'utf-8'));
  const items: QueueItem[] = queueData.items || [];
  const now = new Date();

  // 2. Find items that are due for publishing
  const itemsToPublish = items.filter(item => new Date(item.publishAt) <= now);

  console.log(`📋 Found ${itemsToPublish.length} items due for publishing (out of ${items.length} total in queue)`);
  console.log(`⏰ Current time: ${now.toISOString()}`);

  if (itemsToPublish.length === 0) {
    return NextResponse.json({ message: 'No items to publish at this time.' });
  }

  const publishedSlugs: string[] = [];
  let updatedCount = 0;

  // 4. Process each item
  for (const item of itemsToPublish) {
    try {
      // Normalize the file path to handle absolute Windows paths in Vercel
      const normalizedPath = normalizeFilePath(item.filePath);
      console.log(`📁 Processing ${item.type}: ${item.slug}`);
      console.log(`   Original path: ${item.filePath}`);
      console.log(`   Normalized path: ${normalizedPath}`);
      
      if (!fs.existsSync(normalizedPath)) {
        console.error(`❌ File not found: ${normalizedPath}`);
        console.error(`   Skipping item: ${item.slug}`);
        continue;
      }

      const data = JSON.parse(fs.readFileSync(normalizedPath, 'utf-8'));
      let itemUpdated = false;

      // Handle categories.json (which is an array) vs. product files (which are objects)
      if (item.type === 'category' && Array.isArray(data)) {
        let categoryFound = false;
        // Find the specific category/subcategory in the array
        for (const cat of data) {
          if (cat.slug === item.slug) {
            if (cat.publish === false) {
              cat.publish = true;
              itemUpdated = true;
              categoryFound = true;
              console.log(`✅ Published category: ${item.slug}`);
            } else {
              console.log(`⏭️  Category ${item.slug} already published`);
            }
            break;
          }
          if (cat.subcategories) {
            for (const sub of cat.subcategories) {
              const fullSlug = `${cat.slug}/${sub.slug}`;
              if (fullSlug === item.slug) {
                if (sub.publish === false) {
                  sub.publish = true;
                  itemUpdated = true;
                  categoryFound = true;
                  console.log(`✅ Published subcategory: ${item.slug}`);
                } else {
                  console.log(`⏭️  Subcategory ${item.slug} already published`);
                }
                break;
              }
            }
          }
          if (categoryFound) break;
        }
        if (!categoryFound) {
          console.log(`⚠️  Category not found: ${item.slug}`);
        }
      } else if (item.type === 'product') {
        if (data.publish === false) {
          data.publish = true;
          itemUpdated = true;
          console.log(`✅ Published product: ${item.slug}`);
        } else {
          console.log(`⏭️  Product ${item.slug} already published`);
        }
      }

      // 4. If updated, write file and revalidate path
      if (itemUpdated) {
        // Use normalized path for writing
        const normalizedPath = normalizeFilePath(item.filePath);
        fs.writeFileSync(normalizedPath, JSON.stringify(data, null, 2), 'utf-8');
        const pathToRevalidate = item.type === 'product' ? `/product/${item.slug}` : `/category/${item.slug}`;
        revalidatePath(pathToRevalidate);
        
        // Also revalidate homepage and the main sitemap
        revalidatePath('/');
        revalidatePath('/sitemap.xml');
        
        // Clear relevant cache entries to ensure fresh data
        if (item.type === 'product') {
          memoryCache.delete(CACHE_KEYS.PRODUCTS_BY_SLUG(item.slug));
          memoryCache.delete(CACHE_KEYS.PRODUCTS_LIST);
        } else {
          memoryCache.delete(CACHE_KEYS.CATEGORY_BY_SLUG(item.slug));
          memoryCache.delete(CACHE_KEYS.CATEGORIES_LIST);
        }

        publishedSlugs.push(item.slug);
        updatedCount++;
      }
    } catch (error) {
      console.error(`Failed to process item ${item.slug}:`, error);
    }
  }

  return NextResponse.json({
    message: `Processed ${itemsToPublish.length} due items. Published ${updatedCount} new items.`,
    published: publishedSlugs,
  });
}

// Helper function to authenticate requests
function isAuthorized(request: NextRequest): boolean {
  // Log all incoming headers for debugging (only in production)
  const allHeaders = Object.fromEntries(request.headers.entries());
  console.log('📋 Request headers received:', JSON.stringify(allHeaders, null, 2));
  console.log('📋 Request URL:', request.url);
  console.log('📋 Request method:', request.method);

  // Check for Vercel cron header (automatic for scheduled cron jobs)
  const cronHeader = request.headers.get('x-vercel-cron');
  if (cronHeader) {
    console.log('✅ Authenticated via x-vercel-cron header');
    return true; // Vercel cron jobs are automatically authenticated
  }

  // Check for alternative cron headers (some Vercel setups use different headers)
  const altCronHeader = request.headers.get('authorization')?.startsWith('Bearer cron') || 
                        request.headers.get('x-cron-secret');
  if (altCronHeader) {
    console.log('✅ Authenticated via alternative cron header');
    return true;
  }

  // Check if PUBLISH_SECRET is set
  if (!PUBLISH_SECRET) {
    console.error('❌ PUBLISH_SECRET environment variable is NOT SET in Vercel!');
    console.error('   Please set PUBLISH_SECRET in Vercel Dashboard → Settings → Environment Variables');
    return false;
  }

  // Check for Bearer token in Authorization header
  const authHeader = request.headers.get('authorization');
  if (authHeader && authHeader === `Bearer ${PUBLISH_SECRET}`) {
    console.log('✅ Authenticated via Bearer token');
    return true;
  }

  // Check for secret in query parameter (for manual testing and cron fallback)
  const secretParam = request.nextUrl.searchParams.get('secret');
  if (secretParam && secretParam === PUBLISH_SECRET) {
    console.log('✅ Authenticated via query parameter');
    return true;
  }

  // Log debugging info
  console.log('❌ Unauthorized - Debug info:');
  console.log('  - x-vercel-cron header:', cronHeader ? `present (${cronHeader})` : 'missing');
  console.log('  - x-cron-secret header:', request.headers.get('x-cron-secret') ? 'present' : 'missing');
  console.log('  - Authorization header:', authHeader ? 'present' : 'missing');
  console.log('  - Secret param:', secretParam ? 'present' : 'missing');
  console.log('  - PUBLISH_SECRET env var:', PUBLISH_SECRET ? 'set' : 'NOT SET');
  console.log('  - All headers:', Object.keys(allHeaders).join(', '));
  
  // Note: When clicking "Run" in Vercel dashboard, x-vercel-cron header is NOT sent
  // You need to use query parameter: ?secret=YOUR_SECRET
  console.log('  - Note: Manual "Run" button does NOT send x-vercel-cron header');
  console.log('  - For manual testing, use: /api/publish?secret=YOUR_SECRET');
  console.log('  - For cron troubleshooting, ensure cron is enabled in Vercel Dashboard → Cron Jobs');

  return false;
}

// Handle GET requests (Vercel cron jobs use GET by default)
export async function GET(request: NextRequest) {
  const authorized = isAuthorized(request);
  if (!authorized) {
    // Return detailed error message with troubleshooting steps
    const errorMessage = !PUBLISH_SECRET 
      ? 'PUBLISH_SECRET environment variable is not set. Please set it in Vercel Dashboard → Settings → Environment Variables'
      : 'Unauthorized. When testing manually, use: /api/publish?secret=YOUR_SECRET. Scheduled cron jobs will work automatically.';
    
    return NextResponse.json({ 
      error: errorMessage,
      hint: 'Check function logs for detailed debug information',
      troubleshooting: {
        steps: [
          '1. Verify cron job is enabled in Vercel Dashboard → Cron Jobs',
          '2. Check that vercel.json cron configuration is deployed',
          '3. Ensure PUBLISH_SECRET is set in environment variables',
          '4. Wait 5-10 minutes after creating/updating cron for propagation',
          '5. Check function logs for received headers (x-vercel-cron should be present)',
          '6. If cron header is missing, use query param: ?secret=YOUR_SECRET as temporary workaround'
        ],
        cronSchedule: '20 9 * * * (runs daily at 09:20 UTC)',
        manualTest: `/api/publish?secret=${PUBLISH_SECRET ? 'YOUR_SECRET' : 'NOT_SET'}`
      }
    }, { status: 401 });
  }
  return processPublish();
}

// Handle POST requests (for manual triggers)
export async function POST(request: NextRequest) {
  if (!isAuthorized(request)) {
    return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
  }
  return processPublish();
}

