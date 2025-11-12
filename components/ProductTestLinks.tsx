'use client';

import React, { useState, useMemo } from 'react';
import Link from 'next/link';
import Image from 'next/image';
import { ArrowRight, TestTube, ChevronDown, ChevronUp } from 'lucide-react';
import { Product } from '../lib/types';
import { getString } from '../lib/utils';

interface ProductTestLinksProps {
  products: Product[];
  title?: string;
  maxProducts?: number;
}

const ProductTestLinks: React.FC<ProductTestLinksProps> = ({ 
  products, 
  title,
  maxProducts = 6
}) => {
  const [showAll, setShowAll] = useState(false);
  const defaultTitle = getString('productTestLinks.title');
  const displayTitle = title || defaultTitle;

  // Filter, sort by review count, and prepare products
  const { sortedProducts, displayedProducts, hasMore } = useMemo(() => {
    // Filter products that have been enhanced (have slug and are published)
    const validProducts = products
      .filter(product => product.slug && product.publish !== false)
      // Sort by review count (highest first)
      .sort((a, b) => {
        const aReviews = a.amazonReviewCount || 0;
        const bReviews = b.amazonReviewCount || 0;
        return bReviews - aReviews; // Descending order
      });

    const sorted = validProducts;
    const displayed = showAll ? sorted : sorted.slice(0, maxProducts);
    const hasMore = sorted.length > maxProducts;

    return {
      sortedProducts: sorted,
      displayedProducts: displayed,
      hasMore
    };
  }, [products, showAll, maxProducts]);

  if (sortedProducts.length === 0) {
    return null;
  }

  return (
    <div className="bg-gradient-to-br from-slate-50 to-gray-50 py-12 border-t border-gray-200">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center space-x-3">
            <TestTube className="w-6 h-6 text-orange-600" />
            <h2 className="text-2xl font-bold text-slate-900">
              {displayTitle}
            </h2>
            <span className="text-sm text-gray-500 font-normal">
              ({sortedProducts.length} {sortedProducts.length === 1 ? getString('product.product') : getString('product.productPlural')})
            </span>
          </div>
        </div>

        {/* Product Links Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {displayedProducts.map((product) => {
            // Get product image - try multiple sources
            const productImage = (product.imagePaths && product.imagePaths.length > 0) 
                              ? product.imagePaths[0]
                              : (product as any).images?.[0] || 
                                '/placeholder-product.jpg';
            
            // Get product name - try multiple sources
            const productName = (product as any).name || product.title || 'Product';
            
            return (
              <Link
                key={product.productId}
                href={`/product/${product.slug}`}
                className="group flex items-start gap-4 p-4 bg-white rounded-lg border border-gray-200 hover:border-orange-400 hover:shadow-lg transition-all duration-200"
              >
                {/* Product Image */}
                <div className="flex-shrink-0 w-16 h-16 relative rounded-md overflow-hidden bg-white border border-gray-200">
                  {productImage && productImage !== '/placeholder-product.jpg' ? (
                    <Image
                      src={productImage}
                      alt={productName}
                      width={64}
                      height={64}
                      className="w-full h-full object-contain group-hover:scale-105 transition-transform duration-200"
                      loading="lazy"
                      unoptimized={productImage.startsWith('http')}
                    />
                  ) : (
                    <div className="w-full h-full flex items-center justify-center bg-gray-100">
                      <TestTube className="w-6 h-6 text-gray-400" />
                    </div>
                  )}
                </div>
                
                {/* Product Info */}
                <div className="flex-1 min-w-0">
                  <h3 className="text-base font-semibold text-gray-900 group-hover:text-orange-600 transition-colors line-clamp-2 mb-2">
                    {productName}
                  </h3>
                  {product.amazonReviewCount && product.amazonReviewCount > 0 && (
                    <p className="text-sm text-gray-500 flex items-center gap-1">
                      <span className="font-medium">{product.amazonReviewCount.toLocaleString()}</span>
                      <span>{getString('product.review')}</span>
                    </p>
                  )}
                </div>
                
                {/* Arrow Icon */}
                <ArrowRight className="w-5 h-5 text-gray-400 group-hover:text-orange-600 group-hover:translate-x-1 transition-all duration-200 flex-shrink-0 mt-1" />
              </Link>
            );
          })}
        </div>

        {/* Show More/Less Button */}
        {hasMore && (
          <div className="mt-6 flex justify-center">
            <button
              onClick={() => setShowAll(!showAll)}
              className="flex items-center gap-2 px-6 py-3 bg-white border border-gray-300 rounded-lg hover:border-orange-400 hover:bg-orange-50 transition-all duration-200 text-gray-700 hover:text-orange-600 font-medium"
            >
              {showAll ? (
                <>
                  <ChevronUp className="w-5 h-5" />
                  {getString('productTestLinks.showLess')}
                </>
              ) : (
                <>
                  <ChevronDown className="w-5 h-5" />
                  {getString('productTestLinks.showAll', { count: sortedProducts.length.toString() })}
                </>
              )}
            </button>
          </div>
        )}

        {/* Footer Note */}
        <div className="mt-8 pt-6 border-t border-gray-200">
          <p className="text-sm text-gray-500 text-center">
            {getString('productTestLinks.footer')}
          </p>
        </div>
      </div>
    </div>
  );
};

export default ProductTestLinks;

