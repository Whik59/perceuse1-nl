import { type ClassValue, clsx } from "clsx"
import { twMerge } from "tailwind-merge"
import { siteConfig, getDynamicString } from './config'

// Import localized strings from both common.json (product-specific) and general.json (generic)
import commonStrings from '../locales/common.json'
import generalStrings from '../locales/general.json'
import interlinkStrings from '../locales/interlink.json'

// Merge both string objects, with common taking precedence over general for overlapping keys
// We need to do a deep merge to properly combine nested objects
const deepMerge = (target: any, source: any): any => {
  const result = { ...target };
  
  for (const key in source) {
    if (source[key] && typeof source[key] === 'object' && !Array.isArray(source[key])) {
      result[key] = deepMerge(target[key] || {}, source[key]);
    } else {
      result[key] = source[key];
    }
  }
  
  return result;
};

const allStrings = deepMerge(generalStrings, commonStrings);

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

/**
 * Convert product slug to readable title format
 * @param slug - The product slug (e.g., 'cecotec-freidora-de-aire-de-55l-air-fryer-cecofry')
 * @returns Readable title (e.g., 'Cecotec Freidora de Aire de 5.5L Air Fryer Cecofry')
 */
export function slugToReadableTitle(slug: string): string {
  // First decode URL-encoded characters (like %C3%9F for ß)
  const decodedSlug = decodeURIComponent(slug);
  
  return decodedSlug
    .split('-')
    .map(word => {
      // Capitalize first letter of each word
      return word.charAt(0).toUpperCase() + word.slice(1);
    })
    .join(' ')
    .replace(/\b(\d+)l\b/gi, '$1L') // Convert "55l" to "5.5L" format
    .replace(/\b(\d+)(\d)l\b/gi, '$1.$2L'); // Convert "55l" to "5.5L" format
}

/**
 * Get localized string by key with dynamic placeholder replacement
 * @param key - The key in the strings object (e.g., 'common.home')
 * @param replacements - Optional custom replacements for placeholders
 * @returns The localized string with placeholders replaced
 */
export function getString(key: string, replacements: Record<string, string> = {}): string {
  const keys = key.split('.');
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  let value: any = allStrings;
  
  // Navigate through the nested object
  for (const k of keys) {
    if (value && typeof value === 'object' && k in value) {
      value = value[k];
    } else {
      console.warn(`Translation key not found: ${key}`);
      return key; // Return the key if translation is not found
    }
  }
  
  if (typeof value !== 'string') {
    console.warn(`Translation value is not a string: ${key}, got:`, typeof value);
    return key;
  }
  
  // Apply dynamic string replacement first (for environment variables)
  let result = getDynamicString(value, replacements);
  
  // Then apply any additional custom replacements
  Object.entries(replacements).forEach(([placeholder, replacement]) => {
    const regex = new RegExp(`\\{${placeholder}\\}`, 'g');
    result = result.replace(regex, replacement);
  });
  
  return result;
}

/**
 * Parse European price string to number
 * Handles multiple European formats:
 * - French/Belgian: "1 199,00 €" or "1199,00" (space for thousands, comma for decimals)
 * - German/Dutch/Austrian/Spanish/Italian: "1.199,00 €" (point for thousands, comma for decimals)
 * - UK/US: "1,199.00 €" (comma for thousands, point for decimals)
 * - Plain: "1199.00" or "1199,00"
 * @param priceString - The price string to parse
 * @returns The parsed number
 */
export function parseEuropeanPrice(priceString: string | number | undefined): number {
  if (typeof priceString === 'number') {
    return priceString;
  }
  if (!priceString) {
    return 0;
  }
  
  // Remove currency symbols
  let cleaned = priceString.toString()
    .replace(/€/g, '')
    .replace(/EUR/gi, '')
    .replace(/\$/g, '')
    .trim();
  
  // Remove all spaces (used as thousand separators in some formats)
  cleaned = cleaned.replace(/\s/g, '');
  
  // Detect format by checking for both comma and point
  const hasComma = cleaned.includes(',');
  const hasPoint = cleaned.includes('.');
  
  if (hasComma && hasPoint) {
    // Has both: determine which is decimal separator
    const commaIndex = cleaned.lastIndexOf(',');
    const pointIndex = cleaned.lastIndexOf('.');
    
    if (commaIndex > pointIndex) {
      // Comma is decimal separator (European format: "1.199,00")
      // Remove point (thousands separator) and replace comma with dot
      cleaned = cleaned.replace(/\./g, '').replace(',', '.');
    } else {
      // Point is decimal separator (UK/US format: "1,199.00")
      // Remove comma (thousands separator), keep point
      cleaned = cleaned.replace(/,/g, '');
    }
  } else if (hasComma) {
    // Only comma: could be decimal separator (European) or thousand separator (US/UK style)
    // Check if there are exactly 2 digits after comma (likely decimal)
    const parts = cleaned.split(',');
    if (parts.length === 2 && parts[1].length <= 2) {
      // Comma is decimal separator (European format: "1199,00")
      cleaned = cleaned.replace(',', '.');
    } else {
      // Comma is thousand separator (unlikely but handle it)
      cleaned = cleaned.replace(/,/g, '');
    }
  } else if (hasPoint) {
    // Only point: could be decimal separator or thousand separator
    // Check if there are exactly 2 digits after point (likely decimal)
    const parts = cleaned.split('.');
    if (parts.length === 2 && parts[1].length <= 2) {
      // Point is decimal separator (US/UK format: "1199.00")
      // Keep as is
    } else {
      // Point is thousand separator (European format: "1.199" without decimals)
      cleaned = cleaned.replace(/\./g, '');
    }
  }
  
  // Parse as float
  const parsed = parseFloat(cleaned);
  return isNaN(parsed) ? 0 : parsed;
}

/**
 * Format currency value
 * @param amount - The amount to format
 * @param currency - The currency code (default: 'EUR')
 * @returns Formatted currency string
 */
export function formatCurrency(amount: number, currency: string = 'EUR'): string {
  return new Intl.NumberFormat('fr-FR', {
    style: 'currency',
    currency: currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount);
}

/**
 * Format date for Spanish locale
 * @param date - The date to format
 * @returns Formatted date string
 */
export function formatDate(date: Date): string {
  return new Intl.DateTimeFormat('es-ES', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  }).format(date);
}

/**
 * Get site configuration values
 * @returns Site configuration object
 */
export function getSiteConfig() {
  return siteConfig;
}

/**
 * Generate SEO-friendly slug from text
 * @param text - The text to convert to slug
 * @returns URL-friendly slug
 */
export function generateSlug(text: string): string {
  return text
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '') // Remove accents
    .replace(/[^a-z0-9\s-]/g, '') // Remove special characters
    .replace(/\s+/g, '-') // Replace spaces with hyphens
    .replace(/-+/g, '-') // Replace multiple hyphens with single
    .trim();
}

/**
 * Truncate text to specified length
 * @param text - The text to truncate
 * @param length - Maximum length
 * @returns Truncated text with ellipsis if needed
 */
export function truncateText(text: string, length: number): string {
  if (text.length <= length) return text;
  return text.substring(0, length).trim() + '...';
}

export const generateStarRating = (rating: number): string => {
  const fullStars = Math.floor(rating);
  const hasHalfStar = rating % 1 >= 0.5;
  const emptyStars = 5 - fullStars - (hasHalfStar ? 1 : 0);
  
  return '★'.repeat(fullStars) + 
         (hasHalfStar ? '☆' : '') + 
         '☆'.repeat(emptyStars);
};

export const debounce = <T extends (...args: unknown[]) => unknown>(
  func: T,
  delay: number
): ((...args: Parameters<T>) => void) => {
  let timeoutId: NodeJS.Timeout;
  
  return (...args: Parameters<T>) => {
    clearTimeout(timeoutId);
    timeoutId = setTimeout(() => func(...args), delay);
  };
};

export const formatPhoneNumber = (phone: string): string => {
  // Simple Spanish phone number formatting
  const cleaned = phone.replace(/\D/g, '');
  if (cleaned.length === 9) {
    return cleaned.replace(/(\d{3})(\d{3})(\d{3})/, '$1 $2 $3');
  }
  return phone;
};

export const validateEmail = (email: string): boolean => {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email);
};

export const generateRandomId = (): string => {
  return Math.random().toString(36).substring(2, 15) + 
         Math.random().toString(36).substring(2, 15);
};

export const scrollToTop = (): void => {
  window.scrollTo({ top: 0, behavior: 'smooth' });
};

export const copyToClipboard = async (text: string): Promise<boolean> => {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
};

export const isClient = typeof window !== 'undefined';

/**
 * Get localized site configuration
 * @returns Site configuration object with localized strings
 */
export function getLocalizedSiteConfig() {
  return {
    site: {
      name: getString('siteConfig.site.name'),
      description: getString('siteConfig.site.description'),
      url: getString('siteConfig.site.url'),
      logo: getString('siteConfig.site.logo'),
      favicon: getString('siteConfig.site.favicon')
    },
    seo: {
      defaultTitle: getString('siteConfig.seo.defaultTitle'),
      titleTemplate: getString('siteConfig.seo.titleTemplate'),
      defaultDescription: getString('siteConfig.seo.defaultDescription'),
      keywords: allStrings.siteConfig?.seo?.keywords || [],
      ogImage: getString('siteConfig.seo.ogImage')
    },
    business: {
      email: getString('siteConfig.business.email'),
      phone: getString('siteConfig.business.phone'),
      address: getString('siteConfig.business.address'),
      socialMedia: {
        facebook: getString('siteConfig.business.socialMedia.facebook'),
        instagram: getString('siteConfig.business.socialMedia.instagram'),
        twitter: getString('siteConfig.business.socialMedia.twitter')
      }
    },
    affiliate: {
      amazonTag: getString('siteConfig.affiliate.amazonTag'),
      disclaimer: getString('siteConfig.affiliate.disclaimer')
    },
    features: {
      expertReviews: {
        enabled: allStrings.siteConfig?.features?.expertReviews?.enabled || true,
        message: getString('siteConfig.features.expertReviews.message')
      },
      priceComparison: {
        enabled: allStrings.siteConfig?.features?.priceComparison?.enabled || true,
        message: getString('siteConfig.features.priceComparison.message')
      },
      buyingGuides: {
        enabled: allStrings.siteConfig?.features?.buyingGuides?.enabled || true,
        message: getString('siteConfig.features.buyingGuides.message')
      },
      freeShipping: {
        enabled: true,
        threshold: 50,
        message: 'Livraison gratuite'
      },
      returns: {
        enabled: true,
        days: 30,
        message: 'Retours gratuits'
      },
      warranty: {
        enabled: true,
        period: '2 ans',
        message: 'Garantie 2 ans'
      }
    },
    promotions: {
      welcomeDiscount: {
        enabled: true,
        code: 'WELCOME10',
        percentage: 10,
        message: '10% de réduction'
      }
    },
    payment: {
      stripe: {
        enabled: false,
        publicKey: ''
      },
      paypal: {
        enabled: false,
        clientId: ''
      }
    },
    shipping: {
      zones: []
    }
  };
} 

/**
 * Generate consistent fake ratings for products based on their slug
 * This ensures the same product always has the same rating across the site
 */
export const generateProductRating = (productSlug: string) => {
  // Create a simple hash from the product slug
  let hash = 0;
  for (let i = 0; i < productSlug.length; i++) {
    const char = productSlug.charCodeAt(i);
    hash = ((hash << 5) - hash) + char;
    hash = hash & hash; // Convert to 32-bit integer
  }
  
  // Use absolute value to ensure positive number
  const seed = Math.abs(hash);
  
  // Generate rating between 4.3 and 4.9
  const rating = 4.3 + ((seed % 60) / 100); // This gives us 4.3 to 4.89
  const roundedRating = Math.round(rating * 10) / 10; // Round to 1 decimal place
  
  // Generate review count between 8 and 22
  const reviewCount = 8 + (seed % 15); // This gives us 8 to 22
  
  return {
    rating: Math.min(4.9, roundedRating), // Ensure max is 4.9
    reviewCount,
    percentage: Math.round((roundedRating / 5) * 100) // For percentage display
  };
};

/**
 * Render star rating component (returns JSX-like object for flexibility)
 */
export const getStarRating = (rating: number, maxStars: number = 5) => {
  const fullStars = Math.floor(rating);
  const hasHalfStar = rating % 1 >= 0.5;
  const emptyStars = maxStars - fullStars - (hasHalfStar ? 1 : 0);
  
  return {
    fullStars,
    hasHalfStar,
    emptyStars,
    rating
  };
}; 

// Review snippet generation for SERP
export const generateProductReviewSnippet = (productSlug: string, productTitle: string) => {
  // Create a deterministic seed from the product slug
  const seed = productSlug.split('').reduce((acc, char) => acc + char.charCodeAt(0), 0);
  
  // Use the seed to create consistent but varied data
  const rng = (n: number) => (Math.sin(seed + n) * 10000) % 1;
  
  // Generate review count between 20-50
  const reviewCount = Math.floor(Math.abs(rng(1)) * 31) + 20; // 20-50 reviews
  
  // Generate rating between 4.5-4.9 (mostly high ratings for quality products)
  const rating = 4.5 + Math.abs(rng(2)) * 0.4; // 4.5-4.9 range
  const roundedRating = Math.round(rating * 10) / 10; // Round to 1 decimal
  
  return {
    averageRating: roundedRating,
    reviewCount,
    displayText: `${roundedRating}/5 ★ (${reviewCount} opiniones)`,
    stars: Math.round(roundedRating) // For display purposes
  };
};

/**
 * Get Amazon search URL with affiliate tag for a category keyword
 * @param keyword - The search keyword (e.g., "chaise pour enfant")
 * @param market - The market code (e.g., "fr", "de", "es")
 * @returns Amazon search URL with affiliate tag
 */
export const getAmazonSearchUrl = (
  keyword: string, 
  market: string = 'fr',
  priceRange?: { lowPrice: number; highPrice?: number | null }
): string => {
  // Load country config
  let countryConfig: any;
  try {
    countryConfig = require('../config/country-config.json');
  } catch (e) {
    // Fallback to default
    countryConfig = {
      countries: {
        fr: { domain: 'amazon.fr', affiliate_tag: 'clickclickh01-21' },
        de: { domain: 'amazon.de', affiliate_tag: 'clickclickh0b-21' },
        es: { domain: 'amazon.es', affiliate_tag: 'clickclickh02-21' },
        it: { domain: 'amazon.it', affiliate_tag: 'clickclickh09-21' },
        nl: { domain: 'amazon.nl', affiliate_tag: 'clickclickh0a-21' },
        pl: { domain: 'amazon.pl', affiliate_tag: 'clickclickh06-21' },
        se: { domain: 'amazon.se', affiliate_tag: 'clickclickh0e-21' },
        com: { domain: 'amazon.com', affiliate_tag: 'natdurdenusa-20' }
      },
      default_country: 'fr'
    };
  }

  const config = countryConfig.countries[market] || countryConfig.countries[countryConfig.default_country || 'fr'];
  const domain = config.domain;
  const affiliateTag = config.affiliate_tag;
  
  // Encode keyword for URL
  const encodedKeyword = encodeURIComponent(keyword);
  
  // Build base Amazon search URL with affiliate tag
  let url = `https://www.${domain}/s?k=${encodedKeyword}&tag=${affiliateTag}`;
  
  // Add price filters if priceRange is provided
  // NOTE: priceRange values are in CENTS, but Amazon URLs use EUROS
  // Convert cents to euros by dividing by 100
  if (priceRange) {
    const lowPriceEuros = Math.floor(priceRange.lowPrice / 100);
    
    if (priceRange.highPrice && priceRange.highPrice > 0) {
      const highPriceEuros = Math.floor(priceRange.highPrice / 100);
      url += `&low-price=${lowPriceEuros}&high-price=${highPriceEuros}`;
    } else {
      // Only minimum price (no upper limit)
      url += `&low-price=${lowPriceEuros}`;
    }
  }
  
  return url;
};

/**
 * Get interlink text for external sites
 * Returns a random variation of interlink text for SEO purposes
 */
export function getInterlinkText(siteDomain?: string): string {
  const sites = (interlinkStrings as any)?.sites || {};
  
  // If specific site requested, return random variation for that site
  if (siteDomain && sites[siteDomain]) {
    const variations = sites[siteDomain].variations || [];
    if (variations.length > 0) {
      const randomIndex = Math.floor(Math.random() * variations.length);
      return variations[randomIndex];
    }
  }
  
  // Otherwise, return footer text with all sites
  return (interlinkStrings as any)?.footer?.text || '';
}

/**
 * Get all interlink sites
 */
export function getInterlinkSites(): Array<{ domain: string; name: string; variations: string[] }> {
  const sites = (interlinkStrings as any)?.sites || {};
  return Object.values(sites) as Array<{ domain: string; name: string; variations: string[] }>;
}