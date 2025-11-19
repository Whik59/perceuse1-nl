'use client';

import React, { useState, useEffect, useMemo } from 'react';
import Image from 'next/image';
import Link from 'next/link';
import { Category } from '../lib/types';
import { ChevronRight } from 'lucide-react';
import { getString } from '../lib/utils';

interface SubcategoryWithImage extends Category {
  imageUrl?: string;
  hasImage?: boolean;
}

interface SubcategoryCardsProps {
  categories: Category[];
  parentCategoryId: number;
  title?: string;
  onImagesLoaded?: (images: Record<number, SubcategoryWithImage>) => void;
}

const SubcategoryCards: React.FC<SubcategoryCardsProps> = ({ 
  categories, 
  parentCategoryId, 
  title = getString('subcategoryCards.title'),
  onImagesLoaded
}) => {
  const [subcategoriesWithImages, setSubcategoriesWithImages] = useState<SubcategoryWithImage[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // Memoize filtered subcategories to prevent unnecessary re-filtering
  const subcategories = useMemo(() => 
    categories.filter(cat => cat.parentCategoryId === parentCategoryId),
    [categories, parentCategoryId]
  );

  // Memoize the dependency string to prevent unnecessary effect runs
  const subcategoriesKey = useMemo(() => 
    subcategories.map(c => c.categoryId).sort().join(','),
    [subcategories]
  );

  // Load category images with stable dependencies
  useEffect(() => {
    // Skip if no subcategories
    if (subcategories.length === 0) {
      setIsLoading(false);
      return;
    }

    const loadSubcategoryImages = async () => {
      setIsLoading(true);
      const subcategoriesWithImages: SubcategoryWithImage[] = [];

      for (const subcategory of subcategories) {
        try {
          let imageUrl = '';
          let hasImage = false;
          
          // Try to find a product image from this subcategory using static data
          try {
            const response = await fetch(`/api-data/products/by-category/${subcategory.categoryId}.json`);
            
            if (response.ok) {
              const products = await response.json();
              
              if (Array.isArray(products) && products.length > 0 && products[0].imagePaths?.length > 0) {
                imageUrl = products[0].imagePaths[0];
                hasImage = true;
              }
            }
          } catch (error) {
            console.error(`Error loading products for subcategory ${subcategory.categoryId}:`, error);
          }
          
          subcategoriesWithImages.push({
            ...subcategory,
            imageUrl,
            hasImage
          });
        } catch (error) {
          console.error(`Error loading image for subcategory ${subcategory.categoryId}:`, error);
          subcategoriesWithImages.push({
            ...subcategory,
            imageUrl: '',
            hasImage: false
          });
        }
      }

      setSubcategoriesWithImages(subcategoriesWithImages);

      if (onImagesLoaded) {
        const imageMap: Record<number, SubcategoryWithImage> = {};
        for (const subcategory of subcategoriesWithImages) {
          if (subcategory.categoryId) {
            imageMap[subcategory.categoryId] = subcategory;
          }
        }
        onImagesLoaded(imageMap);
      }
      setIsLoading(false);
    };

    loadSubcategoryImages();
  }, [subcategoriesKey, onImagesLoaded]); // Only depend on the stable key

  // Don't render if no subcategories
  if (subcategories.length === 0) {
    return null;
  }

  return (
    <section className="py-12 bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Subcategories List - One per line */}
        <div className="space-y-4">
            {isLoading ? (
            <div className="space-y-4">
                    {Array.from({ length: 4 }).map((_, index) => (
                <div key={index} className="bg-white rounded-xl shadow-sm p-6 animate-pulse">
                  <div className="flex items-center gap-6">
                    <div className="w-20 h-20 bg-gray-200 rounded-full flex-shrink-0"></div>
                    <div className="flex-1 space-y-2">
                      <div className="h-5 bg-gray-200 rounded w-1/3"></div>
                      <div className="h-4 bg-gray-200 rounded w-2/3"></div>
                      </div>
                  </div>
                </div>
              ))}
              </div>
            ) : subcategoriesWithImages.length > 0 ? (
            <div className="space-y-4">
              {subcategoriesWithImages.map((subcategory) => (
                        <Link key={subcategory.slug} href={`/category/${subcategory.slug}`}>
                  <div className="group bg-white rounded-xl shadow-sm hover:shadow-xl transition-all duration-300 p-6 flex items-center gap-6 hover:bg-orange-50/30">
                    {/* Round Image */}
                    <div className="relative flex-shrink-0 w-20 h-20 md:w-24 md:h-24">
                      <div className="w-20 h-20 md:w-24 md:h-24 rounded-full overflow-hidden shadow-md group-hover:shadow-lg transition-all duration-300">
                                  {subcategory.hasImage && subcategory.imageUrl ? (
                                    <Image
                                      src={subcategory.imageUrl}
                                      alt={subcategory.categoryNameCanonical || subcategory.name || 'Subcategory image'}
                                      width={96}
                                      height={96}
                            className="w-full h-full object-cover transition-all duration-300 group-hover:scale-110"
                                    />
                                  ) : (
                          <div className="w-full h-full bg-gradient-to-br from-orange-50 to-orange-100 flex items-center justify-center">
                            <span className="text-orange-500 font-bold text-2xl md:text-3xl">🔧</span>
                                    </div>
                                  )}
                                </div>
                              </div>
                              
                              {/* Category Info */}
                    <div className="flex-1 min-w-0">
                      <h3 className="text-gray-900 font-semibold text-lg md:text-xl group-hover:text-orange-600 transition-colors duration-300 mb-2">
                        {subcategory.categoryNameCanonical || subcategory.name}
                                </h3>
                      {subcategory.description && (
                        <p className="text-gray-600 text-sm md:text-base line-clamp-2">
                                  {subcategory.description}
                                </p>
                      )}
                              </div>

                    {/* Arrow Icon */}
                    <div className="flex-shrink-0 text-gray-400 group-hover:text-orange-500 transition-colors duration-300">
                      <ChevronRight className="w-6 h-6 md:w-8 md:h-8" />
                            </div>
                          </div>
                        </Link>
                ))}
              </div>
            ) : (
              <div className="text-center py-8">
                <p className="text-gray-500">{getString('subcategoryCards.noSubcategories')}</p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
};

export default SubcategoryCards;
