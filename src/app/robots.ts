import { MetadataRoute } from 'next';
import { getLocalizedSiteConfig } from '../../lib/utils';

// Required for static export
export const dynamic = 'force-static';

// Get BASE_URL from common.json siteConfig
const getBaseUrl = () => {
  const siteConfig = getLocalizedSiteConfig();
  return siteConfig.site.url;
};

const BASE_URL = getBaseUrl();

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      {
        userAgent: '*',
        allow: '/',
        disallow: [
          '/admin/',
          '/api/', // Be cautious with this, it can block helpful API routes if needed by client
          '/_next/',
          '/scripts/',
        ],
      },
    ],
    sitemap: `${BASE_URL}/sitemap.xml`,
  };
}
