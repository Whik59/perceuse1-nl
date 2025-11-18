import { Product, Category, SiteConfig } from './types';
import { generateProductReviewSnippet, getLocalizedSiteConfig, getString } from './utils';

export interface SEOProps {
  title: string;
  description: string;
  keywords?: string[];
  canonical?: string;
  ogImage?: string;
  ogType?: 'website' | 'product' | 'article';
  structuredData?: object;
}

// Get localized site configuration
const getSiteConfig = () => getLocalizedSiteConfig();

// Get site name from environment variable with fallback
const getSiteName = () => {
  const config = getSiteConfig();
  return process.env.SITE_NAME || process.env.NEXT_PUBLIC_SITE_NAME || config.site.name;
};

export const generateProductSEO = (product: Product, siteConfig?: SiteConfig): SEOProps => {
  const config = siteConfig || getSiteConfig();
  const siteName = getSiteName();
  
  // Get locale to determine title format
  let locale = 'it'; // default
  try {
    const language = getString('siteConfig.language');
    locale = language === 'it' ? 'it' : language === 'de' ? 'de' : 'it';
  } catch (e) {
    // Fallback to detecting from site name if getString fails
    locale = config.site.name.toLowerCase().includes('asciugacapelli') ? 'it' : 
             config.site.name.toLowerCase().includes('kopfhoerer') ? 'de' :
             config.site.name.toLowerCase().includes('airfryer') ? 'de' : 'it';
  }
  
  // Create descriptive title if seo.title doesn't already include review/test info
  let title = product.seo.title;
  if (!title || (!title.toLowerCase().includes('test') && !title.toLowerCase().includes('recensione') && !title.toLowerCase().includes('review'))) {
    const titleSuffix = locale === 'it' ? ' - Test, Recensione e Prezzo 2025' :
                        locale === 'de' ? ' - Test, Bewertung und Preis 2025' :
                        ' - Test, Review and Price 2025';
    title = `${product.title}${titleSuffix} | ${siteName}`;
  } else {
    // If seo.title exists but doesn't include site name, add it
    if (!title.includes('|')) {
      title = `${title} | ${siteName}`;
    }
  }
  
  const description = product.seo.description || product.shortDescription;
  const canonical = `${config.site.url}/product/${product.slug}`;
  const ogImage = product.seo.ogImage || product.imagePaths[0];

  // Generate review snippet for this product
  const reviewSnippet = generateProductReviewSnippet(product.slug, product.title);

  const structuredData = {
    "@context": "https://schema.org",
    "@type": "Product",
    "name": product.title,
    "description": product.shortDescription,
    "image": product.imagePaths,
    "sku": product.productId.toString(),
    "brand": {
      "@type": "Brand",
      "name": siteName
    },
    "offers": {
      "@type": "Offer",
      "price": product.basePrice.toString(),
      "priceCurrency": "EUR",
      "availability": "https://schema.org/InStock",
      "seller": {
        "@type": "Organization",
        "name": siteName
      }
    },
    "aggregateRating": {
      "@type": "AggregateRating",
      "ratingValue": reviewSnippet.averageRating.toString(),
      "reviewCount": reviewSnippet.reviewCount.toString(),
      "bestRating": "5",
      "worstRating": "1"
    },
    "review": []
  };

  return {
    title,
    description,
    keywords: product.seo.keywords,
    canonical,
    ogImage,
    ogType: 'product',
    structuredData
  };
};

export const generateCategorySEO = (category: Category, siteConfig?: SiteConfig): SEOProps => {
  const config = siteConfig || getSiteConfig();
  const siteName = getSiteName();
  
  console.log('🔍 [DEBUG] generateCategorySEO - category.seo:', category.seo);
  console.log('🔍 [DEBUG] generateCategorySEO - category.seo?.title:', category.seo?.title);
  console.log('🔍 [DEBUG] generateCategorySEO - category.categoryNameCanonical:', category.categoryNameCanonical);
  
  // Get locale to determine title format
  let locale = 'it'; // default
  try {
    const language = getString('siteConfig.language');
    locale = language === 'it' ? 'it' : language === 'de' ? 'de' : 'it';
  } catch (e) {
    // Fallback to detecting from site name if getString fails
    locale = config.site.name.toLowerCase().includes('asciugacapelli') ? 'it' : 
             config.site.name.toLowerCase().includes('kopfhoerer') ? 'de' :
             config.site.name.toLowerCase().includes('airfryer') ? 'de' : 'it';
  }
  
  console.log('🔍 [DEBUG] generateCategorySEO - locale:', locale);
  console.log('🔍 [DEBUG] generateCategorySEO - siteName:', siteName);
  
  // Prioritize SEO title from category JSON file if it exists
  let title = category.seo?.title;
  
  if (title) {
    console.log('🔍 [DEBUG] generateCategorySEO - Using SEO title from JSON:', title);
    // If seo.title exists from JSON file, use it and add site name if missing
    if (!title.includes('|')) {
      title = `${title} | ${siteName}`;
      console.log('🔍 [DEBUG] generateCategorySEO - Added site name, new title:', title);
    }
  } else {
    console.log('🔍 [DEBUG] generateCategorySEO - No SEO title found, creating fallback');
    // Only create fallback title if no seo.title exists in JSON file
    const titleSuffix = locale === 'it' ? ' - Recensioni e Test 2025' :
                        locale === 'de' ? ' - Bewertungen und Tests 2025' :
                        ' - Reviews and Tests 2025';
    title = `${category.categoryNameCanonical}${titleSuffix} | ${siteName}`;
    console.log('🔍 [DEBUG] generateCategorySEO - Fallback title:', title);
  }
  
  const description = category.seo?.description || category.description || 
                      (locale === 'it' ? `Scopri i migliori ${category.categoryNameCanonical}` :
                       locale === 'de' ? `Entdecken Sie die besten ${category.categoryNameCanonical}` :
                       `Discover the best ${category.categoryNameCanonical}`);
  const canonical = `${config.site.url}/category/${category.slug}`;
  const ogImage = '/default-category.jpg';

  const structuredData = {
    "@context": "https://schema.org",
    "@type": "CollectionPage",
    "name": category.categoryNameCanonical,
    "description": category.description,
    "url": canonical
  };

  return {
    title,
    description,
    keywords: category.seo?.keywords || [],
    canonical,
    ogImage,
    ogType: 'website',
    structuredData
  };
};

export const generateHomepageSEO = (siteConfig?: SiteConfig): SEOProps => {
  const config = siteConfig || getSiteConfig();
  const siteName = getSiteName();
  
  // Use metadata.title from common.json instead of siteConfig.seo.defaultTitle
  // This ensures homepage uses the correct title while categories/products use their own
  const homepageTitle = getString("metadata.title");
  const homepageDescription = getString("metadata.description");
  
  const structuredData = {
    "@context": "https://schema.org",
    "@type": "WebSite",
    "name": siteName,
    "description": config.site.description,
    "url": config.site.url,
    "potentialAction": {
      "@type": "SearchAction",
      "target": `${config.site.url}/search?q={search_term_string}`,
      "query-input": "required name=search_term_string"
    }
  };

  return {
    title: homepageTitle,
    description: homepageDescription || config.seo.defaultDescription,
    keywords: config.seo.keywords,
    canonical: config.site.url,
    ogImage: config.seo.ogImage,
    ogType: 'website',
    structuredData
  };
};

export const generateBreadcrumbStructuredData = (breadcrumbs: { name: string; url: string }[]) => {
  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    "itemListElement": breadcrumbs.map((crumb, index) => ({
      "@type": "ListItem",
      "position": index + 1,
      "name": crumb.name,
      "item": crumb.url
    }))
  };
};

export const formatPrice = (price: number): string => {
  return new Intl.NumberFormat('fr-FR', {
    style: 'currency',
    currency: 'EUR',
    minimumFractionDigits: 2
  }).format(price);
};

export const calculateSalePrice = (originalPrice: number, salePercentage: number): number => {
  return originalPrice * (1 - salePercentage / 100);
};

export const isLowStock = (stock: number, threshold: number): boolean => {
  return stock <= threshold && stock > 0;
};

export const getStockStatus = (stock: number, threshold: number): 'in-stock' | 'low-stock' | 'out-of-stock' => {
  if (stock === 0) return 'out-of-stock';
  if (stock <= threshold) return 'low-stock';
  return 'in-stock';
}; 