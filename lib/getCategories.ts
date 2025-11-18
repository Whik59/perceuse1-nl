import fs from 'fs';
import path from 'path';
import { Category, SubCategory } from './types';
import { memoryCache, CACHE_KEYS } from './cache';

const categoriesFilePath = path.join(process.cwd(), 'data/categories.json');

// Publishing is unconditional now; this helper remains for compatibility
const isPublished = () => true;

export const getCategories = async (includeUnpublished = false): Promise<Category[]> => {
  // Check cache first (reduces CPU significantly)
  const cached = memoryCache.get<Category[]>(CACHE_KEYS.CATEGORIES_LIST);
  if (cached) {
    // Filter cached results if not including unpublished
    if (includeUnpublished) {
      return cached;
    }
    return cached.filter(isPublished);
  }

  try {
    const fileContents = await fs.promises.readFile(categoriesFilePath, 'utf8');
    const rawCategories = JSON.parse(fileContents);
    
    if (!Array.isArray(rawCategories)) {
      console.error('Error: categories.json is not a valid array.');
      return [];
    }

    // Transform the new structure to be compatible with existing code
    const categories: Category[] = [];
    let categoryIdCounter = 1;

    rawCategories.forEach((rawCategory) => {
      // Create main category
      const mainCategory: Category = {
        categoryId: categoryIdCounter++,
        categoryNameCanonical: rawCategory.name,
        parentCategoryId: null,
        slug: rawCategory.slug,
        level: 0,
        description: rawCategory.description,
        name: rawCategory.name,
        subcategories: rawCategory.subcategories || [],
      };

      categories.push(mainCategory);

      // Create subcategories if they exist
      if (rawCategory.subcategories && Array.isArray(rawCategory.subcategories)) {
        rawCategory.subcategories.forEach((subcat: any) => {
          const subcategory: Category = {
            categoryId: categoryIdCounter++,
            categoryNameCanonical: subcat.name,
            parentCategoryId: mainCategory.categoryId,
            slug: `${rawCategory.slug}/${subcat.slug}`, // Hierarchical slug
            level: 1,
            description: subcat.description,
            name: subcat.name,
          };
          categories.push(subcategory);
        });
      }
    });

    // Cache the result for 10 minutes
    memoryCache.set(CACHE_KEYS.CATEGORIES_LIST, categories, 10 * 60 * 1000);

    if (includeUnpublished) {
      return categories;
    }
    return categories.filter(() => isPublished());
  } catch (error) {
    console.error('Error fetching categories:', error);
    return []; // Return empty array on error
  }
};

export const getCategoryBySlug = (slug: string, includeUnpublished = false): Category | null => {
  // Check cache first
  const cacheKey = CACHE_KEYS.CATEGORY_BY_SLUG(slug);
  const cached = memoryCache.get<Category>(cacheKey);
  if (cached) {
    console.log('🔍 [DEBUG] getCategoryBySlug - Found in cache');
    console.log('🔍 [DEBUG] getCategoryBySlug - Cached category.seo:', cached.seo);
    console.log('🔍 [DEBUG] getCategoryBySlug - Cached category.seo?.title:', cached.seo?.title);
    
    // If cached category doesn't have SEO data, reload it (cache might be stale)
    if (!cached.seo || !cached.seo.title) {
      console.log('🔍 [DEBUG] getCategoryBySlug - Cached category missing SEO data, reloading...');
      // Clear cache and continue to reload
      memoryCache.delete(cacheKey);
    } else {
    // Check publish status if not including unpublished
      if (!includeUnpublished && !isPublished()) {
      return null;
    }
    return cached;
    }
  } else {
    console.log('🔍 [DEBUG] getCategoryBySlug - Not in cache, loading fresh');
  }

  try {
    const fileContents = fs.readFileSync(categoriesFilePath, 'utf8');
    const rawCategories = JSON.parse(fileContents);
    
    if (!Array.isArray(rawCategories)) {
      console.error('Error: categories.json is not a valid array.');
      return null;
    }

    // Transform the new structure to be compatible with existing code
    const categories: Category[] = [];
    let categoryIdCounter = 1;

    rawCategories.forEach((rawCategory) => {
      // Create main category
      const mainCategory: Category = {
        categoryId: categoryIdCounter++,
        categoryNameCanonical: rawCategory.name,
        parentCategoryId: null,
        slug: rawCategory.slug,
        level: 0,
        description: rawCategory.description,
        name: rawCategory.name,
        subcategories: rawCategory.subcategories || [],
      };

      categories.push(mainCategory);

      // Create subcategories if they exist
      if (rawCategory.subcategories && Array.isArray(rawCategory.subcategories)) {
        rawCategory.subcategories.forEach((subcat: any) => {
          const subcategory: Category = {
            categoryId: categoryIdCounter++,
            categoryNameCanonical: subcat.name,
            parentCategoryId: mainCategory.categoryId,
            slug: `${rawCategory.slug}/${subcat.slug}`, // Hierarchical slug
            level: 1,
            description: subcat.description,
            name: subcat.name,
          };
          categories.push(subcategory);
        });
      }
    });

    // Find category by slug
    let category = categories.find(cat => cat.slug === slug) || null;
    
    // Check publish status
    if (category && !includeUnpublished && !isPublished()) {
      return null;
    }
    
    // Try to load SEO data from individual category file
    if (category) {
      try {
        const categoriesDir = path.join(process.cwd(), 'data', 'categories');
        console.log('🔍 [DEBUG] getCategoryBySlug - Looking for SEO data in:', categoriesDir);
        console.log('🔍 [DEBUG] getCategoryBySlug - Category slug:', slug);
        
        if (fs.existsSync(categoriesDir)) {
          const files = fs.readdirSync(categoriesDir);
          console.log('🔍 [DEBUG] getCategoryBySlug - Found', files.length, 'category JSON files');
          
          for (const file of files) {
            if (file.endsWith('.json')) {
              try {
                const filePath = path.join(categoriesDir, file);
                const individualCategoryData = JSON.parse(fs.readFileSync(filePath, 'utf8'));
                
                // Match by slug - try exact match or last part of slug
                const slugParts = slug.split('/');
                const lastSlug = slugParts[slugParts.length - 1];
                
                console.log('🔍 [DEBUG] getCategoryBySlug - Checking file:', file);
                console.log('🔍 [DEBUG] getCategoryBySlug - File slug:', individualCategoryData.slug);
                console.log('🔍 [DEBUG] getCategoryBySlug - Looking for slug:', slug, 'or', lastSlug);
                
                if (individualCategoryData.slug === slug || 
                    individualCategoryData.slug === lastSlug ||
                    (individualCategoryData.categoryNameCanonical && 
                     individualCategoryData.categoryNameCanonical.toLowerCase().replace(/\s+/g, '-') === lastSlug)) {
                  
                  console.log('🔍 [DEBUG] getCategoryBySlug - MATCH FOUND in file:', file);
                  console.log('🔍 [DEBUG] getCategoryBySlug - SEO data:', individualCategoryData.seo);
                  
                  // Merge SEO data from individual file into category
                  if (individualCategoryData.seo) {
                    category.seo = individualCategoryData.seo;
                    console.log('🔍 [DEBUG] getCategoryBySlug - SEO title set to:', category.seo.title);
                  }
                  
                  // Also merge other useful fields if they exist
                  if (individualCategoryData.content) {
                    category.content = individualCategoryData.content;
                  }
                  if (individualCategoryData.faq) {
                    category.faq = individualCategoryData.faq;
                  }
                  
                  break;
                }
              } catch (fileError) {
                // Skip invalid files
                console.warn('🔍 [DEBUG] getCategoryBySlug - Error reading file:', file, fileError);
                continue;
              }
            }
          }
        } else {
          console.warn('🔍 [DEBUG] getCategoryBySlug - Categories directory does not exist:', categoriesDir);
        }
      } catch (dirError) {
        // If directory doesn't exist or can't be read, just continue without SEO data
        console.warn('🔍 [DEBUG] getCategoryBySlug - Could not load individual category file:', dirError);
      }
    }
    
    // Cache the result
    if (category) {
      memoryCache.set(cacheKey, category, 10 * 60 * 1000);
    }
    
    return category;
  } catch (error) {
    console.error('Error fetching category by slug:', error);
    return null;
  }
}; 