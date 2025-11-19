import { getProducts } from '../../lib/getProducts';
import { getCategories } from '../../lib/getCategories';
import { getLocalizedSiteConfig } from '../../lib/utils';
import { MetadataRoute } from 'next';

// Required for static export
export const dynamic = 'force-static';

// Get BASE_URL from common.json siteConfig
const getBaseUrl = () => {
  const siteConfig = getLocalizedSiteConfig();
  return siteConfig.site.url;
};

const BASE_URL = getBaseUrl();

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  // 1. Get all published products and categories
  const products = getProducts();
  const categories = await getCategories();

  // 2. Create sitemap entries for products
  const productEntries: MetadataRoute.Sitemap = products.map((product) => ({
    url: `${BASE_URL}/product/${product.slug}`,
    lastModified: product.updatedAt ? new Date(product.updatedAt) : new Date(),
    changeFrequency: 'monthly',
    priority: 0.7,
  }));

  // 3. Create sitemap entries for categories
  const categoryEntries: MetadataRoute.Sitemap = categories.map((category) => ({
    url: `${BASE_URL}/category/${category.slug}`,
    lastModified: new Date(), // Categories don't have an updatedAt yet, so we use current date
    changeFrequency: 'weekly',
    priority: 0.8,
  }));

  // 4. Add static pages
  const staticEntries: MetadataRoute.Sitemap = [
    {
      url: BASE_URL,
      lastModified: new Date(),
      changeFrequency: 'daily',
      priority: 1.0,
    },
    {
      url: `${BASE_URL}/about`,
      changeFrequency: 'yearly',
      priority: 0.5,
    },
    // ... add other static pages here
  ];

  // 5. Combine and return
  return [...staticEntries, ...categoryEntries, ...productEntries];
}
