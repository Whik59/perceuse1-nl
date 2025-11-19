# Cloudflare Pages Deployment Guide

## Automatic Builds ✅

**Cloudflare Pages will build automatically** when you:
1. Connect your Git repository
2. Push commits to your connected branch (usually `main` or `master`)

You **do NOT need to run `npm run build` manually** - Cloudflare does it for you!

## Build Configuration

Your `package.json` already has the correct build script:

```json
"build": "npm run export-data && npm run generate-static-api && next build"
```

This automatically:
1. Runs `export-data` (if needed)
2. Generates static API data files (`npm run generate-static-api`)
3. Builds the Next.js static site (`next build`)

## Cloudflare Pages Setup

### Step 1: Connect Repository
1. Go to [Cloudflare Dashboard](https://dash.cloudflare.com/)
2. Navigate to **Pages** → **Create a project**
3. Connect your Git provider (GitHub, GitLab, or Bitbucket)
4. Select your repository

### Step 2: Configure Build Settings ⚠️ **IMPORTANT**

**⚠️ CRITICAL:** You MUST configure these in the Cloudflare Pages dashboard:

1. After connecting your repo, you'll see **Build configuration**
2. **Build command:**
   ```
   npm run build
   ```
3. **Build output directory:**
   ```
   .next/out
   ```
4. **Node.js version:**
   - Select **Node.js 20** (or 18)

**Why this is important:**
- The `wrangler.toml` file I updated will help, but Cloudflare Pages dashboard settings take priority
- If build command is not set in dashboard, Cloudflare will skip the build step
- This is why you got the error: "No build command specified. Skipping build step."

**Root directory (if needed):**
- Leave empty if your `package.json` is in the root
- Or specify the subdirectory if your project is in a subfolder

### Step 3: Environment Variables (if needed)

If you have any environment variables, add them in Cloudflare Pages settings:
- Go to **Settings** → **Environment variables**
- Add any required variables (e.g., API keys, etc.)

**Note:** For a fully static site, you typically don't need environment variables since everything is pre-generated.

### Step 4: Deploy!

Once configured:
- Cloudflare will automatically build on every push to your main branch
- You'll get a preview URL for each commit
- Production deployments happen automatically on merge to main

## Build Process Flow

When you push to Git:

1. **Cloudflare detects the push** → Starts build
2. **Runs `npm install`** → Installs dependencies
3. **Runs `npm run build`** → Which runs:
   - `npm run export-data` (if script exists)
   - `npm run generate-static-api` → Generates `/public/api-data/*.json` files
   - `next build` → Builds static site to `.next/out/`
4. **Deploys `.next/out/`** → Serves static files

## Verification

After first deployment, verify:
- ✅ Homepage loads
- ✅ Category pages load (e.g., `/category/wasserkocher-nach-typ/kabellose-wasserkocher`)
- ✅ Product pages load (e.g., `/product/[product-slug]`)
- ✅ Search page works
- ✅ All static data files are accessible (check Network tab)

## Custom Domain

To add a custom domain:
1. Go to **Settings** → **Custom domains**
2. Click **Set up a custom domain**
3. Enter your domain
4. Follow DNS configuration instructions

## Cost: $0/month ✅

- ✅ Unlimited builds
- ✅ Unlimited bandwidth
- ✅ Unlimited requests
- ✅ Free SSL certificates
- ✅ Global CDN

## Troubleshooting

### Build fails?
- Check build logs in Cloudflare Dashboard
- Verify Node version (use 18 or 20)
- Ensure `package.json` has correct build script

### Pages not loading?
- Verify output directory is `.next/out`
- Check that static data files are generated (should be in `public/api-data/`)
- Check browser console for 404 errors

### Static data not updating?
- The `generate-static-api` script runs during build
- Make sure your data files in `data/` are committed to Git
- Rebuild will regenerate static data files

## Summary

✅ **No manual build needed** - Cloudflare builds automatically  
✅ **Just push to Git** - Deployment happens automatically  
✅ **Zero cost** - Free tier covers everything you need  
✅ **Fast global CDN** - Your site is served from Cloudflare's edge network  

Your site is ready to deploy! 🚀

