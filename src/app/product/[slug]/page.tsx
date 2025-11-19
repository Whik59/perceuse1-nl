import { notFound } from 'next/navigation';
import fs from 'fs';
import path from 'path';
import { getProductBySlug, getProducts } from '../../../../lib/getProducts';
import { getCategories } from '../../../../lib/getCategories';
import { getStaticMdxContent } from '../../../../lib/getProductContent';
import { generateProductSEO } from '../../../../lib/seo';
import { getLocalizedSiteConfig } from '../../../../lib/utils';
import type { Metadata } from 'next';
import ProductClient from './ProductClient';

interface ProductPageProps {
  params: Promise<{
    slug: string;
  }>;
}

// Generate static params for all products
export async function generateStaticParams() {
  try {
    const products = getProducts();
    return products.map((product) => ({
      slug: product.slug,
    }));
  } catch (error) {
    console.error('Error generating static params for products:', error);
    return [];
  }
}

// Generate dynamic metadata for product pages
export async function generateMetadata({ params }: ProductPageProps): Promise<Metadata> {
  const { slug } = await params;
  
  // Load product from static API data file
  let product = null;
  try {
    const productPath = path.join(process.cwd(), 'public', 'api-data', 'products', 'by-slug', `${slug}.json`);
    if (fs.existsSync(productPath)) {
      const productData = JSON.parse(fs.readFileSync(productPath, 'utf8'));
      product = productData;
    } else {
      product = getProductBySlug(slug, false, false);
    }
  } catch (error) {
    product = getProductBySlug(slug, false, false);
  }
  
  if (!product) {
    return {
      title: 'Product not found',
      description: 'The requested product could not be found.',
    };
  }

  const siteConfig = getLocalizedSiteConfig();
  const seoData = generateProductSEO(product, siteConfig);
  
  return {
    title: seoData.title,
    description: seoData.description,
    keywords: seoData.keywords?.join(', '),
    openGraph: {
      title: seoData.title,
      description: seoData.description,
      url: seoData.canonical,
      siteName: siteConfig.site.name,
      images: [
        {
          url: seoData.ogImage || product.imagePaths?.[0] || '/default-product.jpg',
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
      images: [seoData.ogImage || product.imagePaths?.[0] || '/default-product.jpg'],
    },
    alternates: {
      canonical: seoData.canonical,
    },
    other: {
      'application/ld+json': JSON.stringify(seoData.structuredData),
    },
  };
}

// Revalidate every 24 hours (86400 seconds)
export const revalidate = 86400;

const ProductPage = async ({ params }: ProductPageProps) => {
  const { slug } = await params;
  
  // Load product from static API data file
  let product = null;
  try {
    const productPath = path.join(process.cwd(), 'public', 'api-data', 'products', 'by-slug', `${slug}.json`);
    
    if (fs.existsSync(productPath)) {
      const productData = JSON.parse(fs.readFileSync(productPath, 'utf8'));
      product = productData;
    } else {
      // Fallback to getProductBySlug for local development
      product = getProductBySlug(slug, false, false);
    }
  } catch (error) {
    console.error('Error loading product:', error);
    // Fallback to getProductBySlug
    product = getProductBySlug(slug, false, false);
  }
  
  if (!product) {
    notFound();
  }
  
  // Load all categories for navigation
  const categories = await getCategories(true);

  // Load product content (MDX) from static files
  let productContent = null;
  try {
    productContent = await getStaticMdxContent(slug);
  } catch (error) {
    // Product content is optional, continue without it
  }

  // Load related products from static files
  let relatedProducts = [];
  if (product.categoryIds && product.categoryIds.length > 0) {
    try {
      const primaryCategoryId = product.categoryIds[0];
      const relatedPath = path.join(process.cwd(), 'public', 'api-data', 'products', 'by-category', `${primaryCategoryId}.json`);
      
      if (fs.existsSync(relatedPath)) {
        const categoryProducts = JSON.parse(fs.readFileSync(relatedPath, 'utf8'));
        // Filter out current product and limit to 4
        relatedProducts = categoryProducts
          .filter((p: any) => p.slug !== product.slug)
          .slice(0, 4);
      }
    } catch (error) {
      // Related products are optional, continue without them
    }
  }
  
  return (
    <ProductClient
      product={product}
      categories={categories}
      productContent={productContent}
      relatedProducts={relatedProducts}
    />
  );
};

export default ProductPage;
