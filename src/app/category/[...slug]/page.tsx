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
  
  const categoryProducts = allProducts.filter(product => 
    product.categoryIds?.some(catId => categoryIdsToLoad.includes(catId))
  );
  console.log('🔍 [DEBUG] CategoryPage - Found', categoryProducts.length, 'products for category');
  
  // Load category content from static files
  let categoryContent: CategoryContent | null = null;
  try {
    console.log('🔍 [DEBUG] CategoryPage - Loading category content for:', fullSlug);
    const contentPath = path.join(process.cwd(), 'public', 'api-data', 'category-content', `${fullSlug}.json`);
    
    if (fs.existsSync(contentPath)) {
      const contentData = JSON.parse(fs.readFileSync(contentPath, 'utf8'));
      if (contentData?.content) {
        categoryContent = contentData.content;
        console.log('🔍 [DEBUG] CategoryPage - Loaded category content, has top3Products:', !!categoryContent?.top3Products);
      } else {
        console.log('🔍 [DEBUG] CategoryPage - Category content file exists but has no content field');
      }
    } else {
      console.log('🔍 [DEBUG] CategoryPage - Category content file not found at:', contentPath);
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
