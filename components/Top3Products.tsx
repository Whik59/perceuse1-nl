'use client';

import React, { useState, useEffect, useMemo } from 'react';
import Image from 'next/image';
import { Star, Award, Clock, ChevronDown, ChevronUp } from 'lucide-react';
import generalStrings from '../locales/general.json';
import { getString } from '../lib/utils';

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
  reviewCount?: number;
}

interface Top3ProductsProps {
  title: string;
  products: Top3Product[];
  categorySlug?: string;
}

const WEEK_MS = 7 * 24 * 60 * 60 * 1000;

const hashString = (value: string) => {
  let hash = 0;
  for (let i = 0; i < value.length; i++) {
    hash = (hash << 5) - hash + value.charCodeAt(i);
    hash |= 0; // Convert to 32bit integer
  }
  return hash >>> 0;
};

const createSeed = (categorySlug?: string) => {
  const weekNumber = Math.floor(Date.now() / WEEK_MS);
  const slugHash = categorySlug ? hashString(categorySlug) : 0;
  return (weekNumber + slugHash) >>> 0;
};

const seededRandom = (seed: number) => {
  let x = seed || 1;
  return () => {
    x += 0x6D2B79F5;
    let t = Math.imul(x ^ (x >>> 15), 1 | x);
    t ^= t + Math.imul(t ^ (t >>> 7), 61 | t);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

const rotateProductsWeekly = (products: Top3Product[], categorySlug?: string) => {
  if (!products.length) return [];
  const seed = createSeed(categorySlug);
  const random = seededRandom(seed);
  const shuffled = [...products];
  
  for (let i = shuffled.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
  }

  return shuffled;
};

// Helper function to parse price and calculate artificial original price for discount display
const calculateDiscountPrice = (priceString: string, discountPercent: number) => {
  // Extract numeric value from price string (handles "1158,97€", "1158.97 €", etc.)
  // Remove spaces (French thousand separators) and convert comma to dot
  const cleanPrice = priceString.replace(/\s/g, '').replace(',', '.');
  const priceMatch = cleanPrice.match(/(\d+\.?\d*)/);
  if (!priceMatch) return { original: priceString, current: priceString, discount: 0 };
  
  // The priceString is the REAL price (current price)
  const currentPrice = parseFloat(priceMatch[1]);
  
  // Calculate artificial original price (higher) to show discount
  // Formula: originalPrice = currentPrice / (1 - discountPercent / 100)
  // Example: if currentPrice = 1158.97 and discount = 25%, originalPrice = 1158.97 / 0.75 = 1545.29
  const originalPrice = currentPrice / (1 - discountPercent / 100);
  
  // Format back to French price format (with space as thousand separator)
  const formatPrice = (price: number) => {
    const parts = price.toFixed(2).split('.');
    const integerPart = parts[0];
    const decimalPart = parts[1];
    // Add space as thousand separator for numbers >= 1000
    const formattedInteger = integerPart.length > 3 
      ? integerPart.replace(/\B(?=(\d{3})+(?!\d))/g, ' ')
      : integerPart;
    return formattedInteger + ',' + decimalPart + '€';
  };
  
  const formattedCurrent = formatPrice(currentPrice);
  const formattedOriginal = formatPrice(originalPrice);
  
  return {
    original: formattedOriginal,  // Artificial original price (barré)
    current: formattedCurrent,     // Real current price (main price)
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

const Top3Products: React.FC<Top3ProductsProps> = ({ title, products, categorySlug }) => {
  // Display up to 10 products for richer rankings while keeping the layout manageable
  const MAX_PRODUCTS = 10;

  // All hooks must be called before any early returns
  const limitedProducts = useMemo(
    () => products?.slice(0, MAX_PRODUCTS) || [],
    [products]
  );

  // Rotate rankings weekly in a deterministic way for each category
  const rotatedProducts = useMemo(
    () => rotateProductsWeekly(limitedProducts, categorySlug || title),
    [limitedProducts, categorySlug, title]
  );
  
  // Generate consistent discount for each product (25-35%)
  const productDiscounts = useMemo(
    () =>
      rotatedProducts.map((_, index) => {
        const baseDiscount = 25 + (index % 11);
    return baseDiscount;
      }),
    [rotatedProducts]
  );

  const [openIndex, setOpenIndex] = useState<number | null>(null);
  const toggleCard = (index: number) => {
    setOpenIndex(prev => (prev === index ? null : index));
  };

  const categoryName = useMemo(() => {
    if (!title) return '';
    const match = title.match(/Avis, tests ?: ?les meilleurs\s+(.*)/i);
    if (match && match[1]) {
      return match[1].trim();
    }
    return title.trim();
  }, [title]);

  // Use the title and description from the props, or fallback to localized strings
  const heroTitle = title || getString('topProducts.hero.title', { categoryName });
  const heroDescription = getString('topProducts.hero.description') || getString('categoryPage.hero.subtitle') || 'Comparatif expert, avis détaillés et meilleures offres vérifiées pour choisir le produit idéal.';

  // Early return check after all hooks
  if (!products || products.length === 0) {
    return null;
  }

  return (
    <div className="bg-white rounded-3xl shadow-xl border border-orange-200/80 overflow-hidden">
      <div className="px-4 pt-4 sm:px-6 lg:px-8 lg:pt-6">
        {/* Header Section - Text Left, Smaller Image Right - No Frame */}
        <div className="pb-4 lg:pb-5 mb-4 lg:mb-5">
          <div className="grid grid-cols-1 lg:grid-cols-[1fr_auto] gap-4 lg:gap-6 items-center">
            {/* Left Column - Text Content (Left Aligned) */}
            <div className="space-y-2 text-left">
              <h1 className="text-xl md:text-2xl lg:text-3xl font-bold text-[#FF8A00] leading-tight">
                {heroTitle}
              </h1>
              <p className="text-sm md:text-base text-[#232F3E] leading-relaxed font-medium">
                {heroDescription}
              </p>
            </div>

            {/* Right Column - Smaller Image (hero2.png) */}
            <div className="relative w-full lg:w-[200px] h-[240px] sm:h-[260px] md:h-[280px] lg:h-[140px] rounded-lg overflow-hidden order-first lg:order-last flex-shrink-0">
              <div className="absolute inset-0 w-full h-full lg:h-[140%] lg:-top-[20%]">
                <Image
                  src="/hero2.png"
                  alt={`${title} visuel`}
                  fill
                  className="object-contain lg:object-cover"
                  style={{ objectPosition: 'center center' }}
                  sizes="(max-width: 640px) 100vw, (max-width: 1024px) 100vw, 200px"
                  loading="lazy"
                  priority={false}
                />
              </div>
            </div>
          </div>
        </div>
      </div>

      <div id="top-products-grid" className="px-4 py-5 sm:px-5 sm:py-6 lg:px-8">
        <div className="grid gap-5 md:grid-cols-2">
          {rotatedProducts.map((product, index) => {
            const discount = productDiscounts[index];
            const displayRank = index + 1;
            const priceInfo = calculateDiscountPrice(product.price, discount);

            return (
              <div
                key={index}
                className="flex flex-col rounded-2xl border border-orange-100 bg-gradient-to-br from-orange-50/40 via-white to-orange-100/20 p-4 sm:p-6 shadow-sm hover:shadow-lg transition-shadow duration-200"
              >
                <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between mb-3">
                  <div className="flex items-center gap-3 sm:flex-1">
                    <div className="relative w-10 h-10 sm:w-12 sm:h-12 rounded-full border-4 border-white shadow-md overflow-hidden">
                      <div className="absolute inset-0 bg-gradient-to-br from-orange-500 to-orange-400"></div>
                      <span className="relative z-10 flex items-center justify-center w-full h-full text-lg font-extrabold text-white">
                        {displayRank}
                      </span>
                    </div>
                    <h3 className="text-base sm:text-lg font-semibold text-[#E47911] leading-snug underline decoration-[#FF9900] underline-offset-4">
                      {product.name}
                    </h3>
                  </div>

                  <button
                    type="button"
                    onClick={() => toggleCard(index)}
                    className="self-start inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-orange-200 bg-white text-orange-600 text-xs font-semibold hover:bg-orange-50 transition-colors"
                    aria-expanded={openIndex === index}
                  >
                    {openIndex === index ? getString('product.hideDetails') : getString('product.showDetails')}
                    {openIndex === index ? (
                      <ChevronUp className="w-4 h-4" />
                    ) : (
                      <ChevronDown className="w-4 h-4" />
                    )}
                  </button>
                </div>

                <div className="flex flex-col sm:flex-row-reverse gap-4">
                  <div className="flex-shrink-0">
                    <div className="relative w-28 h-28 sm:w-32 sm:h-32 bg-white rounded-2xl border border-orange-100 shadow-inner overflow-hidden">
                      {product.image ? (
                        <Image
                          src={product.image}
                          alt={product.name}
                          fill
                          className="object-contain p-4"
                          sizes="144px"
                        />
                      ) : (
                        <div className="w-full h-full flex items-center justify-center">
                          <Award className="w-12 h-12 text-orange-500" />
                        </div>
                      )}
                    </div>
                  </div>

                  <div className="flex-1 space-y-3">
                    <div className="flex items-center gap-3 flex-wrap">
                      <div className="flex items-center gap-1 bg-orange-100 border border-orange-300 rounded-full px-2.5 py-0.5">
                        <Star className="w-3.5 h-3.5 text-[#FF9900] fill-[#FF9900]" />
                        <span className="text-xs font-semibold text-gray-900">
                          {product.rating}
                        </span>
                      </div>
                      <span className="text-xs text-gray-500">
                        {product.reviewCount 
                          ? getString('product.verifiedPositiveReviews', { count: product.reviewCount.toLocaleString() })
                          : getString('product.verifiedPositiveReviews', { count: (product.pros?.length || 0).toString() })}
                      </span>
                    </div>

                    {openIndex !== index ? (
                    <p className="text-xs sm:text-sm text-gray-700 leading-relaxed line-clamp-3">
                      {product.review}
                    </p>
                    ) : (
                      <p className="text-xs sm:text-sm text-gray-700 leading-relaxed">
                        {product.review}
                      </p>
                    )}

                    <div className="flex flex-wrap items-center gap-2">
                      <CountdownTimer productIndex={index} />
                      <div className="flex flex-wrap items-center gap-1">
                        <span className="text-[11px] sm:text-xs text-gray-500 line-through">
                          {priceInfo.original}
                        </span>
                        <span className="text-base sm:text-lg font-bold text-[#E47911]">
                          {priceInfo.current}
                        </span>
                        <span className="inline-flex items-center px-1.5 py-0.5 rounded-md bg-orange-100 border border-orange-300 text-[#C45500] text-[11px] font-bold">
                          -{priceInfo.discount}%
                        </span>
                      </div>
                    </div>
                  </div>
                </div>

                {openIndex === index && (
                  <div className="mt-3 space-y-3">
                    <div>
                      <h4 className="text-sm font-semibold text-gray-900 mb-1.5">
                        {getString('product.expertReview')}
                      </h4>
                      <p className="text-sm text-gray-700 leading-relaxed whitespace-pre-line">
                        {product.review}
                      </p>
                    </div>

                    {(product.pros?.length || product.cons?.length) && (
                      <div className="grid grid-cols-1 gap-2.5">
                        {product.pros && product.pros.length > 0 && (
                          <div className="rounded-xl border border-emerald-100 bg-emerald-50/70 p-2.5">
                            <h5 className="text-xs font-bold uppercase text-emerald-700 tracking-wide mb-2">
                              {getString('product.pros')}
                            </h5>
                            <ul className="space-y-1 text-xs text-emerald-700">
                              {product.pros.map((pro, idx) => (
                                <li key={idx} className="flex gap-2">
                                  <span className="text-emerald-500 mt-1">•</span>
                                  <span>{pro}</span>
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}

                        {product.cons && product.cons.length > 0 && (
                          <div className="rounded-xl border border-red-100 bg-red-50/70 p-2.5">
                            <h5 className="text-xs font-bold uppercase text-red-700 tracking-wide mb-2">
                              {getString('product.cons')}
                            </h5>
                            <ul className="space-y-1 text-xs text-red-700">
                              {product.cons.map((con, idx) => (
                                <li key={idx} className="flex gap-2">
                                  <span className="text-red-500 mt-1">•</span>
                                  <span>{con}</span>
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}

                {product.amazonUrl && (() => {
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
                      className="mt-4 flex w-full items-center justify-center gap-1.5 bg-orange-500 hover:bg-orange-600 text-white font-bold px-3.5 py-2.5 rounded-lg transition-all duration-200 hover:scale-[1.02] text-sm sm:text-base shadow-md hover:shadow-xl"
                    >
                      <svg className="w-4.5 h-4.5 sm:w-5.5 sm:h-5.5" viewBox="2.167 .438 251.038 259.969" xmlns="http://www.w3.org/2000/svg">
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
            );
          })}
        </div>
      </div>
    </div>
  );
};

export default Top3Products;

