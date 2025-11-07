'use client';

import React, { useState, useEffect } from 'react';
import Image from 'next/image';
import { Star, Award, ChevronDown, ChevronUp, Clock } from 'lucide-react';
import generalStrings from '../locales/general.json';

interface Top3Product {
  rank: number;
  name: string;
  price: string;
  rating: string;
  image: string;
  amazonUrl?: string;
  review: string;
  pros?: string[];
  cons?: string[];
}

interface Top3ProductsProps {
  title: string;
  products: Top3Product[];
}

// Helper function to parse price and calculate discount
const calculateDiscountPrice = (priceString: string, discountPercent: number) => {
  // Extract numeric value from price string (handles "59.0€", "59,00 €", etc.)
  const priceMatch = priceString.replace(',', '.').match(/(\d+\.?\d*)/);
  if (!priceMatch) return { original: priceString, discounted: priceString, discount: 0 };
  
  const originalPrice = parseFloat(priceMatch[1]);
  const discount = originalPrice * (discountPercent / 100);
  const discountedPrice = originalPrice - discount;
  
  // Format back to French price format
  const formattedDiscounted = discountedPrice.toFixed(2).replace('.', ',') + '€';
  const formattedOriginal = originalPrice.toFixed(2).replace('.', ',') + '€';
  
  return {
    original: formattedOriginal,
    discounted: formattedDiscounted,
    discount: Math.round(discountPercent)
  };
};

// Countdown Timer Component (1 hour)
const CountdownTimer: React.FC<{ productIndex: number }> = ({ productIndex }) => {
  const [timeLeft, setTimeLeft] = useState(() => {
    // Initialize with 1 hour for each product, stored in sessionStorage to persist
    const stored = typeof window !== 'undefined' 
      ? sessionStorage.getItem(`countdown_${productIndex}`) 
      : null;
    
    if (stored) {
      const parsed = JSON.parse(stored);
      const now = Date.now();
      const elapsed = Math.floor((now - parsed.timestamp) / 1000);
      const remaining = Math.max(0, 3600 - elapsed); // 1 hour = 3600 seconds
      
      return {
        hours: Math.floor(remaining / 3600),
        minutes: Math.floor((remaining % 3600) / 60),
        seconds: remaining % 60
      };
    }
    
    return { hours: 1, minutes: 0, seconds: 0 };
  });

  useEffect(() => {
    // Save initial timestamp
    if (typeof window !== 'undefined') {
      const timestamp = Date.now();
      sessionStorage.setItem(`countdown_${productIndex}`, JSON.stringify({
        timestamp: timestamp - ((3600 - (timeLeft.hours * 3600 + timeLeft.minutes * 60 + timeLeft.seconds)) * 1000)
      }));
    }
    
    const timer = setInterval(() => {
      setTimeLeft(prev => {
        if (prev.seconds > 0) {
          return { ...prev, seconds: prev.seconds - 1 };
        } else if (prev.minutes > 0) {
          return { ...prev, minutes: prev.minutes - 1, seconds: 59 };
        } else if (prev.hours > 0) {
          return { hours: prev.hours - 1, minutes: 59, seconds: 59 };
        } else {
          // Reset to 1 hour when countdown reaches 0
          return { hours: 1, minutes: 0, seconds: 0 };
        }
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [productIndex]);

  const isUrgent = timeLeft.hours === 0 && timeLeft.minutes < 30;

  return (
    <div className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-lg ${
      isUrgent ? 'bg-red-100 border border-red-300' : 'bg-orange-100 border border-orange-300'
    }`}>
      <Clock className={`w-4 h-4 ${isUrgent ? 'text-red-600' : 'text-orange-600'}`} />
      <span className={`text-xs font-bold ${isUrgent ? 'text-red-700' : 'text-orange-700'}`}>
        {timeLeft.hours}h {timeLeft.minutes.toString().padStart(2, '0')}m {timeLeft.seconds.toString().padStart(2, '0')}s
      </span>
    </div>
  );
};

const Top3Products: React.FC<Top3ProductsProps> = ({ title, products }) => {
  if (!products || products.length === 0) {
    return null;
  }

  // Display up to 7 products (changed to Top 7 for better SEO)
  const limitedProducts = products.slice(0, 7);
  
  // State to track which products are expanded (first one expanded by default)
  const [expandedProducts, setExpandedProducts] = useState<Set<number>>(new Set([0]));
  
  // Generate consistent discount for each product (25-35%)
  const productDiscounts = limitedProducts.map((_, index) => {
    // Use product index to generate a consistent discount between 25-35%
    const baseDiscount = 25 + (index % 11); // This gives us values between 25-35
    return baseDiscount;
  });

  const toggleProduct = (index: number) => {
    setExpandedProducts(prev => {
      const newSet = new Set(prev);
      if (newSet.has(index)) {
        newSet.delete(index);
      } else {
        newSet.add(index);
      }
      return newSet;
    });
  };

  return (
    <div className="bg-white rounded-xl shadow-lg border-2 border-orange-200 overflow-hidden">
      {/* Header - Amazon Orange Theme */}
      <div className="bg-gradient-to-r from-[#FF9900] to-[#FFB84D] px-6 py-4 border-b-2 border-orange-400">
        <h2 className="text-2xl font-bold text-white text-center drop-shadow-md">
          {title}
        </h2>
      </div>

      {/* Products Accordion */}
      <div className="divide-y divide-gray-200">
        {limitedProducts.map((product, index) => {
          const isExpanded = expandedProducts.has(index);
          
          return (
            <div
              key={index}
              className="transition-all duration-200"
            >
              {/* Accordion Header - Always Visible - Amazon Orange Theme */}
              <button
                onClick={() => toggleProduct(index)}
                className="w-full p-4 md:p-6 hover:bg-orange-50 border-l-4 border-transparent hover:border-orange-400 transition-all text-left"
              >
                <div className="flex flex-row gap-3 md:gap-4 items-start">
                  {/* Product Image - Bigger on Mobile */}
                  <div className="flex-shrink-0">
                    <a
                      href={product.amazonUrl || '#'}
                      target="_blank"
                      rel="noopener noreferrer nofollow"
                      className="block"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <div className="relative w-32 h-32 md:w-32 md:h-32 bg-gray-100 rounded-lg overflow-hidden">
                        {product.image ? (
                          <Image
                            src={product.image}
                            alt={product.name}
                            width={128}
                            height={128}
                            className="w-full h-full object-contain"
                            onError={(e) => {
                              e.currentTarget.style.display = 'none';
                            }}
                          />
                        ) : (
                          <div className="w-full h-full flex items-center justify-center">
                            <Award className="w-10 h-10 text-orange-500" />
                          </div>
                        )}
                        {/* Rank Badge - Amazon Orange Theme */}
                        <div className="absolute top-1 left-1 bg-gradient-to-r from-[#FF9900] to-[#FF8C00] rounded-full w-7 h-7 flex items-center justify-center shadow-lg border-2 border-white">
                          <span className="text-white font-bold text-xs">
                            {product.rank}
                          </span>
                        </div>
                      </div>
                    </a>
                  </div>

                  {/* Product Info - Header - Right side on mobile */}
                  <div className="flex-1 min-w-0 flex flex-col justify-between h-32 md:h-auto">
                    {/* Top section: Name and Timer */}
                    <div className="flex-1">
                      <h3 className="text-sm md:text-base lg:text-lg font-semibold text-gray-900 mb-1.5 md:mb-2 line-clamp-2">
                        {product.name}
                      </h3>
                      
                      {/* Countdown Timer */}
                      <div className="mb-1.5 md:mb-2">
                        <CountdownTimer productIndex={index} />
                      </div>
                    </div>
                    
                    {/* Bottom section: Rating, Price, Button */}
                    <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between md:gap-3 flex-wrap">
                      {/* Left side: Rating and Price */}
                      <div className="flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-3 flex-wrap">
                      {/* Rating - Amazon Orange Theme */}
                      <div className="flex items-center space-x-1">
                        <Star className="w-4 h-4 text-[#FF9900] fill-[#FF9900]" />
                        <span className="text-xs md:text-sm font-semibold text-gray-900">
                          {product.rating}
                        </span>
                      </div>
                        
                        {/* Price with Discount */}
                        <div className="flex items-center gap-2 flex-wrap">
                          {(() => {
                            const discount = productDiscounts[index];
                            const priceInfo = calculateDiscountPrice(product.price, discount);
                            return (
                              <>
                                {/* Original Price (Crossed Out) */}
                                <span className="text-xs md:text-sm text-gray-500 line-through">
                                  {priceInfo.original}
                                </span>
                              {/* Discounted Price - Amazon Orange Theme */}
                              <span className="text-lg md:text-xl lg:text-2xl font-bold text-[#E47911]">
                                {priceInfo.discounted}
                              </span>
                              {/* Discount Badge - Amazon Orange Theme */}
                              <span className="inline-flex items-center px-1.5 py-0.5 md:px-2 md:py-1 rounded-md bg-orange-100 border border-orange-300 text-[#C45500] text-xs font-bold">
                                -{priceInfo.discount}%
                              </span>
                              </>
                            );
                          })()}
                        </div>
                      </div>
                      
                      {/* Right side: Amazon Button - Centered on desktop */}
                      {product.amazonUrl && (() => {
                        // Get different CTA for each product to avoid spammy repetition
                        const ctas = (generalStrings as any)?.topProducts?.ctas || [];
                        const mobileCta = (generalStrings as any)?.topProducts?.mobileCta || 'Voir la promotion !';
                        const ctaText = Array.isArray(ctas) && ctas.length > 0 
                          ? ctas[index % ctas.length] 
                          : 'Voir la promotion !';
                        
                        return (
                          <a
                            href={product.amazonUrl}
                            target="_blank"
                            rel="noopener noreferrer nofollow"
                            className="inline-flex items-center justify-center gap-1.5 md:gap-3 bg-orange-500 hover:bg-orange-600 text-white font-bold px-3 py-1.5 md:px-6 md:py-3 rounded-lg transition-all duration-200 hover:scale-105 text-xs md:text-base lg:text-lg whitespace-nowrap shadow-md hover:shadow-lg"
                            onClick={(e) => e.stopPropagation()}
                          >
                            {/* Amazon Icon */}
                            <svg className="w-4 h-4 md:w-6 md:h-6" viewBox="2.167 .438 251.038 259.969" xmlns="http://www.w3.org/2000/svg">
                              <g fill="none" fillRule="evenodd">
                                <path d="m221.503 210.324c-105.235 50.083-170.545 8.18-212.352-17.271-2.587-1.604-6.984.375-3.169 4.757 13.928 16.888 59.573 57.593 119.153 57.593 59.621 0 95.09-32.532 99.527-38.207 4.407-5.627 1.294-8.731-3.16-6.872zm29.555-16.322c-2.826-3.68-17.184-4.366-26.22-3.256-9.05 1.078-22.634 6.609-21.453 9.93.606 1.244 1.843.686 8.06.127 6.234-.622 23.698-2.826 27.337 1.931 3.656 4.79-5.57 27.608-7.255 31.288-1.628 3.68.622 4.629 3.68 2.178 3.016-2.45 8.476-8.795 12.14-17.774 3.639-9.028 5.858-21.622 3.71-24.424z" fill="#FFFFFF" fillRule="nonzero"/>
                                <path d="m150.744 108.13c0 13.141.332 24.1-6.31 35.77-5.361 9.489-13.853 15.324-23.341 15.324-12.952 0-20.495-9.868-20.495-24.432 0-28.75 25.76-33.968 50.146-33.968zm34.015 82.216c-2.23 1.992-5.456 2.135-7.97.806-11.196-9.298-13.189-13.615-19.356-22.487-18.502 18.882-31.596 24.527-55.601 24.527-28.37 0-50.478-17.506-50.478-52.565 0-27.373 14.85-46.018 35.96-55.126 18.313-8.066 43.884-9.489 63.43-11.718v-4.365c0-8.018.616-17.506-4.08-24.432-4.128-6.215-12.003-8.777-18.93-8.777-12.856 0-24.337 6.594-27.136 20.257-.57 3.037-2.799 6.026-5.835 6.168l-32.735-3.51c-2.751-.618-5.787-2.847-5.028-7.07 7.543-39.66 43.36-51.616 75.43-51.616 16.415 0 37.858 4.365 50.81 16.795 16.415 15.323 14.849 35.77 14.849 58.02v52.565c0 15.798 6.547 22.724 12.714 31.264 2.182 3.036 2.657 6.69-.095 8.966-6.879 5.74-19.119 16.415-25.855 22.393l-.095-.095" fill="#FFFFFF"/>
                              </g>
                            </svg>
                            <span className="hidden sm:inline">{ctaText}</span>
                            <span className="sm:hidden">{mobileCta}</span>
                          </a>
                        );
                      })()}
                    </div>
                  </div>

                  {/* Chevron Icon */}
                  <div className="flex-shrink-0 self-center md:self-auto">
                    {isExpanded ? (
                      <ChevronUp className="w-5 h-5 md:w-6 md:h-6 text-gray-600" />
                    ) : (
                      <ChevronDown className="w-5 h-5 md:w-6 md:h-6 text-gray-600" />
                    )}
                  </div>
                </div>
              </button>

              {/* Accordion Content - Expandable */}
              {isExpanded && (
                <div className="px-6 pb-6 pt-0 animate-in slide-in-from-top-2 duration-200">
                  <div className="border-t border-gray-200 pt-6">
                    {/* Review */}
                    <p className="text-gray-700 leading-relaxed mb-6">
                      {product.review}
                    </p>

                    {/* Pros and Cons */}
                    {(product.pros && product.pros.length > 0) || (product.cons && product.cons.length > 0) ? (
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
                        {/* Pros */}
                        {product.pros && product.pros.length > 0 && (
                          <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                            <h4 className="text-lg font-semibold text-green-800 mb-3 flex items-center gap-2">
                              <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                              </svg>
                              Points forts
                            </h4>
                            <ul className="space-y-2">
                              {product.pros.map((pro, idx) => (
                                <li key={idx} className="text-green-700 flex items-start gap-2">
                                  <span className="text-green-500 mt-1">•</span>
                                  <span>{pro}</span>
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}

                        {/* Cons */}
                        {product.cons && product.cons.length > 0 && (
                          <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                            <h4 className="text-lg font-semibold text-red-800 mb-3 flex items-center gap-2">
                              <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                              </svg>
                              Points faibles
                            </h4>
                            <ul className="space-y-2">
                              {product.cons.map((con, idx) => (
                                <li key={idx} className="text-red-700 flex items-start gap-2">
                                  <span className="text-red-500 mt-1">•</span>
                                  <span>{con}</span>
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    ) : null}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default Top3Products;

