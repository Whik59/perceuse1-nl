// Cloudflare Pages Function for /api/categories
// This is a fallback if Next.js API routes don't work in static export
// Note: Cloudflare Workers don't support fs.readFileSync
// Consider using KV storage or R2 for data storage

export async function onRequest(context: any) {
  // For now, return a placeholder
  // In production, you should:
  // 1. Store categories.json in Cloudflare KV or R2
  // 2. Load from storage here
  // 3. Or pre-generate at build time and serve as static JSON
  
  return new Response(
    JSON.stringify({ 
      error: 'Categories API needs to be migrated to Cloudflare KV/R2',
      message: 'Consider pre-generating categories at build time'
    }),
    {
      status: 200,
      headers: {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
      },
    }
  );
}

