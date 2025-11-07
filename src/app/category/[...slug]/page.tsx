'use client';

import React, { useState, useEffect } from 'react';
import { useParams } from 'next/navigation';
import Image from 'next/image';
import Link from 'next/link';
import Layout from '../../../../components/layout/Layout';
import { Button } from '../../../../components/ui/Button';
import Reviews from '../../../../components/Reviews';
import SubcategoryCards from '../../../../components/SubcategoryCards';
import Top3Products from '../../../../components/Top3Products';
import SubcategoryComparison from '../../../../components/SubcategoryComparison';
import BuyingGuide from '../../../../components/BuyingGuide';
import InternalLinks from '../../../../components/InternalLinks';
import SmartLinkedText from '../../../../components/SmartLinkedText';
import Author from '../../../../components/Author';
import { Category } from '../../../../lib/types';
import { getString, getAmazonSearchUrl } from '../../../../lib/utils';
import { getCategoryContent, CategoryContent } from '../../../../lib/getCategoryContent';
import { getAuthor } from '../../../../lib/getAuthor';
import { 
  Star,
  ChevronRight
} from 'lucide-react';

const CategoryPage: React.FC = () => {
  const params = useParams();
  const slugArray = params?.slug as string[];
  const fullSlug = slugArray ? slugArray.join('/') : '';
  
  const [category, setCategory] = useState<Category | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const [categories, setCategories] = useState<Category[]>([]);
  const [categoryContent, setCategoryContent] = useState<CategoryContent | null>(null);
  const [author, setAuthor] = useState(() => {
    const authorData = getAuthor();
    return authorData;
  });

  useEffect(() => {
    const loadCategoryData = async () => {
      try {
        // Try to get from cache first
        const cacheKey = 'categories';
        let allCategories: Category[] = [];
        const cached = localStorage.getItem(cacheKey);
        if (cached) {
          try {
            const cacheItem = JSON.parse(cached);
            const now = Date.now();
            // Cache for 24 hours
            if (now - cacheItem.timestamp < cacheItem.ttl) {
              allCategories = cacheItem.data;
              setCategories(allCategories);
            } else {
              localStorage.removeItem(cacheKey);
            }
          } catch (e) {
            // Invalid cache, continue to fetch
          }
        }
        
        // Load all categories if not cached
        if (allCategories.length === 0) {
        const categoriesResponse = await fetch('/api/categories');
        if (!categoriesResponse.ok) {
          throw new Error('Failed to load categories');
        }
          allCategories = await categoriesResponse.json();
        setCategories(allCategories);
          
          // Save to cache
          try {
            localStorage.setItem(cacheKey, JSON.stringify({
              data: allCategories,
              timestamp: Date.now(),
              ttl: 24 * 60 * 60 * 1000 // 24 hours
            }));
          } catch (e) {
            // Cache storage failed, continue
          }
        }
        
        // Load current category by slug
        const categoryResponse = await fetch(`/api/categories/${fullSlug}`);
        if (!categoryResponse.ok) {
          throw new Error('Category not found');
        }
        const currentCategory: Category = await categoryResponse.json();
        
        setCategory(currentCategory);

        // Load products based on category level
        const categoryIdsToLoad: number[] = [];
        
        // Main categories (level 0) are organizational only - NO products should be shown
        // Only subcategories (level 1) have products
        if (currentCategory.level === 0) {
          // Main category - do not load any products, just show subcategories
          console.log(`[INFO] Main category (level 0) - skipping product loading for ${currentCategory.name}`);
        } else {
          // Subcategory (level 1) - load products from this category only
          categoryIdsToLoad.push(currentCategory.categoryId!);
        }
        
        let allProducts: Product[] = [];
        
        // Load products for each category ID
        for (const categoryId of categoryIdsToLoad) {
          try {
            const response = await fetch(`/api/products/by-category/${categoryId}`);
            const categoryProducts: Product[] = await response.json();
            allProducts = [...allProducts, ...categoryProducts];
          } catch (error) {
            console.error(`Error loading products for category ${categoryId}:`, error);
          }
        }
        
        // Remove duplicates (in case a product belongs to multiple categories)
        const uniqueProducts = allProducts.filter((product, index, self) => 
          index === self.findIndex(p => p.productId === product.productId)
        );
        
        // Load category content if available
        // Products are loaded but not displayed as cards - only Top 7 products are shown
        try {
          const contentResponse = await fetch(`/api/category-content/${fullSlug}`);
          if (contentResponse.ok) {
            const response = await contentResponse.json();
            if (response.content) {
              setCategoryContent(response.content);
            }
          }
        } catch (error) {
          console.error('Error loading category content:', error);
        }
        
      } catch (error) {
        console.error('Error loading category data:', error);
      } finally {
        setIsLoading(false);
      }
    };

    if (fullSlug) {
      loadCategoryData();
    }
  }, [fullSlug]);

  // Products are now only used for data purposes, not displayed as cards
  // Top 7 products are displayed instead via categoryContent


  if (isLoading) {
    return (
      <Layout categories={categories}>
        <div className="min-h-screen flex items-center justify-center">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-gray-900 mx-auto mb-4"></div>
            <p className="text-gray-600">{getString('common.loading')}</p>
          </div>
        </div>
      </Layout>
    );
  }

  if (!category) {
    return (
      <Layout categories={categories}>
        <div className="min-h-screen flex items-center justify-center">
          <div className="text-center">
            <h1 className="text-2xl font-bold text-gray-900 mb-4">{getString('categoryPage.notFound.title')}</h1>
            <p className="text-gray-600 mb-8">{getString('categoryPage.notFound.description')}</p>
            <Link href="/">
              <Button variant="primary">
                {getString('navigation.home')}
              </Button>
            </Link>
          </div>
        </div>
      </Layout>
    );
  }

  return (
    <Layout categories={categories}>
      {/* Hero Section with Amazon Style */}
      <section className="relative pt-0 pb-8 md:pb-12 overflow-hidden -mt-16 lg:-mt-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative">
          {/* Mobile Layout */}
          <div className="lg:hidden space-y-1">
            {/* Top Image - Mobile */}
            <div className="bg-white p-1 flex items-center justify-center overflow-hidden">
              <div className="w-full h-[300px] overflow-hidden">
                <Image
                  src="/hero2.png"
                  alt={getString('product.altTexts.professionalTools2')}
                  width={500}
                  height={375}
                  className="w-full h-full object-cover object-center"
                  style={{ objectPosition: 'center 15%' }}
                  loading="lazy"
                  sizes="(max-width: 768px) 100vw, 50vw"
                />
              </div>
            </div>

            {/* Orange Background - Mobile */}
            <div className="bg-gradient-to-br from-orange-500 via-orange-600 to-orange-700 px-4 py-8 flex flex-col justify-center items-center space-y-2 rounded-full relative z-10 w-fit mx-auto min-w-[280px] max-w-sm shadow-xl border border-orange-400/20 transform hover:scale-102 transition-all duration-300">
              {/* Trust Badge */}
              <div className="inline-flex items-center justify-center space-x-1 bg-orange-100 backdrop-blur-sm px-1.5 py-0.5 rounded-full border border-orange-200 shadow-lg w-fit mx-auto">
                <div className="flex space-x-1">
                  {[...Array(5)].map((_, i) => (
                    <Star key={i} className="w-3 h-3 fill-orange-500 text-orange-500" />
                  ))}
                </div>
                <span className="text-orange-600 font-bold text-sm">4,9/5</span>
              </div>

              {/* Main Headline */}
              <div className="space-y-1 text-center">
                <h1 className="text-xl md:text-2xl font-bold text-white leading-tight tracking-tight">
                  {category.name}
                </h1>
                <p className="text-sm md:text-base text-white/90 leading-relaxed font-medium px-1">
                  {category.description}
                </p>
              </div>

              {/* CTA Button - Scroll to Top 7 Products */}
              {categoryContent?.top3Products && (
              <div className="pt-0">
                <Link href="#top-products">
                    <Button 
                      size="sm" 
                      className="bg-white hover:bg-orange-50 text-orange-600 hover:text-orange-700 px-8 py-2.5 text-sm font-bold rounded-full shadow-md hover:shadow-lg transition-all duration-300 hover:scale-102 transform border border-orange-200/50 hover:border-orange-300/50"
                    >
                      {getString('categories.discoverNow')}
                    </Button>
                </Link>
              </div>
              )}
            </div>

            {/* Bottom Image - Mobile - Hidden */}
            <div className="hidden bg-white p-1 flex items-center justify-center overflow-hidden">
              <div className="w-full h-[300px] overflow-hidden">
                <Image
                  src="/hero3.png"
                  alt={getString('product.altTexts.professionalTools')}
                  width={500}
                  height={375}
                  className="w-full h-full object-cover object-center"
                  style={{ objectPosition: 'center 40%' }}
                  loading="lazy"
                  sizes="(max-width: 768px) 100vw, 50vw"
                />
              </div>
            </div>
          </div>

          {/* Desktop Layout */}
          <div className="hidden lg:block">
            {/* Background Images */}
            <div className="absolute inset-0 grid grid-cols-1 lg:grid-cols-3 gap-0 items-stretch z-0">
              {/* Left Background Image */}
              <div className="bg-white p-2 lg:p-4 flex items-center justify-center">
                <Image
                  src="/hero2.png"
                  alt={getString('product.altTexts.professionalTools2')}
                  width={800}
                  height={600}
                  className="w-auto h-auto max-w-lg"
                  loading="lazy"
                  sizes="33vw"
                />
              </div>
              
              {/* Center Background */}
              <div className="bg-transparent"></div>
              
              {/* Right Background Image */}
              <div className="bg-white p-2 lg:p-4 flex items-center justify-center">
                <Image
                  src="/hero3.png"
                  alt={getString('product.altTexts.professionalTools')}
                  width={800}
                  height={600}
                  className="w-auto h-auto max-w-lg"
                  loading="lazy"
                  sizes="33vw"
                />
              </div>
            </div>
            
            {/* Foreground Content */}
            <div className="relative z-10 grid grid-cols-1 lg:grid-cols-3 gap-0 items-stretch">
              {/* Left Column - Empty */}
              <div className="bg-transparent"></div>

              {/* Middle Column - Orange Background */}
              <div className="bg-gradient-to-br from-orange-500 via-orange-600 to-orange-700 px-6 py-10 flex flex-col justify-center items-center space-y-3 rounded-full mx-4 my-16 w-fit mx-auto min-w-[320px] max-w-md shadow-xl border border-orange-400/20 transform hover:scale-102 transition-all duration-300">
                {/* Trust Badge */}
                <div className="inline-flex items-center justify-center space-x-1 bg-orange-100 backdrop-blur-sm px-1.5 py-0.5 rounded-full border border-orange-200 shadow-lg w-fit mx-auto">
                  <div className="flex space-x-1">
                    {[...Array(5)].map((_, i) => (
                      <Star key={i} className="w-3 h-3 fill-orange-500 text-orange-500" />
                    ))}
                  </div>
                  <span className="text-orange-600 font-bold text-sm">4,9/5</span>
                </div>

                {/* Main Headline */}
                <div className="space-y-2 text-center">
                  <h1 className="text-2xl md:text-3xl font-bold text-white leading-tight tracking-tight">
                    {category.name}
                  </h1>
                  <p className="text-base md:text-lg text-white/90 leading-relaxed font-medium px-2">
                    {category.description}
                  </p>
                </div>

                {/* CTA Button - Scroll to Top 7 Products */}
                {categoryContent?.top3Products && (
                <div className="pt-1">
                  <Link href="#top-products">
                    <Button 
                      size="lg" 
                      className="bg-white hover:bg-orange-50 text-orange-600 hover:text-orange-700 px-10 py-3 text-base font-bold rounded-full shadow-lg hover:shadow-xl transition-all duration-300 hover:scale-102 transform border border-orange-200/50 hover:border-orange-300/50"
                    >
                      {getString('categories.discoverNow')}
                    </Button>
                  </Link>
                </div>
                )}
              </div>

              {/* Right Column - Empty */}
              <div className="bg-transparent"></div>
            </div>
          </div>
        </div>
      </section>

      {/* Breadcrumb */}
      <div className="bg-orange-50/90 backdrop-blur-sm border-b border-orange-200/60">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <nav className="flex items-center space-x-2 text-sm">
            <Link href="/" className="text-orange-600 hover:text-orange-700 transition-colors font-medium">
              {getString('navigation.home')}
            </Link>
            <ChevronRight className="w-4 h-4 text-orange-400" />
            <span className="font-semibold text-orange-800">{category.name}</span>
          </nav>
        </div>
      </div>


      {/* Subcategory Cards Section */}
      {category.categoryId && (
        <SubcategoryCards 
          categories={categories} 
          parentCategoryId={category.categoryId}
        />
      )}

      {/* Products Section - Removed: We only show Top 7 curated products instead of all product cards
          This prevents decision paralysis and focuses users on the best options with detailed reviews */}

      {/* Top 7 Products Review Section - Main product showcase */}
      {categoryContent?.top3Products && (
        <div id="top-products" className="py-8 bg-orange-50 border-t border-orange-200 scroll-mt-20">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <Top3Products
              title={categoryContent.top3Products.title}
              products={categoryContent.top3Products.products}
            />
          </div>
        </div>
      )}

      {/* Subcategory Comparison Section */}
      {categoryContent?.subcategoryComparison && (
        <div className="py-8 bg-white border-t border-gray-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <SubcategoryComparison
              title={categoryContent.subcategoryComparison.title}
              commonFeatures={categoryContent.subcategoryComparison.commonFeatures}
              comparison={categoryContent.subcategoryComparison.comparison}
            />
          </div>
        </div>
      )}


      {/* Buying Guide Section */}
      {categoryContent?.buyingGuide && (
        <div className="py-16 bg-white">
          <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
            <BuyingGuide
              title={categoryContent.buyingGuide.title}
              sections={categoryContent.buyingGuide.sections}
            />
          </div>
        </div>
      )}

      {/* Internal Links Section */}
      {categoryContent?.internalLinks && categoryContent.internalLinks.length > 0 && (
        <div className="py-16 bg-slate-50">
          <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
            <InternalLinks links={categoryContent.internalLinks} />
          </div>
        </div>
      )}

      {/* Category FAQ Section */}
      {category?.faq && category.faq.length > 0 && (
        <div className="bg-white py-16 border-t border-slate-100">
          <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="text-center mb-12">
              <h2 className="text-3xl font-light text-slate-900 mb-4">
                {getString('categoryPage.faq')}
              </h2>
              <div className="w-24 h-1 bg-gradient-to-r from-green-500 to-orange-600 mx-auto rounded-full"></div>
            </div>
            
            <div className="space-y-8">
              {category.faq.map((item, index) => (
                <div key={index} className="bg-slate-50 rounded-xl p-6 hover:shadow-md transition-shadow">
                  <h3 className="text-lg font-semibold text-slate-900 mb-3">
                    {item.question}
                  </h3>
                  <p className="text-slate-700 leading-relaxed">
                    {item.answer}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
      
      {/* Content Section (if available) */}
      {categoryContent && (
        <div className="bg-slate-50 py-16 border-t border-slate-100">
          <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
            {/* Main Content */}
            <article className="prose max-w-none prose-slate prose-lg">
              <SmartLinkedText text={categoryContent.source} as="div" />
            </article>
            
            {/* FAQ Section */}
            {categoryContent.faq && categoryContent.faq.length > 0 && (
              <div className="mt-16">
                <h2 className="text-3xl font-bold text-gray-900 mb-8 text-center">
                  {getString('support.faq.categoryTitle')}
                </h2>
                <div className="space-y-6">
                  {categoryContent.faq.map((faq, index) => (
                    <div key={index} className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                      <h3 className="text-lg font-semibold text-gray-900 mb-3">
                        {faq.question}
                      </h3>
                      <p className="text-gray-700 leading-relaxed">
                        {faq.answer}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Author Section - Always displayed */}
      <div className="bg-slate-50 py-16 border-t border-slate-100">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          <Author 
            productCategory={category?.name || getString('defaultProductCategory')}
          />
        </div>
      </div>

      {/* Customer Reviews - Removed to avoid duplicate content issues */}
      
      {/* Sticky Amazon Button - Only show for subcategories (level 1) */}
      {category && category.level === 1 && (
        <div className="fixed bottom-0 left-0 w-full z-50 bg-white border-t border-gray-200 shadow-2xl p-0 sm:p-2 animate-slide-up">
          <div className="max-w-6xl mx-auto">
            {/* Desktop: Horizontal layout */}
            <div className="hidden sm:flex items-center justify-center">
              <a
                href={getAmazonSearchUrl(category.categoryNameCanonical || category.name, 'fr')}
                target="_blank"
                rel="noopener noreferrer nofollow"
                className="group block w-full"
              >
                <div className="bg-gradient-to-r from-orange-50 to-orange-100 hover:from-orange-100 hover:to-orange-200 transition-all duration-300 p-3 rounded-lg shadow-lg border border-orange-200">
                  <div className="flex items-center justify-between">
                    {/* Column 1: Amazon Logo */}
                    <div className="flex-shrink-0">
                      <div className="w-10 h-10 bg-white rounded-lg shadow-sm flex items-center justify-center">
                        <svg className="w-6 h-6" viewBox="2.167 .438 251.038 259.969" xmlns="http://www.w3.org/2000/svg">
                          <g fill="none" fillRule="evenodd">
                            <path d="m221.503 210.324c-105.235 50.083-170.545 8.18-212.352-17.271-2.587-1.604-6.984.375-3.169 4.757 13.928 16.888 59.573 57.593 119.153 57.593 59.621 0 95.09-32.532 99.527-38.207 4.407-5.627 1.294-8.731-3.16-6.872zm29.555-16.322c-2.826-3.68-17.184-4.366-26.22-3.256-9.05 1.078-22.634 6.609-21.453 9.93.606 1.244 1.843.686 8.06.127 6.234-.622 23.698-2.826 27.337 1.931 3.656 4.79-5.57 27.608-7.255 31.288-1.628 3.68.622 4.629 3.68 2.178 3.016-2.45 8.476-8.795 12.14-17.774 3.639-9.028 5.858-21.622 3.71-24.424z" fill="#FF9900" fillRule="nonzero"/>
                            <path d="m150.744 108.13c0 13.141.332 24.1-6.31 35.77-5.361 9.489-13.853 15.324-23.341 15.324-12.952 0-20.495-9.868-20.495-24.432 0-28.75 25.76-33.968 50.146-33.968zm34.015 82.216c-2.23 1.992-5.456 2.135-7.97.806-11.196-9.298-13.189-13.615-19.356-22.487-18.502 18.882-31.596 24.527-55.601 24.527-28.37 0-50.478-17.506-50.478-52.565 0-27.373 14.85-46.018 35.96-55.126 18.313-8.066 43.884-9.489 63.43-11.718v-4.365c0-8.018.616-17.506-4.08-24.432-4.128-6.215-12.003-8.777-18.93-8.777-12.856 0-24.337 6.594-27.136 20.257-.57 3.037-2.799 6.026-5.835 6.168l-32.735-3.51c-2.751-.618-5.787-2.847-5.028-7.07 7.543-39.66 43.36-51.616 75.43-51.616 16.415 0 37.858 4.365 50.81 16.795 16.415 15.323 14.849 35.77 14.849 58.02v52.565c0 15.798 6.547 22.724 12.714 31.264 2.182 3.036 2.657 6.69-.095 8.966-6.879 5.74-19.119 16.415-25.855 22.393l-.095-.095" fill="#000000"/>
                          </g>
                        </svg>
                      </div>
                    </div>
                    
                    {/* Column 2: Button Text */}
                    <div className="flex-1 px-3">
                      <div className="font-bold text-gray-900 text-base">
                        {getString('categoryPage.stickyButton.text')}
                      </div>
                    </div>
                    
                    {/* Column 3: Buy Button */}
                    <div className="flex-shrink-0 ml-3">
                      <div className="bg-orange-500 hover:bg-orange-600 text-white font-bold px-6 py-2.5 rounded-lg transition-colors duration-200 group-hover:scale-105 text-base whitespace-nowrap">
                        {getString('amazon.buyOnAmazon')}
                      </div>
                    </div>
                  </div>
                </div>
              </a>
            </div>
            
            {/* Mobile: Vertical layout */}
            <div className="sm:hidden w-full px-1">
              <a
                href={getAmazonSearchUrl(category.categoryNameCanonical || category.name, 'fr')}
                target="_blank"
                rel="noopener noreferrer nofollow"
                className="group block"
              >
                <div className="bg-gradient-to-r from-orange-50 to-orange-100 hover:from-orange-100 hover:to-orange-200 transition-all duration-300 p-2 border border-orange-200 rounded-lg">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      {/* Amazon Logo */}
                      <div className="w-8 h-8 bg-white rounded-lg shadow-sm flex items-center justify-center">
                        <svg className="w-5 h-5" viewBox="2.167 .438 251.038 259.969" xmlns="http://www.w3.org/2000/svg">
                          <g fill="none" fillRule="evenodd">
                            <path d="m221.503 210.324c-105.235 50.083-170.545 8.18-212.352-17.271-2.587-1.604-6.984.375-3.169 4.757 13.928 16.888 59.573 57.593 119.153 57.593 59.621 0 95.09-32.532 99.527-38.207 4.407-5.627 1.294-8.731-3.16-6.872zm29.555-16.322c-2.826-3.68-17.184-4.366-26.22-3.256-9.05 1.078-22.634 6.609-21.453 9.93.606 1.244 1.843.686 8.06.127 6.234-.622 23.698-2.826 27.337 1.931 3.656 4.79-5.57 27.608-7.255 31.288-1.628 3.68.622 4.629 3.68 2.178 3.016-2.45 8.476-8.795 12.14-17.774 3.639-9.028 5.858-21.622 3.71-24.424z" fill="#FF9900" fillRule="nonzero"/>
                            <path d="m150.744 108.13c0 13.141.332 24.1-6.31 35.77-5.361 9.489-13.853 15.324-23.341 15.324-12.952 0-20.495-9.868-20.495-24.432 0-28.75 25.76-33.968 50.146-33.968zm34.015 82.216c-2.23 1.992-5.456 2.135-7.97.806-11.196-9.298-13.189-13.615-19.356-22.487-18.502 18.882-31.596 24.527-55.601 24.527-28.37 0-50.478-17.506-50.478-52.565 0-27.373 14.85-46.018 35.96-55.126 18.313-8.066 43.884-9.489 63.43-11.718v-4.365c0-8.018.616-17.506-4.08-24.432-4.128-6.215-12.003-8.777-18.93-8.777-12.856 0-24.337 6.594-27.136 20.257-.57 3.037-2.799 6.026-5.835 6.168l-32.735-3.51c-2.751-.618-5.787-2.847-5.028-7.07 7.543-39.66 43.36-51.616 75.43-51.616 16.415 0 37.858 4.365 50.81 16.795 16.415 15.323 14.849 35.77 14.849 58.02v52.565c0 15.798 6.547 22.724 12.714 31.264 2.182 3.036 2.657 6.69-.095 8.966-6.879 5.74-19.119 16.415-25.855 22.393l-.095-.095" fill="#000000"/>
                          </g>
                        </svg>
                      </div>
                      
                      <div>
                        <div className="font-bold text-gray-900 text-xs">
                          {getString('categoryPage.stickyButton.text')}
                        </div>
                      </div>
                    </div>
                    
                    <div className="bg-orange-500 hover:bg-orange-600 text-white font-bold px-4 py-2 rounded-lg transition-colors duration-200 group-hover:scale-105 text-sm">
                      {getString('amazon.buyOnAmazon')}
                    </div>
                  </div>
                </div>
              </a>
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
};

export default CategoryPage;
