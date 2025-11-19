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

### Step 2: Configure Build Settings ⚠️ **CRITICAL - DO THIS NOW**

**🚨 IMPORTANT:** Cloudflare Pages **CANNOT** read build commands from `wrangler.toml`!
You **MUST** set the build command in the Cloudflare Pages dashboard.

**How to set it:**

1. Go to your Cloudflare Pages project dashboard
2. Click **Settings** → **Builds & deployments**
3. Scroll to **Build configuration**
4. Set these values:

   **Build command:**
   ```
   npm run build
   ```
   
   **Build output directory:**
   ```
   out
   ```
   
   ⚠️ **IMPORTANT:** With `output: 'export'`, Next.js creates `out` in the root directory, NOT `.next/out`!
   - Use `out` (without leading slash)
   - If UI shows `/out/` with slashes, that's OK - Cloudflare handles it
   
   **Node.js version:**
   - Select **Node.js 20** (or 18)

5. Click **Save**

**Why this is critical:**
- `wrangler.toml` only supports `pages_build_output_dir` (output directory)
- `wrangler.toml` **does NOT support** build commands
- If build command is not set in dashboard, you'll get: "No build command specified. Skipping build step."
- This is why your deployment is failing!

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

### ❌ Error: "No build command specified. Skipping build step"
**This means:** Cloudflare Pages cannot find a build command.

**Solution (REQUIRED):**
1. Go to Cloudflare Pages dashboard → Your project → **Settings** → **Builds & deployments**
2. Scroll to **Build configuration** section
3. **Build command:** Enter `npm run build` (this is REQUIRED - cannot be in wrangler.toml!)
4. **Build output directory:** Enter `.next/out`
5. **Node.js version:** Select 20 (or 18)
6. Click **Save**
7. Go to **Deployments** tab and click **Retry deployment** (or push a new commit)

**Why this happens:**
- `wrangler.toml` does NOT support build commands
- Build command MUST be set in dashboard
- Without it, Cloudflare skips the build and looks for `.next/out` which doesn't exist yet

### ❌ Error: "Output directory not found"
**Solution:**

**Important:** With `output: 'export'`, Next.js creates `out` in the root directory, NOT `.next/out`!

**In Cloudflare Pages dashboard:**
- **Build output directory** should be: `out` (NOT `.next/out`)
- If UI shows `/out/` with slashes, that's OK - Cloudflare handles it

**The real issue:** The build isn't completing successfully, so `out` never gets created.

**Check your build logs:**

1. Go to Cloudflare Pages dashboard → Your project → **Deployments** tab
2. Click on the failed deployment to see build logs
3. Look for these indicators:

   **✅ Good signs:**
   - `Creating an optimized production build`
   - `✓ Compiled successfully in X.Xs`
   - `Collecting page data`
   - `Generating static pages`
   - `✓ Exporting (3/3)`
   - `✅ Build output directory exists: out`
   - Build exits with code 0

   **❌ Bad signs:**
   - `Build error occurred`
   - `Failed to compile`
   - `Type error`
   - `Missing generateStaticParams()`
   - `ERROR: Build output directory "out" does not exist`
   - `ReferenceError: require is not defined in ES module scope`
   - Build exits with code 1

**If build fails, common causes:**
- TypeScript errors (run `npx tsc --noEmit` locally to check)
- Missing `generateStaticParams()` in dynamic routes
- Missing `dynamic = 'force-static'` in route files
- Build command errors (check `npm run build` works locally)
- Node.js version mismatch (should be 18 or 20)
- Wrong output directory path (should be `out`, NOT `.next/out`)
- ES module errors in post-build scripts (using `require` in ES module context)

**To fix:**
1. Run `npm run build` locally first to catch errors
2. Fix any build errors
3. Commit and push fixes
4. Cloudflare will rebuild automatically

### Build fails?
- Check build logs in Cloudflare Dashboard
- Verify Node version (use 18 or 20)
- Ensure `package.json` has correct build script
- Make sure `wrangler.toml` has `pages_build_command = "npm run build"` (I've already added this)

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

