'use client';

import React, { useEffect, useMemo, useState } from 'react';
import { ChevronDown, ChevronUp, Sparkles } from 'lucide-react';
import { useSmartLinking } from '../lib/useSmartLinking';
import { getString } from '../lib/utils';

interface CategoryContentAccordionProps {
  html: string;
  categoryName?: string;
}

interface ContentSection {
  title: string;
  content: string;
}

const isHeadingNode = (node: Node) => {
  if (node.nodeType !== Node.ELEMENT_NODE) return false;
  const tagName = (node as HTMLElement).tagName.toLowerCase();
  return tagName === 'h1' || tagName === 'h2' || tagName === 'h3';
};

const serializeNodes = (nodes: Node[]): string => {
  if (typeof window === 'undefined') return '';
  const wrapper = document.createElement('div');
  nodes.forEach((node) => {
    wrapper.appendChild(node.cloneNode(true));
  });
  return wrapper.innerHTML.trim();
};

const splitHtmlIntoSections = (html: string) => {
  if (typeof window === 'undefined') {
    return {
      intro: '',
      sections: html
        ? [
            {
              title: '',
              content: html,
            },
          ]
        : [],
    };
  }

  const parser = new DOMParser();
  const doc = parser.parseFromString(html, 'text/html');
  let bodyChildren = Array.from(doc.body.childNodes);

  // Unwrap single wrapping div to access actual content headings
  if (bodyChildren.length === 1) {
    const onlyChild = bodyChildren[0];
    if (
      onlyChild.nodeType === Node.ELEMENT_NODE &&
      (onlyChild as HTMLElement).tagName.toLowerCase() === 'div'
    ) {
      bodyChildren = Array.from((onlyChild as HTMLElement).childNodes);
    }
  }

  const sections: ContentSection[] = [];
  const introNodes: Node[] = [];
  let currentHeading: string | null = null;
  let currentNodes: Node[] = [];

  bodyChildren.forEach((node) => {
    if (isHeadingNode(node)) {
      if (currentHeading) {
        sections.push({
          title: currentHeading,
          content: serializeNodes(currentNodes),
        });
        currentNodes = [];
      } else if (currentNodes.length > 0) {
        introNodes.push(...currentNodes);
        currentNodes = [];
      }

      currentHeading = (node as HTMLElement).textContent?.trim() || '';
    } else {
      if (currentHeading) {
        currentNodes.push(node);
      } else {
        introNodes.push(node);
      }
    }
  });

  if (currentHeading) {
    sections.push({
      title: currentHeading,
      content: serializeNodes(currentNodes),
    });
  }

  const intro = serializeNodes(introNodes);

  // If no headings were found, treat entire HTML as a single section
  if ((!intro || intro === html) && sections.length === 0) {
    return {
      intro: '',
      sections: [{ title: '', content: html }],
    };
  }

  return { intro, sections };
};

const CategoryContentAccordion: React.FC<CategoryContentAccordionProps> = ({
  html,
  categoryName,
}) => {
  const { linkProducts, isLoading, isInitialized } = useSmartLinking();
  const [processedHtml, setProcessedHtml] = useState<string>(html);
  const [openIndex, setOpenIndex] = useState<number | null>(null);


  useEffect(() => {
    const process = async () => {
      if (!html || !isInitialized) return;
      try {
        const linked = await linkProducts(html);
        setProcessedHtml(linked);
      } catch (error) {
        console.error('Error linking category content:', error);
        setProcessedHtml(html);
      }
    };
    process();
  }, [html, isInitialized, linkProducts]);

  const { intro, sections } = useMemo(() => splitHtmlIntoSections(processedHtml), [processedHtml]);

  useEffect(() => {
    if (sections.length === 0) {
      setOpenIndex(null);
    }
  }, [sections.length]);

  if (!html) {
    return null;
  }

  return (
    <div className="space-y-8">
      {intro && (
        <div className="rounded-2xl border border-orange-200 bg-orange-50/60 p-6 shadow-sm">
          <div className="flex items-start gap-3">
            <Sparkles className="w-5 h-5 text-orange-500 mt-1" />
            <div
              className="text-slate-700 leading-relaxed prose prose-slate max-w-none"
              dangerouslySetInnerHTML={{ __html: intro }}
            />
          </div>
        </div>
      )}

      {sections.length > 0 ? (
        <div className="space-y-4">
          {sections.map((section, index) => {
            const isOpen = openIndex === index;
            const label =
              section.title || categoryName || 'Section';

            return (
              <div
                key={`${section.title}-${index}`}
                className={`rounded-3xl border transition-all duration-200 ${
                  isOpen
                    ? 'border-orange-300 bg-orange-50 shadow-md'
                    : 'border-slate-200 bg-white hover:border-orange-200 hover:bg-orange-50/40'
                }`}
              >
                <button
                  type="button"
                  onClick={() =>
                    setOpenIndex((prev) => (prev === index ? null : index))
                  }
                  aria-expanded={isOpen}
                  className="group w-full px-4 sm:px-6 py-5 text-left flex items-center justify-between gap-4"
                >
                  <div className="flex flex-col">
                    <h3 className="text-base sm:text-lg font-semibold text-slate-900 leading-snug">
                      {label}
                    </h3>
                    {!isOpen && (
                      <span className="text-xs font-medium text-orange-600 mt-1 group-hover:underline">
                        {getString('categories.clickToShowContent')}
                      </span>
                    )}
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
                  <div
                    className="prose prose-slate max-w-none leading-relaxed"
                    dangerouslySetInnerHTML={{ __html: section.content }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <div
          className="prose prose-slate max-w-none leading-relaxed"
          dangerouslySetInnerHTML={{ __html: processedHtml }}
        />
      )}
    </div>
  );
};

export default CategoryContentAccordion;

