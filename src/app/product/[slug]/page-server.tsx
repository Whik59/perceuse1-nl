import { notFound } from 'next/navigation';
import { getProductBySlug, getProducts } from '../../../../lib/getProducts';
import { getCategories } from '../../../../lib/getCategories';
import { generateProductSEO } from '../../../../lib/seo';
import { getLocalizedSiteConfig } from '../../../../lib/utils';
import { siteConfig } from '../../../../lib/config';
import type { Metadata } from 'next';
import ProductClient from './ProductClient';

interface ProductPageProps {
  params: {
    slug: string;
  };
}

// Generate dynamic metadata for product pages
export async function generateMetadata({ params }: ProductPageProps): Promise<Metadata> {
  const product = getProductBySlug(params.slug);
  
  // getProductBySlug now filters by publish status
  if (!product) {
    return {
      title: 'Produit non trouvé',
      description: 'Le produit demandé n\'a pas été trouvé.',
    };
  }
  
  // If publish is explicitly false, only show if publishAt makes it published
  if (product.publish === false) {
    if (!product.publishAt || new Date(product.publishAt) > new Date()) {
      return {
        title: 'Produit non trouvé',
        description: 'Le produit demandé n\'a pas été trouvé.',
      };
    }
  }
  
  // Filter: Only show products with more than minReviews reviews AND reviewAnalysis
  const reviewCount = product.amazonReviewCount || product.reviews?.totalReviews || 0;
  if (reviewCount <= siteConfig.products.minReviews || !product.reviewAnalysis) {
    return {
      title: 'Produit non trouvé',
      description: 'Le produit demandé n\'a pas été trouvé.',
    };
  }

  const localizedSiteConfig = getLocalizedSiteConfig();
  const seoData = generateProductSEO(product, localizedSiteConfig);
  
  return {
    title: seoData.title,
    description: seoData.description,
    keywords: seoData.keywords?.join(', '),
    openGraph: {
      title: seoData.title,
      description: seoData.description,
      url: seoData.canonical,
      siteName: localizedSiteConfig.site.name,
      images: [
        {
          url: seoData.ogImage || product.imagePaths[0],
          width: 1200,
          height: 630,
          alt: seoData.title,
        },
      ],
      locale: 'fr_FR',
      type: 'website',
    },
    twitter: {
      card: 'summary_large_image',
      title: seoData.title,
      description: seoData.description,
      images: [seoData.ogImage || product.imagePaths[0]],
    },
    alternates: {
      canonical: seoData.canonical,
    },
    other: {
      'application/ld+json': JSON.stringify(seoData.structuredData),
    },
  };
}

// Generate static params for all products
export async function generateStaticParams() {
  const products = getProducts(); // This now only returns published products
  
  return products.map((product) => ({
    slug: product.slug,
  }));
}

// Revalidate every 24 hours (86400 seconds)
export const revalidate = 86400;

const ProductPage = async ({ params }: ProductPageProps) => {
  const product = getProductBySlug(params.slug);
  
  // getProductBySlug now filters by publish status, but we double-check here
  // If publish is explicitly true, show it regardless of publishAt
  // If publish is false, check if publishAt makes it published
  if (!product) {
    notFound();
  }
  
  if (product.publish === false) {
    // If publish is false, only show if publishAt is set and in the past
    if (!product.publishAt || new Date(product.publishAt) > new Date()) {
      notFound();
    }
  }
  
  // Filter: Only show products with more than minReviews reviews AND reviewAnalysis (AI-generated reviews)
  const reviewCount = product.amazonReviewCount || product.reviews?.totalReviews || 0;
  if (reviewCount <= siteConfig.products.minReviews) {
    notFound(); // Product has ≤ minReviews reviews - don't show page
  }
  
  // Also check if reviewAnalysis exists (product was enhanced by AI)
  if (!product.reviewAnalysis) {
    notFound(); // No AI-generated review analysis - don't show page
  }

  const categories = await getCategories(true);
  
  return <ProductClient product={product} categories={categories} />;
};

export default ProductPage;
