# Cloudflare Pages Deployment Guide

## ⚠️ Important: API Routes Migration Required

Your app currently uses **client-side API routes** (`/api/categories`, `/api/products`, etc.) that won't work with static export. You have **two options**:

### Option 1: Pre-generate Static Data (Recommended for Static Sites)

✅ **Already implemented**: The build script now generates static JSON files in `public/api-data/`

**What you need to do:**
1. Update client components to import from `/api-data/` instead of `/api/`
2. Example change in `src/app/category/[...slug]/page.tsx`:
   ```typescript
   // OLD:
   const categoriesResponse = await fetch('/api/categories');
   
   // NEW:
   const categoriesData = await import('/api-data/categories.json');
   const allCategories = categoriesData.default;
   ```

**Pros:**
- ✅ Fully static (no server needed)
- ✅ Fast (no API calls)
- ✅ Works perfectly on Cloudflare Pages free tier
- ✅ Scales to 1000+ sites

**Cons:**
- ❌ Requires refactoring client components
- ❌ Data is baked into build (need rebuild to update)

### Option 2: Use Cloudflare Pages Functions

Keep API routes but migrate them to Cloudflare Workers runtime.

**What you need to do:**
1. Store `data/` files in Cloudflare KV or R2
2. Update API routes to use KV/R2 instead of `fs.readFileSync`
3. Deploy functions to `functions/` directory

**Pros:**
- ✅ Dynamic data (can update without rebuild)
- ✅ No client component changes needed

**Cons:**
- ❌ More complex setup
- ❌ Requires KV/R2 storage (additional cost)
- ❌ Need to migrate file system code

---

## Quick Start (Option 1 - Static Data)

### Step 1: Build Configuration

Your `next.config.ts` is already configured with `output: 'export'`.

### Step 2: Cloudflare Pages Setup

1. **Connect Repository:**
   - Go to [Cloudflare Dashboard](https://dash.cloudflare.com/) → **Pages**
   - Click **Create a project** → **Connect to Git**
   - Select your repository

2. **Build Settings:**
   ```
   Build command: npm run build
   Build output directory: .next/out
   Root directory: / (empty)
   Node.js version: 20
   ```

3. **Environment Variables:**
   - `NODE_ENV=production`
   - Add any other vars your app needs

4. **Custom Domain:**
   - In project → **Custom domains** → **Set up a custom domain**
   - Enter your domain
   - Follow DNS instructions

### Step 3: Update Client Components

**File: `src/app/category/[...slug]/page.tsx`**

Replace API fetches with static imports:

```typescript
// At the top of the file
import categoriesData from '/api-data/categories.json';
import categorySlugMap from '/api-data/category-slug-map.json';

// In useEffect, replace:
// const categoriesResponse = await fetch('/api/categories');
// const allCategories = await categoriesResponse.json();

// With:
const allCategories = categoriesData;

// Replace:
// const categoryResponse = await fetch(`/api/categories/${fullSlug}`);
// const currentCategory = await categoryResponse.json();

// With:
const currentCategory = categorySlugMap[fullSlug];
```

**File: `src/app/product/[slug]/page.tsx`**

Similar changes needed for product data.

### Step 4: Test Build Locally

```bash
npm run build
```

Check that `.next/out/` contains:
- All HTML pages
- `api-data/` directory with JSON files
- Static assets

### Step 5: Deploy

Push to your Git repository. Cloudflare Pages will:
1. Detect the push
2. Run `npm run build`
3. Deploy `.next/out/` to their CDN
4. Provide a preview URL

---

## Current Status

✅ **Done:**
- Static export enabled in `next.config.ts`
- Build script generates static API data
- `wrangler.toml` created (for future Functions use)
- Documentation created

⏳ **To Do:**
- Update client components to use static data instead of API routes
- Test build locally
- Deploy to Cloudflare Pages

---

## Troubleshooting

### Build Fails with "API routes not supported"

This means you still have API routes being called. You need to:
1. Update client components to use static data
2. Or migrate API routes to Cloudflare Functions

### Static Data Not Found

Make sure `npm run generate-static-api` runs before `next build`. It's already in the build script.

### Images Not Loading

Cloudflare Pages serves from root. Make sure image paths are relative (e.g., `/hero1.png` not `./hero1.png`).

---

## Cost Comparison

**Cloudflare Pages (Free Tier):**
- ✅ Unlimited static sites
- ✅ 500 builds/month
- ✅ 100k requests/day
- ✅ Unlimited bandwidth
- ✅ Free SSL

**Perfect for 1000 sites!** Each site gets its own project, all on free tier.

---

## Next Steps

1. **Test locally:** `npm run build` and check `.next/out/`
2. **Update components:** Replace API fetches with static imports
3. **Deploy:** Connect repo to Cloudflare Pages
4. **Scale:** Create separate Pages projects for each site/domain

