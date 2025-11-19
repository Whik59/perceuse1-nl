# Cloudflare Pages Deployment Guide

## Overview
This project is configured to deploy on Cloudflare Pages with:
- **Static pages**: Pre-rendered HTML/CSS/JS (from Next.js static export)
- **API routes**: Handled by Cloudflare Pages Functions (Workers)

## Setup Instructions

### 1. Connect Repository to Cloudflare Pages

1. Go to [Cloudflare Dashboard](https://dash.cloudflare.com/) → **Pages**
2. Click **Create a project** → **Connect to Git**
3. Select your Git provider (GitHub/GitLab/Bitbucket)
4. Choose your repository: `amazonaffi`
5. Click **Begin setup**

### 2. Configure Build Settings

In the Cloudflare Pages build configuration:

**Build command:**
```bash
npm run build
```

**Build output directory:**
```
.next/out
```

**Root directory:**
```
/ (leave empty for root)
```

**Node.js version:**
```
20 (or latest LTS)
```

### 3. Environment Variables

Add these environment variables in Cloudflare Pages dashboard:

- `NODE_ENV=production`
- Any other environment variables your app needs (API keys, etc.)

### 4. Custom Domain Setup

1. In Cloudflare Pages project → **Custom domains**
2. Click **Set up a custom domain**
3. Enter your domain (e.g., `produkttests-wasserkocher.de`)
4. Follow DNS instructions:
   - If domain is already on Cloudflare: Automatic SSL
   - If domain is elsewhere: Add CNAME record pointing to your Pages URL

### 5. API Routes (Cloudflare Functions)

API routes in `src/app/api/` will automatically be converted to Cloudflare Pages Functions.

**Note:** Some API routes use Node.js file system (`fs`). These need to be adapted for Cloudflare Workers runtime:

- Cloudflare Workers don't support `fs.readFileSync`
- Consider using:
  - KV storage for JSON data
  - R2 storage for files
  - Or pre-generate data at build time

### 6. Build Process

The build process:
1. Runs `npm run export-data` (exports static data)
2. Runs `next build` (generates static HTML)
3. Outputs to `.next/out/`
4. Cloudflare Pages serves static files
5. API routes become Cloudflare Functions

### 7. Deployment

- **Automatic**: Every push to `main` branch triggers deployment
- **Preview**: Pull requests get preview URLs
- **Manual**: Can trigger from dashboard

## Troubleshooting

### API Routes Not Working

If API routes fail, check:
1. Functions are in `functions/` directory (auto-generated from `src/app/api/`)
2. Functions use Cloudflare Workers runtime (not Node.js)
3. File system operations are replaced with KV/R2 or build-time generation

### Build Failures

- Check Node.js version (should be 20+)
- Verify all dependencies are in `package.json`
- Check build logs in Cloudflare dashboard

### Static Export Issues

- Ensure `output: 'export'` is enabled in `next.config.ts`
- Remove any server-only features (like `getServerSideProps` in Pages Router)
- Client components fetching from API routes will work if Functions are set up

## Cost

- **Free tier**: Unlimited static sites, 500 builds/month, 100k requests/day
- **Paid**: $20/month for 5,000 builds/month, 10M requests/day

Perfect for 1000 sites at scale!

