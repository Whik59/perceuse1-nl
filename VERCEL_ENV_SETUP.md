# Vercel Environment Variables Setup

## Overview

For Vercel cron jobs and serverless functions, environment variables **MUST** be set in Vercel Dashboard. Local `.env` files are **NOT** available to Vercel.

However, you can keep them in local `.env` for local development.

## Required Environment Variables

### 1. `PUBLISH_SECRET`
- **Purpose**: Secret key for the publish cron job
- **Value**: `AMAZON2025` (or your custom secret)
- **Required for**: Vercel cron job authentication

### 2. `MIN_PRODUCT_REVIEWS`
- **Purpose**: Minimum review count threshold
- **Value**: `300` (or your desired value)
- **Required for**: Product filtering in Next.js app

## Setup Instructions

### Option 1: Vercel Dashboard (Recommended)

1. Go to your Vercel project dashboard
2. Navigate to **Settings** → **Environment Variables**
3. Add the following variables:

   ```
   PUBLISH_SECRET=AMAZON2025
   MIN_PRODUCT_REVIEWS=300
   ```

4. Select environments (Production, Preview, Development) for each variable
5. Click **Save**

### Option 2: Vercel CLI

```bash
# Install Vercel CLI if not already installed
npm i -g vercel

# Set environment variables
vercel env add PUBLISH_SECRET production
# Enter: AMAZON2025

vercel env add MIN_PRODUCT_REVIEWS production
# Enter: 300

# Also add for preview and development if needed
vercel env add PUBLISH_SECRET preview
vercel env add MIN_PRODUCT_REVIEWS preview
```

### Option 3: Local `.env` file (for development only)

Create `.env.local` in project root:

```bash
PUBLISH_SECRET=AMAZON2025
MIN_PRODUCT_REVIEWS=300
```

**Note**: This only works for local development. Vercel cron jobs will **NOT** see this file.

## How It Works

### Vercel Cron Jobs

The cron job at `/api/publish` authenticates in this order:

1. **Vercel cron header** (`x-vercel-cron`) - Automatically sent by Vercel
2. **Environment variable** (`PUBLISH_SECRET`) - Must be set in Vercel Dashboard
3. **Query parameter** (`?secret=AMAZON2025`) - For manual testing only

**Important**: The `x-vercel-cron` header is automatically sent by Vercel for scheduled cron jobs, so authentication works automatically. However, if you manually trigger the cron (via "Run" button), you'll need the `PUBLISH_SECRET` set.

### Next.js App

The Next.js app reads `MIN_PRODUCT_REVIEWS` from:
- `.env.local` (local development)
- Vercel environment variables (production)

## Verification

### Test Cron Job Locally

```bash
# Start dev server
npm run dev

# Test the endpoint
curl "http://localhost:3000/api/publish?secret=AMAZON2025"
```

### Test Cron Job on Vercel

1. Go to Vercel Dashboard → **Cron Jobs**
2. Find your cron job
3. Click **Run** (this will use the environment variable)
4. Check the logs for authentication status

## Troubleshooting

### Cron Job Not Authenticating

1. **Check environment variable is set**:
   - Vercel Dashboard → Settings → Environment Variables
   - Ensure `PUBLISH_SECRET` is set for the correct environment

2. **Check cron is enabled**:
   - Vercel Dashboard → Cron Jobs
   - Ensure cron is enabled and scheduled correctly

3. **Check logs**:
   - Vercel Dashboard → Functions → `/api/publish`
   - Look for authentication debug logs

4. **Manual test**:
   ```
   https://your-domain.vercel.app/api/publish?secret=AMAZON2025
   ```

### Environment Variable Not Working

1. **Redeploy after setting env vars**: Vercel requires a redeploy for new env vars to take effect
2. **Check environment scope**: Ensure variable is set for the correct environment (Production/Preview/Development)
3. **Check variable name**: Must be exactly `PUBLISH_SECRET` and `MIN_PRODUCT_REVIEWS` (case-sensitive)

## Summary

- ✅ **Vercel Dashboard**: Set `PUBLISH_SECRET` and `MIN_PRODUCT_REVIEWS` in Vercel Dashboard
- ✅ **Local `.env`**: Keep them in `.env.local` for local development
- ✅ **Both work**: Local `.env` for dev, Vercel env vars for production
- ❌ **Don't hardcode**: Never commit secrets to git

