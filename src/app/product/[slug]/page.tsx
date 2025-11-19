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
  console.log('🔍 [DEBUG] generateStaticParams (products) - Starting...');
  try {
    const products = getProducts();
    console.log('🔍 [DEBUG] generateStaticParams (products) - Found', products.length, 'products');
    
    const params = products.map((product) => {
      console.log('🔍 [DEBUG] generateStaticParams (products) - Product:', product.title, 'slug:', product.slug);
      return {
        slug: product.slug,
      };
    });
    
    console.log('🔍 [DEBUG] generateStaticParams (products) - Generated', params.length, 'static params');
    return params;
  } catch (error) {
    console.error('🔍 [DEBUG] generateStaticParams (products) - Error:', error);
    return [];
  }
}

// Generate dynamic metadata for product pages
export async function generateMetadata({ params }: ProductPageProps): Promise<Metadata> {
  const { slug } = await params;
  console.log('🔍 [DEBUG] generateMetadata (product) - Slug:', slug);
  
  const product = getProductBySlug(slug, false, false);
  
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
  
  console.log('🔍 [DEBUG] ProductPage - Slug:', slug);
  
  const product = getProductBySlug(slug, false, false);
  
  if (!product) {
    console.log('🔍 [DEBUG] ProductPage - Product not found for slug:', slug);
    notFound();
  }
  
  console.log('🔍 [DEBUG] ProductPage - Found product:', product.title, 'ID:', product.productId);
  
  // Load all categories for navigation
  const categories = await getCategories(true);
  console.log('🔍 [DEBUG] ProductPage - Loaded', categories.length, 'categories');
  
  // Load product content (MDX) from static files
  let productContent = null;
  try {
    console.log('🔍 [DEBUG] ProductPage - Loading product content for:', slug);
    productContent = await getStaticMdxContent(slug);
    if (productContent) {
      console.log('🔍 [DEBUG] ProductPage - Loaded product content');
    } else {
      console.log('🔍 [DEBUG] ProductPage - No product content found');
    }
  } catch (error) {
    console.log('🔍 [DEBUG] ProductPage - Error loading product content:', error);
    // Product content is optional, continue without it
  }
  
  // Load related products from static files
  let relatedProducts = [];
  if (product.categoryIds && product.categoryIds.length > 0) {
    try {
      const primaryCategoryId = product.categoryIds[0];
      console.log('🔍 [DEBUG] ProductPage - Loading related products for category:', primaryCategoryId);
      const relatedPath = path.join(process.cwd(), 'public', 'api-data', 'products', 'by-category', `${primaryCategoryId}.json`);
      
      if (fs.existsSync(relatedPath)) {
        const categoryProducts = JSON.parse(fs.readFileSync(relatedPath, 'utf8'));
        // Filter out current product and limit to 4
        relatedProducts = categoryProducts
          .filter((p: any) => p.slug !== product.slug)
          .slice(0, 4);
        console.log('🔍 [DEBUG] ProductPage - Found', relatedProducts.length, 'related products');
      } else {
        console.log('🔍 [DEBUG] ProductPage - Related products file not found at:', relatedPath);
      }
    } catch (error) {
      console.log('🔍 [DEBUG] ProductPage - Error loading related products:', error);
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
