'use client';

import React, { useEffect, useMemo, useState } from 'react';
import Image from 'next/image';
import { Lightbulb, ChevronDown, ChevronUp } from 'lucide-react';
import { Category } from '../lib/types';
import { getString } from '../lib/utils';

interface SubcategoryComparisonSection {
  name: string;
  summary: string;
  pros?: string[];
  cons?: string[];
  bestFor?: string[];
  verdict?: string;
}

interface SubcategoryComparisonProps {
  title: string;
  commonFeatures?: string;
  comparison?: string;
  comparisonSummary?: string;
  sections?: SubcategoryComparisonSection[];
  decisionTips?: string[];
  categories?: Category[];
  currentCategoryId?: number;
  subcategoryImages?: Record<number, { imageUrl?: string; description?: string; categoryNameCanonical?: string; name?: string }>;
}

interface ComparisonVisual {
  name: string;
  description?: string;
  imageUrl?: string;
}

const SubcategoryComparison: React.FC<SubcategoryComparisonProps> = ({
  title,
  commonFeatures,
  comparison,
  comparisonSummary,
  sections,
  decisionTips,
  categories,
  currentCategoryId,
  subcategoryImages
}) => {
  const [primaryVisual, setPrimaryVisual] = useState<ComparisonVisual | null>(null);
  const [secondaryVisual, setSecondaryVisual] = useState<ComparisonVisual | null>(null);
  const [openSectionIndex, setOpenSectionIndex] = useState<number | null>(0);

  const [primaryName, secondaryName] = useMemo(() => {
    if (!title?.includes('VS')) {
      return [title || '', ''];
    }
    return title.split('VS').map(part => part.trim());
  }, [title]);

  const findCategoryByName = (name?: string): Category | undefined => {
    if (!name || !categories) return undefined;
    const normalized = name.toLowerCase();
    return categories.find(cat => 
      (cat.categoryId === currentCategoryId && cat.categoryNameCanonical?.toLowerCase() === normalized) ||
      cat.categoryNameCanonical?.toLowerCase() === normalized ||
      cat.name?.toLowerCase() === normalized
    );
  };

  const loadImageForCategory = async (category?: Category): Promise<string | undefined> => {
    if (!category?.categoryId) return undefined;

    if (subcategoryImages && subcategoryImages[category.categoryId]) {
      return subcategoryImages[category.categoryId].imageUrl;
    }

    try {
      const response = await fetch(`/api/products/by-category/${category.categoryId}`);
      if (!response.ok) return undefined;

      const products = await response.json();
      for (const product of products) {
        if (product?.imagePaths?.length > 0) {
          return product.imagePaths[0];
        }
      }
    } catch (error) {
      console.error(`Error loading products for comparison image (category ${category.categoryId}):`, error);
    }

    return undefined;
  };

  useEffect(() => {
    let isMounted = true;

    const buildVisuals = async () => {
      const primaryCategory =
        categories?.find(cat => cat.categoryId === currentCategoryId) ||
        findCategoryByName(primaryName);

      const secondaryCategory = findCategoryByName(secondaryName);

      const primaryImageData = primaryCategory?.categoryId && subcategoryImages
        ? subcategoryImages[primaryCategory.categoryId]
        : undefined;
      const secondaryImageData = secondaryCategory?.categoryId && subcategoryImages
        ? subcategoryImages[secondaryCategory.categoryId]
        : undefined;

      const [primaryImage, secondaryImage] = await Promise.all([
        loadImageForCategory(primaryCategory),
        loadImageForCategory(secondaryCategory)
      ]);

      if (!isMounted) return;

      setPrimaryVisual(
        primaryCategory
          ? {
              name: primaryCategory.categoryNameCanonical || primaryName,
              description: primaryImageData?.description || primaryCategory.description,
              imageUrl: primaryImageData?.imageUrl || primaryImage
            }
          : primaryName
          ? { name: primaryName }
          : null
      );

      setSecondaryVisual(
        secondaryCategory
          ? {
              name: secondaryCategory.categoryNameCanonical || secondaryName,
              description: secondaryImageData?.description || secondaryCategory.description,
              imageUrl: secondaryImageData?.imageUrl || secondaryImage
            }
          : secondaryName
          ? { name: secondaryName }
          : null
      );
    };

    buildVisuals();

    return () => {
      isMounted = false;
    };
  }, [categories, currentCategoryId, primaryName, secondaryName, subcategoryImages]);
  const hasStructuredContent = sections && sections.length > 0;
  if (!comparison && !hasStructuredContent) {
    return null;
  }

  return (
    <div className="bg-white rounded-xl shadow-lg border border-gray-200 overflow-hidden">
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-600 to-blue-700 px-6 py-4">
        <h2 className="text-2xl font-bold text-white text-center">
          {title}
        </h2>
      </div>

      {/* Content */}
      <div className="p-6 space-y-8">
        {/* Visual Comparison */}
        {(primaryVisual?.imageUrl || secondaryVisual?.imageUrl) && (
          <div className="flex items-center justify-center gap-4 sm:gap-6">
            {/* Primary Image */}
            {primaryVisual?.imageUrl && (
              <div className="relative flex-1 max-w-xs h-48 sm:h-56 rounded-[32px] overflow-hidden shadow-2xl ring-4 ring-blue-50 bg-white">
                <Image
                  src={primaryVisual.imageUrl}
                  alt={primaryVisual.name || "Comparaison"}
                  fill
                  className="object-contain"
                  sizes="(max-width: 640px) 50vw, 320px"
                  priority={false}
                />
              </div>
            )}
            
            {/* VS Badge */}
            <div className="flex-shrink-0">
              <div className="bg-gradient-to-br from-blue-600 to-blue-700 text-white font-bold text-lg sm:text-xl px-4 py-2 sm:px-6 sm:py-3 rounded-full shadow-lg ring-4 ring-blue-50">
                VS
              </div>
            </div>
            
            {/* Secondary Image */}
            {secondaryVisual?.imageUrl && (
              <div className="relative flex-1 max-w-xs h-48 sm:h-56 rounded-[32px] overflow-hidden shadow-2xl ring-4 ring-blue-50 bg-white">
                <Image
                  src={secondaryVisual.imageUrl}
                  alt={secondaryVisual.name || "Comparaison"}
                  fill
                  className="object-contain"
                  sizes="(max-width: 640px) 50vw, 320px"
                  priority={false}
                />
              </div>
            )}
          </div>
        )}

        {/* Common Features */}
        {commonFeatures && (
          <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
            <div className="flex items-start gap-3">
              <Lightbulb className="w-6 h-6 text-blue-600 flex-shrink-0 mt-1" />
              <p className="text-gray-700 leading-relaxed">
                {commonFeatures}
              </p>
            </div>
          </div>
        )}

        {/* Structured Comparison */}
        {hasStructuredContent ? (
          <div className="space-y-6">
            {comparisonSummary && (
              <div className="p-4 bg-blue-50/60 border border-blue-200/70 rounded-xl shadow-sm">
                <h3 className="text-blue-800 font-semibold text-lg mb-2">
                  {getString('subcategoryComparison.quickSummary')}
                </h3>
                <p className="text-gray-700 leading-relaxed">
                  {comparisonSummary}
                </p>
              </div>
            )}

            <div className="space-y-4">
              {sections?.map((section, index) => {
                const isOpen = openSectionIndex === index;

                return (
                  <div
                    key={index}
                    className={`rounded-2xl border transition-all duration-200 ${
                      isOpen
                        ? 'border-blue-300 bg-blue-50 shadow-md'
                        : 'border-slate-200 bg-white hover:border-blue-200 hover:bg-blue-50/40'
                    }`}
                  >
                    <button
                      onClick={() =>
                        setOpenSectionIndex(isOpen ? null : index)
                      }
                      className="w-full text-left px-4 sm:px-6 py-4 flex items-center justify-between gap-4"
                    >
                      <div className="flex-1">
                        <p className="text-xs uppercase tracking-wide text-blue-500 font-semibold mb-1">
                          {getString('subcategoryComparison.option')} {index + 1}
                        </p>
                        <h3 className="text-base sm:text-lg font-semibold text-slate-900 leading-snug">
                          {section.name}
                        </h3>
                        <p className="text-sm text-slate-600 mt-1">
                          {section.summary}
                        </p>
                      </div>
                      <div className="flex-shrink-0 text-blue-500">
                        {isOpen ? (
                          <ChevronUp className="w-5 h-5" />
                        ) : (
                          <ChevronDown className="w-5 h-5" />
                        )}
                      </div>
                    </button>

                    {isOpen && (
                      <div className="px-4 sm:px-6 pb-5 pt-1 bg-white space-y-5">
                        <div className="grid gap-4 md:grid-cols-2">
                          {section.pros && section.pros.length > 0 && (
                            <div className="rounded-xl border border-green-200 bg-green-50/60 p-4">
                              <h4 className="text-sm uppercase tracking-wide text-green-700 font-semibold mb-2">
                                {getString('product.pros')}
                              </h4>
                              <ul className="space-y-2 text-slate-700 text-sm leading-relaxed">
                                {section.pros.map((item, idx) => (
                                  <li key={idx} className="flex gap-2">
                                    <span className="text-green-500 mt-1">•</span>
                                    <span>{item}</span>
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}

                          {section.cons && section.cons.length > 0 && (
                            <div className="rounded-xl border border-rose-200 bg-rose-50/60 p-4">
                              <h4 className="text-sm uppercase tracking-wide text-rose-700 font-semibold mb-2">
                                {getString('subcategoryComparison.cons')}
                              </h4>
                              <ul className="space-y-2 text-slate-700 text-sm leading-relaxed">
                                {section.cons.map((item, idx) => (
                                  <li key={idx} className="flex gap-2">
                                    <span className="text-rose-500 mt-1">•</span>
                                    <span>{item}</span>
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}
                        </div>

                        {section.bestFor && section.bestFor.length > 0 && (
                          <div className="rounded-xl border border-blue-200 bg-blue-50/50 p-4">
                            <h4 className="text-sm uppercase tracking-wide text-blue-700 font-semibold mb-2">
                              {getString('subcategoryComparison.bestFor')}
                            </h4>
                            <ul className="space-y-2 text-slate-700 text-sm leading-relaxed">
                              {section.bestFor.map((item, idx) => (
                                <li key={idx} className="flex gap-2">
                                  <span className="text-blue-500 mt-1">•</span>
                                  <span>{item}</span>
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}

                        {section.verdict && (
                          <div className="p-4 bg-slate-50 rounded-xl border border-slate-200">
                            <p className="text-slate-800 text-sm font-medium">
                              {section.verdict}
                            </p>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            {decisionTips && decisionTips.length > 0 && (
              <div className="border border-blue-200/60 rounded-2xl p-5 bg-blue-50/50">
                <h3 className="text-blue-800 font-semibold text-lg mb-3">
                  {getString('subcategoryComparison.decisionTips')}
                </h3>
                <ul className="list-disc list-inside space-y-1 text-slate-700">
                  {decisionTips.map((tip, index) => (
                    <li key={index}>{tip}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        ) : (
          <div className="prose prose-lg max-w-none">
            <p className="text-gray-700 leading-relaxed whitespace-pre-line">
              {comparison}
            </p>
          </div>
        )}
      </div>
    </div>
  );
};

export default SubcategoryComparison;

