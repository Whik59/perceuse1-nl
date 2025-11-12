# Quick Start: Deploy to Cloudflare Pages (Free!)

Since you already have code on GitHub, here's the fastest way to deploy:

## 🚀 3-Step Setup (5 minutes)

### Step 1: Enable Static Export

Uncomment this line in `next.config.ts`:
```typescript
output: 'export', // Enable static export
```

### Step 2: Connect to Cloudflare Pages

1. Go to [dash.cloudflare.com](https://dash.cloudflare.com) → **Pages**
2. Click **Create a project** → **Connect to Git**
3. Select your GitHub repository
4. Build settings:
   - **Framework preset**: Next.js (Static HTML Export)
   - **Build command**: `npm run build:static`
   - **Build output directory**: `out`
5. Click **Save and Deploy**

### Step 3: Done! 🎉

Your site is now live on Cloudflare Pages with:
- ✅ Global CDN (300+ locations)
- ✅ Unlimited bandwidth
- ✅ Free SSL
- ✅ Auto-deploy on every push

---

## Cost Comparison

| Solution | Monthly Cost (1000 sites) |
|----------|---------------------------|
| **Vercel** | $60,000 |
| **Cloudflare Pages** | **$0** ✅ |

---

## For 1000 Sites

### Option A: One Repo → Multiple Cloudflare Projects
- Create 1000 Cloudflare Pages projects
- Each connects to the same GitHub repo
- Each has its own domain
- **Cost**: $0/month total

### Option B: Multi-Tenant (Recommended)
- One Cloudflare Pages project
- Domain-based routing
- Shared codebase, different data per domain
- **Cost**: $0/month total

---

## What I've Set Up For You

✅ **Export script**: `scripts/export-static-data.js` - Copies JSON to `/public/data/`
✅ **Build script**: `npm run build:static` - Exports data + builds static site
✅ **GitHub Actions**: `.github/workflows/deploy-cloudflare.yml` - Auto-deploy workflow
✅ **Next.js config**: Ready for static export (just uncomment `output: 'export'`)

---

## Next Steps

1. **Test locally**: 
   ```bash
   npm run build:static
   # Check /out folder is created
   ```

2. **Connect to Cloudflare**:
   - Sign up at cloudflare.com
   - Connect GitHub repo
   - Deploy!

3. **Scale to 1000 sites**:
   - Same process, different domains
   - All free!

**Total time**: 5 minutes
**Cost**: $0/month
**Result**: Production-ready static site with global CDN

