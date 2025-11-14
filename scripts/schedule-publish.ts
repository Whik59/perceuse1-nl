/*
  Scheduling script: adds `publish` and `publishAt` to data files.
  - Prioritizes categories first (from data/categories.json), then products (from data/products/*.json)
  - Writes an aggregated queue to data/publish-queue.json

  Run (Node 18+):
    npx tsx scripts/schedule-publish.ts

  Optional arguments:
    --startDate <isodate>   (e.g., "2025-11-01T08:00:00Z")
    --dailyCategories <num>   (e.g., 5)
    --dailyProducts <num>     (e.g., 50)
    --intervalMinutes <num>   (e.g., 60)
    --dryRun                  (e.g., --dryRun)
*/

import fs from 'fs';
import path from 'path';

// Helper to parse CLI args, with fallback to environment variables
function getArg(name: string, defaultValue: string): string {
    const flag = `--${name}`;
    const argIndex = process.argv.indexOf(flag);
    if (argIndex > -1 && process.argv[argIndex + 1]) {
        return process.argv[argIndex + 1];
    }
    // Check for boolean flag without value
    if (argIndex > -1 && (name === 'dryRun')) {
        return 'true';
    }
    return process.env[name.toUpperCase()] || defaultValue;
}

type QueueItem = {
  type: 'category' | 'product';
  slug: string;
  filePath: string;
  publishAt: string; // ISO
};

const root = process.cwd();
const categoriesJsonPath = path.join(root, 'data', 'categories.json');
const categoriesDir = path.join(root, 'data', 'categories');
const productsDir = path.join(root, 'data', 'products');
const queueOutPath = path.join(root, 'data', 'publish-queue.json');

const START_DATE = new Date(getArg('startDate', new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString()));
const DAILY_CATEGORIES = parseInt(getArg('dailyCategories', '5'), 10);
const DAILY_PRODUCTS = parseInt(getArg('dailyProducts', '50'), 10);
const INTERVAL_MINUTES = parseInt(getArg('intervalMinutes', '0'), 10); // 0 = publish all daily items at once
const DRY_RUN = getArg('dryRun', 'false').toLowerCase() === 'true';
const RESET_EXISTING_SCHEDULE = getArg('resetSchedule', 'false').toLowerCase() === 'true';
const OVERWRITE_PUBLISH_DATES = getArg('overwritePublishDates', 'true').toLowerCase() !== 'false';

function isoAt(date: Date): string {
  return new Date(date).toISOString();
}

function nextSlots(total: number, perDay: number, start: Date, intervalMinutes: number): Date[] {
  const slots: Date[] = [];
  let dayCursor = new Date(start);
  let publishedToday = 0;
  let dayIndex = 0;

  for (let i = 0; i < total; i++) {
    if (publishedToday >= perDay) {
      // move to next day at same time of day as START_DATE
      dayIndex++;
      const nextDay = new Date(start);
      nextDay.setUTCDate(start.getUTCDate() + dayIndex);
      nextDay.setUTCHours(start.getUTCHours(), start.getUTCMinutes(), start.getUTCSeconds(), 0);
      dayCursor = nextDay;
      publishedToday = 0;
    }

    // If interval is 0, all items for the day are published at the same time (start of day)
    // Otherwise, distribute within the day using interval
    const slot = intervalMinutes === 0 
      ? new Date(dayCursor) // Same time for all items in the day
      : new Date(dayCursor.getTime() + (publishedToday * intervalMinutes * 60 * 1000));
    slots.push(slot);
    publishedToday++;
  }

  return slots;
}

function ensureDir(filePath: string) {
  const dir = path.dirname(filePath);
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
}

function readJson<T>(filePath: string): T | null {
  try {
    return JSON.parse(fs.readFileSync(filePath, 'utf-8')) as T;
  } catch (e) {
    return null;
  }
}

function writeJson(filePath: string, data: unknown) {
  ensureDir(filePath);
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), 'utf-8');
}

// Convert absolute paths to relative paths for cross-platform compatibility
function toRelativePath(filePath: string): string {
  // If already relative, return as-is
  if (!path.isAbsolute(filePath)) {
    return filePath;
  }
  
  // Extract the relative path from the absolute path
  // Look for 'data/' in the path and take everything from there
  const dataIndex = filePath.indexOf(path.join('data', path.sep));
  if (dataIndex !== -1) {
    // Extract relative path starting from 'data/'
    return filePath.substring(dataIndex);
  }
  
  // Fallback: try to make it relative to root
  try {
    return path.relative(root, filePath);
  } catch {
    // If relative() fails, return the original
    return filePath;
  }
}

async function main() {
  const queue: QueueItem[] = [];

  // 1) Collect categories from categories.json (main + subcategories)
  const categoriesRoot = readJson<any[]>(categoriesJsonPath) || [];
  if (RESET_EXISTING_SCHEDULE) {
    categoriesRoot.forEach((cat) => {
      if (!cat) return;
      cat.publish = false;
      cat.publishAt = undefined;
      if (Array.isArray(cat.subcategories)) {
        cat.subcategories.forEach((sub: any) => {
          if (!sub) return;
          sub.publish = false;
          sub.publishAt = undefined;
        });
      }
    });
  }
  const flatCategories: { slug: string; isSub?: boolean }[] = [];
  for (const cat of categoriesRoot) {
    if (cat && typeof cat.slug === 'string') flatCategories.push({ slug: cat.slug });
    if (Array.isArray(cat?.subcategories)) {
      for (const sub of cat.subcategories) {
        if (sub && typeof sub.slug === 'string') flatCategories.push({ slug: `${cat.slug}/${sub.slug}` });
      }
    }
  }

  // 2) Collect products from data/products/**/*.json (recursively)
  const products: { slug: string; filePath: string }[] = [];
  let filteredByReviews = 0;
  let filteredByReviewAnalysis = 0;
  
  function collectProductsRecursively(dir: string): void {
    if (!fs.existsSync(dir)) return;
    
    const entries = fs.readdirSync(dir, { withFileTypes: true });
    
    for (const entry of entries) {
      const fullPath = path.join(dir, entry.name);
      
      if (entry.isDirectory()) {
        // Recursively search subdirectories
        collectProductsRecursively(fullPath);
      } else if (entry.isFile() && entry.name.endsWith('.json')) {
        const data = readJson<any>(fullPath);
        if (!data) continue;

        if (RESET_EXISTING_SCHEDULE) {
          data.publish = false;
          data.publishAt = undefined;
          if (!DRY_RUN) writeJson(fullPath, data);
        }
        
        // Filter: Only include products with more than 800 reviews (same as getProducts.ts)
        const reviewCount = parseInt(String(data.amazonReviewCount || data.reviews?.totalReviews || 0));
        if (reviewCount <= 800) {
          filteredByReviews++;
          continue; // Skip products with ≤ 800 reviews
        }
        
        // Filter: Only include products with reviewAnalysis (AI-generated reviews)
        if (!data.reviewAnalysis) {
          filteredByReviewAnalysis++;
          continue; // Skip products without AI-generated review analysis
        }
        
        const slug: string = data.slug || entry.name.replace(/\.json$/i, '').toLowerCase();
        products.push({ slug, filePath: fullPath });
      }
    }
  }
  
  collectProductsRecursively(productsDir);

  // 3) Build schedule: categories first, then products
  const catSlots = nextSlots(flatCategories.length, Math.max(1, DAILY_CATEGORIES), START_DATE, INTERVAL_MINUTES);
  const prodStart = catSlots.length > 0 ? new Date(catSlots[catSlots.length - 1].getTime() + INTERVAL_MINUTES * 60 * 1000) : START_DATE;
  const prodSlots = nextSlots(products.length, Math.max(1, DAILY_PRODUCTS), prodStart, INTERVAL_MINUTES);

  // 4) Apply to categories.json structure (add publish/publishAt)
  {
    let idx = 0;
    for (let i = 0; i < categoriesRoot.length; i++) {
      const cat = categoriesRoot[i];
      if (!cat) continue;

      // main
      if (typeof cat.slug === 'string') {
        const slot = catSlots[idx++];
        if (slot) {
          if (cat.publish !== true) {
            cat.publish = false; // stay hidden until cron flips to true
          }
          if (OVERWRITE_PUBLISH_DATES || !cat.publishAt) {
            cat.publishAt = isoAt(slot);
          }
        }
      }

      // subs
      if (Array.isArray(cat.subcategories)) {
        for (let j = 0; j < cat.subcategories.length; j++) {
          const sub = cat.subcategories[j];
          if (sub && typeof sub.slug === 'string') {
            const slot = catSlots[idx++];
            if (slot) {
              if (sub.publish !== true) {
                sub.publish = false;
              }
              if (OVERWRITE_PUBLISH_DATES || !sub.publishAt) {
                sub.publishAt = isoAt(slot);
              }
            }
          }
        }
      }
    }

    if (!DRY_RUN) writeJson(categoriesJsonPath, categoriesRoot);

    // queue entries for categories (use categories dir files if exist to provide filePath context)
    idx = 0;
    for (const fc of flatCategories) {
      const slot = catSlots[idx++];
      if (!slot) break;
      // Attempt resolve per-category file; otherwise reference categories.json
      const guessed = path.join(categoriesDir, `${fc.slug.replace(/\//g, '-')}.json`);
      const absolutePath = fs.existsSync(guessed) ? guessed : categoriesJsonPath;
      const relativePath = toRelativePath(absolutePath);
      queue.push({ type: 'category', slug: fc.slug, filePath: relativePath, publishAt: isoAt(slot) });
    }
  }

  // 5) Apply to products files
  {
    let idx = 0;
    for (const p of products) {
      const slot = prodSlots[idx++];
      if (!slot) break;
      const data = readJson<any>(p.filePath) || {};
      if (data.publish !== true) {
        data.publish = false;
      }
      if (OVERWRITE_PUBLISH_DATES || !data.publishAt) {
        data.publishAt = isoAt(slot);
      }
      if (!DRY_RUN) writeJson(p.filePath, data);
      const relativePath = toRelativePath(p.filePath);
      queue.push({ type: 'product', slug: p.slug, filePath: relativePath, publishAt: isoAt(slot) });
    }
  }

  // 6) Write queue
  if (!DRY_RUN) writeJson(queueOutPath, { generatedAt: isoAt(new Date()), daily: { categories: DAILY_CATEGORIES, products: DAILY_PRODUCTS }, startDate: isoAt(START_DATE), intervalMinutes: INTERVAL_MINUTES, items: queue });

  // 7) Output summary
  console.log(`\nScheduling complete${DRY_RUN ? ' (dry-run)' : ''}.`);
  console.log(`  Categories scheduled: ${flatCategories.length} (daily ${DAILY_CATEGORIES})`);
  console.log(`  Products scheduled:   ${products.length} (daily ${DAILY_PRODUCTS})`);
  if (filteredByReviews > 0 || filteredByReviewAnalysis > 0) {
    console.log(`  Products filtered out:`);
    if (filteredByReviews > 0) console.log(`    - ${filteredByReviews} with ≤ 800 reviews`);
    if (filteredByReviewAnalysis > 0) console.log(`    - ${filteredByReviewAnalysis} without reviewAnalysis`);
  }
  console.log(`  First slot:           ${isoAt(START_DATE)}`);
  if (!DRY_RUN) console.log(`  Queue written:        ${queueOutPath}`);
}

main().catch((e) => {
  console.error('Scheduling failed:', e);
  process.exit(1);
});


