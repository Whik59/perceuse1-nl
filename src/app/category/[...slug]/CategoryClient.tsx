'use client';

import React, { useState, useEffect } from 'react';
import Image from 'next/image';
import Link from 'next/link';
import Layout from '../../../../components/layout/Layout';
import Breadcrumb from '../../../../components/Breadcrumb';
import ProductCard from '../../../../components/ProductCard';
import { Button } from '../../../../components/ui/Button';
import Reviews from '../../../../components/Reviews';
import SubcategoryCards from '../../../../components/SubcategoryCards';
import ComparisonTable from '../../../../components/ComparisonTable';
import BuyingGuide from '../../../../components/BuyingGuide';
import InternalLinks from '../../../../components/InternalLinks';
import CategoryContentAccordion from '../../../../components/CategoryContentAccordion';
import Author from '../../../../components/Author';
import { Product, Category, CartState } from '../../../../lib/types';
import { getString, formatCurrency } from '../../../../lib/utils';
import { createCartItem, addToCart } from '../../../../lib/cart';
import { getCategoryContent, CategoryContent } from '../../../../lib/getCategoryContent';
import { getAuthor } from '../../../../lib/getAuthor';
import { 
  Grid3X3, 
  List, 
  Star,
  SlidersHorizontal,
  ChevronRight,
  Package,
  ChevronDown,
  ChevronUp
} from 'lucide-react';

interface FilterState {
  priceRange: [number, number];
  rating: number;
  sortBy: 'price_asc' | 'price_desc' | 'rating' | 'newest';
  inStock: boolean;
}

interface CategoryClientProps {
  category: Category;
  categories: Category[];
  products: Product[];
}

const CategoryClient: React.FC<CategoryClientProps> = ({ category, categories, products }) => {
  const [filteredProducts, setFilteredProducts] = useState<Product[]>([]);
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [showFilters, setShowFilters] = useState(false);
  const [cart, setCart] = useState<CartState>({
    items: [],
    subtotal: 0
  });

  const [filters, setFilters] = useState<FilterState>({
    priceRange: [0, 500],
    rating: 0,
    sortBy: 'newest',
    inStock: false
  });

  const [categoryContent, setCategoryContent] = useState<CategoryContent | null>(null);
  const [author, setAuthor] = useState(() => {
    const authorData = getAuthor();
    return authorData;
  });
  const [openCategoryFaqIndex, setOpenCategoryFaqIndex] = useState<number | null>(0);
  const [openContentFaqIndex, setOpenContentFaqIndex] = useState<number | null>(0);

  useEffect(() => {
    const loadCategoryData = async () => {
      try {
        // Load products based on category level
        const categoryIdsToLoad = [category.categoryId!];
        
        // If current category is a main category (level 0), load products from all its subcategories
        // If current category is a subcategory (level 1), load only its own products
        if (category.level === 0) {
          // Find all subcategories of the current category
          const subcategories = categories.filter(cat => cat.parentCategoryId === category.categoryId);
          subcategories.forEach(subcat => categoryIdsToLoad.push(subcat.categoryId!));
        }
        // For subcategories (level 1), we only load products from the current category itself
        
        let allProducts: Product[] = [];
        
        // Load products for each category ID
        for (const categoryId of categoryIdsToLoad) {
          try {
            const categoryProducts = products.filter(p => p.categoryIds?.includes(categoryId));
            allProducts = [...allProducts, ...categoryProducts];
          } catch (error) {
            console.error(`Error loading products for category ${categoryId}:`, error);
          }
        }
        
        // Remove duplicates (in case a product belongs to multiple categories)
        const uniqueProducts = allProducts.filter((product, index, self) => 
          index === self.findIndex(p => p.productId === product.productId)
        );
        
        setFilteredProducts(uniqueProducts);
        
        // Load category content if available
        try {
          const contentResponse = await fetch(`/api/category-content/${category.slug}`);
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
      }
    };

    loadCategoryData();
  }, [category, categories, products]);

  // Filter products based on current filters
  useEffect(() => {
    let filtered = [...filteredProducts];

    // Price range filter
    filtered = filtered.filter(product => {
      const price = product.basePrice;
      return price >= filters.priceRange[0] && price <= filters.priceRange[1];
    });

    // Rating filter
    if (filters.rating > 0) {
      filtered = filtered.filter(product => 
        product.reviews.averageRating >= filters.rating
      );
    }

    // In stock filter
    if (filters.inStock) {
      filtered = filtered.filter(product => product.variations.length > 0);
    }

    // Sort products
    switch (filters.sortBy) {
      case 'price_asc':
        filtered.sort((a, b) => a.basePrice - b.basePrice);
        break;
      case 'price_desc':
        filtered.sort((a, b) => b.basePrice - a.basePrice);
        break;
      case 'rating':
        filtered.sort((a, b) => b.reviews.averageRating - a.reviews.averageRating);
        break;
      case 'newest':
        filtered.sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime());
        break;
    }

    setFilteredProducts(filtered);
  }, [filteredProducts, filters]);

  const handleAddToCart = async (product: Product) => {
    try {
      const cartItem = createCartItem(product);
      const updatedCart = addToCart(cart, cartItem);
      setCart(updatedCart);
    } catch (error) {
      console.error('Error adding to cart:', error);
    }
  };

  const handleFilterChange = (newFilters: Partial<FilterState>) => {
    setFilters(prev => ({ ...prev, ...newFilters }));
  };

  // Generate breadcrumb items
  const breadcrumbItems = [
    {
      name: category.name,
      url: `/category/${category.slug}`
    }
  ];

  return (
    <Layout categories={categories}>
      {/* Breadcrumb */}
      <div className="bg-orange-50/90 backdrop-blur-sm border-b border-orange-200/60">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <Breadcrumb items={breadcrumbItems} />
        </div>
      </div>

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

              {/* CTA Button */}
              <div className="pt-0">
                <Link href="#products">
                    <Button 
                      size="sm" 
                      className="bg-white hover:bg-orange-50 text-orange-600 hover:text-orange-700 px-8 py-2.5 text-sm font-bold rounded-full shadow-md hover:shadow-lg transition-all duration-300 hover:scale-102 transform border border-orange-200/50 hover:border-orange-300/50"
                    >
                      {getString('categories.discoverNow')}
                    </Button>
                </Link>
              </div>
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

                {/* CTA Button */}
                <div className="pt-1">
                  <Link href="#products">
                    <Button 
                      size="lg" 
                      className="bg-white hover:bg-orange-50 text-orange-600 hover:text-orange-700 px-10 py-3 text-base font-bold rounded-full shadow-lg hover:shadow-xl transition-all duration-300 hover:scale-102 transform border border-orange-200/50 hover:border-orange-300/50"
                    >
                      {getString('categories.discoverNow')}
                    </Button>
                  </Link>
                </div>
              </div>

              {/* Right Column - Empty */}
              <div className="bg-transparent"></div>
            </div>
          </div>
        </div>
      </section>

      {/* Subcategory Cards Section */}
      {category.categoryId && (
        <SubcategoryCards 
          categories={categories} 
          parentCategoryId={category.categoryId}
        />
      )}

      {/* Products Section */}
      <div id="products" className="py-8 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          {/* Filters and View Controls */}
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-8 space-y-4 sm:space-y-0">
            <div className="flex items-center space-x-4">
              <button
                onClick={() => setShowFilters(!showFilters)}
                className="flex items-center space-x-2 text-gray-700 hover:text-gray-900 transition-colors"
              >
                <SlidersHorizontal className="w-5 h-5" />
                <span className="text-sm font-medium">{getString('product.filters')}</span>
              </button>
              
              <div className="flex items-center space-x-2">
                <button
                  onClick={() => setViewMode('grid')}
                  className={`p-2 rounded-lg transition-colors ${
                    viewMode === 'grid' ? 'bg-gray-900 text-white' : 'text-gray-600 hover:text-gray-900'
                  }`}
                >
                  <Grid3X3 className="w-5 h-5" />
                </button>
                <button
                  onClick={() => setViewMode('list')}
                  className={`p-2 rounded-lg transition-colors ${
                    viewMode === 'list' ? 'bg-gray-900 text-white' : 'text-gray-600 hover:text-gray-900'
                  }`}
                >
                  <List className="w-5 h-5" />
                </button>
              </div>
            </div>

            <div className="flex items-center space-x-4">
              <span className="text-sm text-gray-600">
                {filteredProducts.length} {getString('product.products')}
              </span>
              
              <select
                value={filters.sortBy}
                onChange={(e) => handleFilterChange({ sortBy: e.target.value as any })}
                className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-900 focus:border-transparent"
              >
                <option value="newest">{getString('product.sort.newest')}</option>
                <option value="price_asc">{getString('product.sort.priceLow')}</option>
                <option value="price_desc">{getString('product.sort.priceHigh')}</option>
                <option value="rating">{getString('product.sort.rating')}</option>
              </select>
            </div>
          </div>

          {/* Filters Panel */}
          {showFilters && (
            <div className="bg-gray-50 rounded-xl p-6 mb-8">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {/* Price Range */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    {getString('product.priceRange')}
                  </label>
                  <div className="flex items-center space-x-2">
                    <input
                      type="number"
                      value={filters.priceRange[0]}
                      onChange={(e) => handleFilterChange({ 
                        priceRange: [parseInt(e.target.value), filters.priceRange[1]] 
                      })}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-900 focus:border-transparent"
                      placeholder={getString('categoryPage.priceRange.min')}
                    />
                    <span className="text-gray-500">-</span>
                    <input
                      type="number"
                      value={filters.priceRange[1]}
                      onChange={(e) => handleFilterChange({ 
                        priceRange: [filters.priceRange[0], parseInt(e.target.value)] 
                      })}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-900 focus:border-transparent"
                      placeholder={getString('categoryPage.priceRange.max')}
                    />
                  </div>
                </div>

                {/* Rating Filter */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    {getString('product.minRating')}
                  </label>
                  <select
                    value={filters.rating}
                    onChange={(e) => handleFilterChange({ rating: parseInt(e.target.value) })}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-900 focus:border-transparent"
                  >
                    <option value={0}>{getString('product.allRatings')}</option>
                    <option value={4}>{getString('product.4stars')}</option>
                    <option value={3}>{getString('product.3stars')}</option>
                    <option value={2}>{getString('product.2stars')}</option>
                    <option value={1}>{getString('product.1star')}</option>
                  </select>
                </div>

                {/* In Stock Filter */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    {getString('product.availability')}
                  </label>
                  <label className="flex items-center">
                    <input
                      type="checkbox"
                      checked={filters.inStock}
                      onChange={(e) => handleFilterChange({ inStock: e.target.checked })}
                      className="rounded border-gray-300 text-gray-900 focus:ring-gray-900"
                    />
                    <span className="ml-2 text-sm text-gray-700">{getString('product.inStock')}</span>
                  </label>
                </div>
              </div>
            </div>
          )}

          {/* Products Grid */}
          {filteredProducts.length > 0 ? (
            <div className={`grid gap-6 ${
              viewMode === 'grid' 
                ? 'grid-cols-2 lg:grid-cols-6' 
                : 'grid-cols-1'
            }`}>
              {filteredProducts.map((product) => (
                <ProductCard
                  key={product.productId}
                  product={product}
                  onAddToCart={() => handleAddToCart(product)}
                />
              ))}
            </div>
          ) : (
            <div className="text-center py-12">
              <div className="text-gray-400 mb-4">
                <Package className="w-16 h-16 mx-auto" />
              </div>
              <h3 className="text-lg font-medium text-gray-900 mb-2">
                {getString('product.noProducts')}
              </h3>
              <p className="text-gray-600 mb-6">
                {getString('product.noProductsDescription')}
              </p>
              <Link href="/">
                <Button variant="primary">
                  {getString('navigation.home')}
                </Button>
              </Link>
            </div>
          )}
        </div>
      </div>

      {/* Comparison Table Section - Below Products */}
      {categoryContent?.comparisonTable && (
        <div className="py-8 bg-orange-50 border-t border-orange-200">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="text-center mb-6">
              <h2 className="text-2xl font-bold text-orange-800 mb-2">
                {getString('categoryPage.comparisonTable.title', { categoryName: category.name })}
              </h2>
            </div>
            
            <ComparisonTable
              title={categoryContent.comparisonTable.title}
              columns={categoryContent.comparisonTable.columns}
              products={categoryContent.comparisonTable.products}
              categoryName={category.name}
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

            <div className="space-y-4">
              {category.faq.map((item, index) => {
                const isOpen = openCategoryFaqIndex === index;

                return (
                  <div
                    key={index}
                    className={`rounded-2xl border transition-all duration-200 ${
                      isOpen
                        ? 'border-orange-300 bg-orange-50 shadow-md'
                        : 'border-slate-200 bg-white hover:border-orange-200 hover:bg-orange-50/40'
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() =>
                        setOpenCategoryFaqIndex(prev => (prev === index ? null : index))
                      }
                      aria-expanded={isOpen}
                      className="w-full px-4 sm:px-6 py-4 text-left flex items-center justify-between gap-4"
                    >
                      <div>
                        <p className="text-xs uppercase tracking-wide text-orange-500 font-semibold">
                          {`Question ${index + 1}`}
                        </p>
                        <h3 className="text-base sm:text-lg font-semibold text-slate-900 leading-snug">
                          {item.question}
                        </h3>
                      </div>
                      <div className="flex-shrink-0 text-orange-500">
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
                      <p className="leading-relaxed">{item.answer}</p>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
      
      {/* Content Section (if available) */}
      {categoryContent && (
        <div className="bg-slate-50 py-16 border-t border-slate-100">
          <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
            {/* Main Content */}
            <div className="space-y-10">
              <div className="relative w-full h-56 sm:h-72 md:h-80 rounded-3xl overflow-hidden shadow-lg ring-4 ring-orange-100">
                <Image
                  src="/hero3.png"
                  alt={category?.name || getString('categoryPage.imageAlt.category')}
                  fill
                  className="object-cover"
                  sizes="(max-width: 768px) 100vw, 768px"
                  priority={false}
                />
              </div>
            </div>
            
            {/* FAQ Section */}
            {categoryContent.faq && categoryContent.faq.length > 0 && (
              <div className="mt-16">
                <h2 className="text-3xl font-bold text-gray-900 mb-8 text-center">
                  {getString('support.faq.categoryTitle')}
                </h2>
                <div className="space-y-4">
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
                              {`Réponse experte ${index + 1}`}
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

      {/* Author Section - Always displayed */}
      <div className="bg-slate-50 py-16 border-t border-slate-100">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          <Author 
            productCategory={category.name}
          />
        </div>
      </div>
      

      {/* Customer Reviews - Removed to avoid duplicate content issues */}
    </Layout>
  );
};

export default CategoryClient;
