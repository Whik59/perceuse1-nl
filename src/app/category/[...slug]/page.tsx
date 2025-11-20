import { notFound } from 'next/navigation';
import fs from 'fs';
import path from 'path';
import { getCategoryBySlug, getCategories } from '../../../../lib/getCategories';
import { getProducts } from '../../../../lib/getProducts';
import { CategoryContent } from '../../../../lib/getCategoryContent';
import CategoryClient from './CategoryClient';

interface CategoryPageProps {
  params: Promise<{
    slug: string[];
  }>;
}

// Generate static params for all categories
export async function generateStaticParams() {
  console.log('🔍 [DEBUG] generateStaticParams - Starting...');
  try {
    const categories = await getCategories(true);
    console.log('🔍 [DEBUG] generateStaticParams - Found', categories.length, 'categories');
    
    const params = categories.map((category) => {
      const slugArray = category.slug.split('/');
      console.log('🔍 [DEBUG] generateStaticParams - Category:', category.name, 'slug:', category.slug, 'split:', slugArray);
      return {
        slug: slugArray,
      };
    });
    
    console.log('🔍 [DEBUG] generateStaticParams - Generated', params.length, 'static params');
    return params;
  } catch (error) {
    console.error('🔍 [DEBUG] generateStaticParams - Error:', error);
    return [];
  }
}

// Revalidate every 24 hours (86400 seconds)
export const revalidate = 86400;

const CategoryPage = async ({ params }: CategoryPageProps) => {
  const { slug } = await params;
  const fullSlug = slug.join('/');
  
  console.log('🔍 [DEBUG] CategoryPage - Full slug:', fullSlug);
  
  const category = getCategoryBySlug(fullSlug);
  
  if (!category) {
    console.log('🔍 [DEBUG] CategoryPage - Category not found for slug:', fullSlug);
    notFound();
  }
  
  console.log('🔍 [DEBUG] CategoryPage - Found category:', category.name, 'ID:', category.categoryId);
  
  // Load all categories for navigation
  const categories = await getCategories(true);
  console.log('🔍 [DEBUG] CategoryPage - Loaded', categories.length, 'categories');
  
  // Load products for this category
  const allProducts = getProducts();
  console.log('🔍 [DEBUG] CategoryPage - Loaded', allProducts.length, 'products');
  
  // Filter products by category
  const categoryIdsToLoad: number[] = [];
  if (category.level === 0) {
    // Main category - get all subcategories
    const subcategories = categories.filter(cat => cat.parentCategoryId === category.categoryId);
    subcategories.forEach(subcat => {
      if (subcat.categoryId) {
        categoryIdsToLoad.push(subcat.categoryId);
      }
    });
  } else {
    // Subcategory - only this category
    if (category.categoryId) {
      categoryIdsToLoad.push(category.categoryId);
    }
  }
  
  console.log('🔍 [DEBUG] CategoryPage - Category IDs to load:', categoryIdsToLoad);
  
  const categoryProducts = allProducts.filter(product => 
    product.categoryIds?.some(catId => categoryIdsToLoad.includes(catId))
  );
  console.log('🔍 [DEBUG] CategoryPage - Found', categoryProducts.length, 'products for category');
  if (categoryProducts.length === 0) {
    console.log('🔍 [DEBUG] CategoryPage - No products matched. Sample product data:', allProducts[0] ? {
      slug: allProducts[0].slug,
      categoryIds: allProducts[0].categoryIds,
    } : 'No products available.');
  } else {
    console.log('🔍 [DEBUG] CategoryPage - First product sample:', {
      slug: categoryProducts[0].slug,
      categoryIds: categoryProducts[0].categoryIds,
    });
  }
  
  // Load category content from static files
  let categoryContent: CategoryContent | null = null;
  try {
    console.log('🔍 [DEBUG] CategoryPage - Loading category content for:', fullSlug);
    
    // Try public/api-data/category-content first (for static export)
    const publicContentPath = path.join(process.cwd(), 'public', 'api-data', 'category-content', `${fullSlug}.json`);
    console.log('🔍 [DEBUG] CategoryPage - Looking for content file at:', publicContentPath);
    
    let contentData = null;
    if (fs.existsSync(publicContentPath)) {
      contentData = JSON.parse(fs.readFileSync(publicContentPath, 'utf8'));
      console.log('🔍 [DEBUG] CategoryPage - Found content in public/api-data');
    } else {
      // Fallback: Try data/categories/<id>.json (for localhost)
      if (category.categoryId) {
        const dataContentPath = path.join(process.cwd(), 'data', 'categories', `${category.categoryId}.json`);
        console.log('🔍 [DEBUG] CategoryPage - Trying fallback path:', dataContentPath);
        
        if (fs.existsSync(dataContentPath)) {
          const categoryData = JSON.parse(fs.readFileSync(dataContentPath, 'utf8'));
          // Format as expected by CategoryPage
          contentData = {
            content: {
              slug: categoryData.slug,
              title: categoryData.seo?.title || categoryData.categoryNameCanonical || categoryData.name || '',
              description: categoryData.description || '',
              keywords: categoryData.seo?.keywords || [],
              seoTitle: categoryData.seo?.title || categoryData.categoryNameCanonical || categoryData.name || '',
              source: categoryData.content,
              faq: categoryData.faq || [],
              top3Products: categoryData.top3Products || null,
              subcategoryComparison: categoryData.subcategoryComparison || null,
              buyingGuide: categoryData.buyingGuide || null,
              comparisonTable: categoryData.comparisonTable || null,
              internalLinks: categoryData.internalLinks || []
            }
          };
          console.log('🔍 [DEBUG] CategoryPage - Found content in data/categories');
        }
      }
    }
    
    if (contentData?.content) {
      categoryContent = contentData.content;
      console.log('🔍 [DEBUG] CategoryPage - Loaded category content, has top3Products:', !!categoryContent?.top3Products);
    } else {
      console.log('🔍 [DEBUG] CategoryPage - Category content not found or has no content field');
    }
  } catch (error) {
    console.log('🔍 [DEBUG] CategoryPage - Error loading category content:', error);
    // Category content is optional, continue without it
  }
  
  return (
    <CategoryClient
      category={category}
      categories={categories}
      categoryContent={categoryContent}
      categoryProducts={categoryProducts}
    />
  );
};

export default CategoryPage;
