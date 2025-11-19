'use client';

import React, { useState } from 'react';
import {
  CheckCircle,
  Lightbulb,
  Target,
  Shield,
  TrendingUp,
  ChevronDown,
  ChevronUp
} from 'lucide-react';
import { getString } from '../lib/utils';

interface BuyingGuideSection {
  heading: string;
  content: string;
}

interface BuyingGuideProps {
  title: string;
  sections: BuyingGuideSection[];
}

const BuyingGuide: React.FC<BuyingGuideProps> = ({ title, sections }) => {
  // Hooks must be called before any early returns
  const [openSection, setOpenSection] = useState<number | null>(null);

  const getIcon = (index: number) => {
    const icons = [CheckCircle, Lightbulb, Target, Shield, TrendingUp];
    return icons[index % icons.length];
  };

  // Early return check after hooks
  if (!sections || sections.length === 0) {
    return null;
  }

  const toggleSection = (index: number) => {
    setOpenSection(prev => (prev === index ? null : index));
  };

  return (
    <div className="space-y-6">
      <div className="rounded-3xl bg-gradient-to-r from-orange-500 via-orange-600 to-orange-700 px-6 py-8 text-white shadow-lg">
        <p className="text-xs uppercase tracking-[0.3em] font-semibold text-white/70 mb-3">
          {getString('buyingGuide.label')}
        </p>
        <h2 className="text-3xl sm:text-4xl font-bold leading-tight mb-4">
          {title}
        </h2>
        <p className="text-sm sm:text-base text-white/90">
          {getString('buyingGuide.lead')}
        </p>
      </div>

      <div className="space-y-4">
        {sections.map((section, index) => {
          const IconComponent = getIcon(index);
          const isOpen = openSection === index;

          return (
            <div
              key={index}
              className={`rounded-2xl border transition-all duration-200 ${
                isOpen
                  ? 'border-orange-300 bg-orange-50 shadow-md'
                  : 'border-gray-200 bg-white hover:border-orange-200 hover:bg-orange-50/40'
              }`}
            >
              <button
                type="button"
                onClick={() => toggleSection(index)}
                aria-expanded={isOpen}
                className="group w-full px-4 sm:px-6 py-4 flex items-center justify-between text-left gap-4"
              >
                <div className="flex items-start gap-4">
                  <div
                    className={`w-12 h-12 rounded-full flex items-center justify-center transition-colors ${
                      isOpen ? 'bg-orange-500 text-white' : 'bg-orange-100 text-orange-600'
                    }`}
                  >
                    <IconComponent className="w-6 h-6" />
                  </div>
                  <div>
                    <p className="text-xs uppercase tracking-wide text-orange-500 font-semibold">
                      {`Conseil ${index + 1}`}
                    </p>
                    <h3 className="text-base sm:text-lg font-semibold text-gray-900 leading-snug">
                      {section.heading}
                    </h3>
                    {!isOpen && (
                      <span className="text-xs font-medium text-orange-600 mt-1 group-hover:underline">
                        {getString('categories.clickToShowAdvice')}
                      </span>
                    )}
                  </div>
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
                className={`px-4 sm:px-6 pb-5 text-gray-700 transition-all duration-200 ${
                  isOpen ? 'block' : 'hidden'
                }`}
              >
                <p className="leading-relaxed">{section.content}</p>
              </div>
            </div>
          );
        })}
      </div>

      <div className="flex items-center gap-2 text-sm text-gray-600">
        <Lightbulb className="w-4 h-4" />
        <span>{getString('buyingGuide.footer')}</span>
      </div>
    </div>
  );
};

export default BuyingGuide;
