'use client';

import React, { useState, useEffect, useRef } from 'react';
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
import CategoryContentAccordion from '../../../../components/CategoryContentAccordion';
import Author from '../../../../components/Author';
import ProductTestLinks from '../../../../components/ProductTestLinks';
import { Category, Product } from '../../../../lib/types';
import { getString, getAmazonSearchUrl, getLocalizedSiteConfig } from '../../../../lib/utils';
import { getCategoryContent, CategoryContent } from '../../../../lib/getCategoryContent';
import { getAuthor } from '../../../../lib/getAuthor';
import { 
  Star,
  ChevronRight,
  ChevronDown,
  ChevronUp,
  Clock
} from 'lucide-react';

type SubcategoryImageData = {
  imageUrl?: string;
  categoryNameCanonical?: string;
  name?: string;
  description?: string;
};

const CategoryPage: React.FC = () => {
  const params = useParams();
  const slugArray = params?.slug as string[];
  const fullSlug = slugArray ? slugArray.join('/') : '';
  
  const [category, setCategory] = useState<Category | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const [categories, setCategories] = useState<Category[]>([]);
  const [categoryContent, setCategoryContent] = useState<CategoryContent | null>(null);
  const [categoryProducts, setCategoryProducts] = useState<Product[]>([]);
  const [author, setAuthor] = useState(() => {
    const authorData = getAuthor();
    return authorData;
  });
  const [subcategoryImages, setSubcategoryImages] = useState<Record<number, SubcategoryImageData>>({});
  const [openCategoryFaqIndex, setOpenCategoryFaqIndex] = useState<number | null>(0);
  const [openContentFaqIndex, setOpenContentFaqIndex] = useState<number | null>(0);
  const [showStickyAmazonButton, setShowStickyAmazonButton] = useState(false);
  const topProductsRef = useRef<HTMLDivElement | null>(null);
  const [stickyCountdown, setStickyCountdown] = useState(3600);

  useEffect(() => {
    const interval = setInterval(() => {
      setStickyCountdown(prev => (prev > 0 ? prev - 1 : 0));
    }, 1000);

    return () => clearInterval(interval);
  }, []);

  const countdownMinutes = Math.floor(stickyCountdown / 60);
  const countdownSeconds = stickyCountdown % 60;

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
        
        // Update document title with category SEO title
        if (currentCategory.seo?.title) {
          const siteConfig = getLocalizedSiteConfig();
          const siteName = siteConfig.site.name;
          const title = currentCategory.seo.title.includes('|') 
            ? currentCategory.seo.title 
            : `${currentCategory.seo.title} | ${siteName}`;
          document.title = title;
        } else if (currentCategory.categoryNameCanonical) {
          // Fallback to category name if no SEO title
          const siteConfig = getLocalizedSiteConfig();
          const siteName = siteConfig.site.name;
          document.title = `${currentCategory.categoryNameCanonical} - Recensioni e Test 2025 | ${siteName}`;
        }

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
        
        // Set category products for internal linking
        setCategoryProducts(uniqueProducts);
        
        // Load category content if available
        // Products are loaded but not displayed as cards - only Top 10 products are shown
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

  useEffect(() => {
    if (!categoryContent?.top3Products) {
      setShowStickyAmazonButton(false);
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        const entry = entries[0];
        setShowStickyAmazonButton(!entry.isIntersecting);
      },
      {
        threshold: 0,
      }
    );

    const current = topProductsRef.current;
    if (current) {
      observer.observe(current);
    }

    return () => {
      if (current) {
        observer.unobserve(current);
      }
    };
  }, [categoryContent?.top3Products]);

  // Products are now only used for data purposes, not displayed as cards
  // Top 10 products are displayed instead via categoryContent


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
      {/* Top Products Showcase */}
      {categoryContent?.top3Products && (
        <div
          id="top-products"
          ref={topProductsRef}
          className="bg-white border-b border-orange-100"
        >
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 md:py-8 lg:py-10">
            <Top3Products
              title={categoryContent.top3Products.title}
              products={categoryContent.top3Products.products}
              categorySlug={category?.slug}
            />
          </div>
        </div>
      )}

      {/* Main Content / Buying Guide */}
      {categoryContent && (
        <div className="bg-slate-50 py-16 border-t border-slate-100">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="grid gap-12 lg:grid-cols-2">
              <div className="space-y-10">
                <div className="relative w-full h-56 sm:h-72 md:h-80 overflow-hidden rounded-[32px]">
                  <div className="md:hidden relative h-full">
                    <Image
                      src="/hero2.png"
                      alt={`${category?.name || getString('categoryPage.imageAlt.guide')} visuel`}
                      fill
                      className="object-contain"
                      style={{ objectPosition: 'center 50%' }}
                      sizes="(max-width: 768px) 100vw, 768px"
                      priority={false}
                    />
                  </div>
                  <div className="hidden md:block relative h-full">
                    <Image
                      src="/hero3.png"
                      alt={`${category?.name || getString('categoryPage.imageAlt.guide')} visuel`}
                      fill
                      className="object-contain"
                      style={{ objectPosition: 'center 50%' }}
                      sizes="50vw"
                      priority={false}
                    />
                  </div>
                </div>
                <CategoryContentAccordion
                  html={categoryContent.source}
                  categoryName={category?.name}
                />
              </div>

              {categoryContent.buyingGuide && (
                <div className="space-y-10">
                  <BuyingGuide
                    title={categoryContent.buyingGuide.title}
                    sections={categoryContent.buyingGuide.sections}
                  />
                </div>
              )}
            </div>

            {/* FAQ Section */}
            {categoryContent.faq && categoryContent.faq.length > 0 && (
              <div className="mt-16">
                <h2 className="text-3xl font-bold text-gray-900 mb-8 text-center">
                  {getString('support.faq.categoryTitle')}
                </h2>
                <div className="space-y-4 max-w-4xl mx-auto">
                  {categoryContent.faq.map((faq, index) => {
                    const isOpen = openContentFaqIndex === index;

                    return (
                      <div
                        key={index}
                        className={`rounded-2xl border transition-all duration-200 ${
                          isOpen
                            ? 'border-emerald-300 bg-emerald-50 shadow-md'
                            : 'border-slate-200 bg-white hover:border-emerald-200 hover:bg-emerald-50/40'
                        }`}
                      >
                        <button
                          type="button"
                          onClick={() =>
                            setOpenContentFaqIndex(prev => (prev === index ? null : index))
                          }
                          aria-expanded={isOpen}
                          className="w-full px-4 sm:px-6 py-4 text-left flex items-center justify-between gap-4"
                        >
                          <div>
                            <p className="text-xs uppercase tracking-wide text-emerald-500 font-semibold">
                              {getString('categoryPage.expertAnswer', { index: (index + 1).toString() })}
                            </p>
                            <h3 className="text-base sm:text-lg font-semibold text-slate-900 leading-snug">
                              {faq.question}
                            </h3>
                          </div>
                          <div className="flex-shrink-0 text-emerald-500">
                            {isOpen ? (
                              <ChevronUp className="w-5 h-5" />
                            ) : (
                              <ChevronDown className="w-5 h-5" />
                            )}
                          </div>
                        </button>

                        <div
                          className={`px-4 sm:px-6 pb-5 text-slate-700 transition-all duration-200 ${
                            isOpen ? 'block' : 'hidden'
                          }`}
                        >
                          <p className="leading-relaxed">{faq.answer}</p>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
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
              comparisonSummary={categoryContent.subcategoryComparison.comparisonSummary}
              sections={categoryContent.subcategoryComparison.sections}
              decisionTips={categoryContent.subcategoryComparison.decisionTips}
              categories={categories}
              currentCategoryId={category.categoryId}
              subcategoryImages={subcategoryImages}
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

      {/* Subcategory Cards Section (moved near bottom for better UX) */}
      {category.categoryId && (
        <div className="bg-white py-16 border-t border-slate-100">
          <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
            <SubcategoryCards 
              categories={categories} 
              parentCategoryId={category.categoryId}
              onImagesLoaded={setSubcategoryImages}
            />
          </div>
        </div>
      )}

      {/* Product Test Links Section - Internal linking to product pages */}
      {categoryProducts.length > 0 && (
        <ProductTestLinks 
          products={categoryProducts}
          maxProducts={6}
        />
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
      {category && category.level === 1 && showStickyAmazonButton && (
        <div className="fixed bottom-0 left-0 w-full z-50 bg-white border-t border-gray-200 shadow-2xl p-0 sm:p-2 animate-slide-up">
          <div className="max-w-6xl mx-auto">
            {/* Desktop: Horizontal layout */}
            <div className="hidden sm:flex items-center justify-center">
              <a
                href={getAmazonSearchUrl(
                  category.categoryNameCanonical || category.name, 
                  'fr',
                  category.priceRange // Pass priceRange (in cents) - will be converted to euros in the function
                )}
                target="_blank"
                rel="noopener noreferrer nofollow"
                className="group block w-full"
              >
                <div className="bg-gradient-to-r from-orange-50 to-orange-100 hover:from-orange-100 hover:to-orange-200 transition-all duration-300 p-3 rounded-lg shadow-lg border border-orange-200 w-full">
                  <div className="flex w-full items-center gap-4">
                    <div className="hidden sm:flex h-12 w-12 rounded-2xl bg-white shadow-md border border-orange-100 items-center justify-center">
                      <svg className="w-7 h-7" viewBox="2.167 .438 251.038 259.969" xmlns="http://www.w3.org/2000/svg">
                        <g fill="none" fillRule="evenodd">
                          <path d="m221.503 210.324c-105.235 50.083-170.545 8.18-212.352-17.271-2.587-1.604-6.984.375-3.169 4.757 13.928 16.888 59.573 57.593 119.153 57.593 59.621 0 95.09-32.532 99.527-38.207 4.407-5.627 1.294-8.731-3.16-6.872zm29.555-16.322c-2.826-3.68-17.184-4.366-26.22-3.256-9.05 1.078-22.634 6.609-21.453 9.93.606 1.244 1.843.686 8.06.127 6.234-.622 23.698-2.826 27.337 1.931 3.656 4.79-5.57 27.608-7.255 31.288-1.628 3.68.622 4.629 3.68 2.178 3.016-2.45 8.476-8.795 12.14-17.774 3.639-9.028 5.858-21.622 3.71-24.424z" fill="#FF9900" fillRule="nonzero"/>
                          <path d="m150.744 108.13c0 13.141.332 24.1-6.31 35.77-5.361 9.489-13.853 15.324-23.341 15.324-12.952 0-20.495-9.868-20.495-24.432 0-28.75 25.76-33.968 50.146-33.968zm34.015 82.216c-2.23 1.992-5.456 2.135-7.97.806-11.196-9.298-13.189-13.615-19.356-22.487-18.502 18.882-31.596 24.527-55.601 24.527-28.37 0-50.478-17.506-50.478-52.565 0-27.373 14.85-46.018 35.96-55.126 18.313-8.066 43.884-9.489 63.43-11.718v-4.365c0-8.018.616-17.506-4.08-24.432-4.128-6.215-12.003-8.777-18.93-8.777-12.856 0-24.337 6.594-27.136 20.257-.57 3.037-2.799 6.026-5.835 6.168l-32.735-3.51c-2.751-.618-5.787-2.847-5.028-7.07 7.543-39.66 43.36-51.616 75.43-51.616 16.415 0 37.858 4.365 50.81 16.795 16.415 15.323 14.849 35.77 14.849 58.02v52.565c0 15.798 6.547 22.724 12.714 31.264 2.182 3.036 2.657 6.69-.095 8.966-6.879 5.74-19.119 16.415-25.855 22.393l-.095-.095" fill="#000000"/>
                        </g>
                      </svg>
                    </div>

                    <div className="flex flex-1 flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                      <div>
                        <p className="text-base sm:text-lg font-semibold text-slate-900">
                          {getString('categoryPage.stickyButton.text')}
                        </p>
                        <p className="text-xs text-slate-600 sm:text-sm">
                          {getString('categoryPage.stickyButton.subtext')}
                        </p>
                      </div>
                      <div className="flex items-center gap-3 text-sm text-orange-700">
                        <span className="inline-flex items-center gap-1 bg-orange-100 border border-orange-300 text-orange-700 font-semibold px-3 py-1 rounded-full">
                          -30% flash
                        </span>
                        <span className="inline-flex items-center gap-1 font-semibold">
                          <Clock className="w-4 h-4" />
                          {countdownMinutes.toString().padStart(2, '0')}:{countdownSeconds
                            .toString()
                            .padStart(2, '0')} {getString('categoryPage.countdownRemaining')}
                        </span>
                      </div>
                    </div>

                    <div className="flex-shrink-0">
                      <div className="inline-flex items-center gap-2 bg-gradient-to-r from-orange-500 to-orange-600 hover:from-orange-600 hover:to-orange-700 text-white font-bold px-6 py-3 rounded-xl transition-all duration-200 shadow-md group-hover:shadow-lg">
                        {getString('amazon.buyOnAmazon')}
                        <span aria-hidden>→</span>
                      </div>
                    </div>
                  </div>
                </div>
              </a>
            </div>
            
            {/* Mobile: Vertical layout */}
            <div className="sm:hidden w-full px-1">
              <a
                href={getAmazonSearchUrl(
                  category.categoryNameCanonical || category.name, 
                  'fr',
                  category.priceRange // Pass priceRange (in cents) - will be converted to euros in the function
                )}
                target="_blank"
                rel="noopener noreferrer nofollow"
                className="group block"
              >
                <div className="bg-gradient-to-r from-orange-50 to-orange-100 hover:from-orange-100 hover:to-orange-200 transition-all duration-300 p-3 border border-orange-200 rounded-xl shadow-md space-y-3">
                  <div className="flex items-center gap-3">
                    <div className="w-9 h-9 bg-white rounded-xl shadow-sm border border-orange-100 flex items-center justify-center">
                      <svg className="w-5 h-5" viewBox="2.167 .438 251.038 259.969" xmlns="http://www.w3.org/2000/svg">
                        <g fill="none" fillRule="evenodd">
                          <path d="m221.503 210.324c-105.235 50.083-170.545 8.18-212.352-17.271-2.587-1.604-6.984.375-3.169 4.757 13.928 16.888 59.573 57.593 119.153 57.593 59.621 0 95.09-32.532 99.527-38.207 4.407-5.627 1.294-8.731-3.16-6.872zm29.555-16.322c-2.826-3.68-17.184-4.366-26.22-3.256-9.05 1.078-22.634 6.609-21.453 9.93.606 1.244 1.843.686 8.06.127 6.234-.622 23.698-2.826 27.337 1.931 3.656 4.79-5.57 27.608-7.255 31.288-1.628 3.68.622 4.629 3.68 2.178 3.016-2.45 8.476-8.795 12.14-17.774 3.639-9.028 5.858-21.622 3.71-24.424z" fill="#FF9900" fillRule="nonzero"/>
                          <path d="m150.744 108.13c0 13.141.332 24.1-6.31 35.77-5.361 9.489-13.853 15.324-23.341 15.324-12.952 0-20.495-9.868-20.495-24.432 0-28.75 25.76-33.968 50.146-33.968zm34.015 82.216c-2.23 1.992-5.456 2.135-7.97.806-11.196-9.298-13.189-13.615-19.356-22.487-18.502 18.882-31.596 24.527-55.601 24.527-28.37 0-50.478-17.506-50.478-52.565 0-27.373 14.85-46.018 35.96-55.126 18.313-8.066 43.884-9.489 63.43-11.718v-4.365c0-8.018.616-17.506-4.08-24.432-4.128-6.215-12.003-8.777-18.93-8.777-12.856 0-24.337 6.594-27.136 20.257-.57 3.037-2.799 6.026-5.835 6.168l-32.735-3.51c-2.751-.618-5.787-2.847-5.028-7.07 7.543-39.66 43.36-51.616 75.43-51.616 16.415 0 37.858 4.365 50.81 16.795 16.415 15.323 14.849 35.77 14.849 58.02v52.565c0 15.798 6.547 22.724 12.714 31.264 2.182 3.036 2.657 6.69-.095 8.966-6.879 5.74-19.119 16.415-25.855 22.393l-.095-.095" fill="#000000"/>
                        </g>
                      </svg>
                    </div>
                    <div className="flex-1">
                      <p className="font-semibold text-gray-900 text-sm">
                        {getString('categoryPage.stickyButton.text')}
                      </p>
                      <div className="mt-1 flex items-center gap-2 text-[11px] text-orange-600 font-semibold">
                        <span className="inline-flex items-center gap-1 bg-orange-100 border border-orange-300 text-orange-700 px-2 py-0.5 rounded-full">
                          -30% flash
                        </span>
                        <span className="inline-flex items-center gap-1">
                          <Clock className="w-3.5 h-3.5" />
                          {countdownMinutes.toString().padStart(2, '0')}:{countdownSeconds
                            .toString()
                            .padStart(2, '0')} restants
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="flex justify-center">
                    <div className="w-full bg-gradient-to-r from-orange-500 to-orange-600 hover:from-orange-600 hover:to-orange-700 text-white font-bold px-4 py-2.5 rounded-lg transition-all duration-200 text-center text-sm shadow-md">
                      {getString('amazon.buyOnAmazon')}
                    </div>
                  </div>
                </div>
              </a>
            </div>
          </div>
        </div>
      )}
      {/* Breadcrumb */}
      <div className="bg-orange-50/90 backdrop-blur-sm border-t border-orange-200/60">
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
    </Layout>
  );
};

export default CategoryPage;
