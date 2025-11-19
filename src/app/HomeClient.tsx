'use client';

import React from 'react';
import Image from 'next/image';
import Link from 'next/link';
import Layout from '../../components/layout/Layout';
import { Button } from '../../components/ui/Button';
import { Category } from '../../lib/types';
import { getString } from '../../lib/utils';
import commonStrings from '../../locales/common.json';

import { Star, Shield, RefreshCw, Award, ArrowRight, ExternalLink } from 'lucide-react';
import Author from '../../components/Author';
import { getInterlinkSites, getInterlinkText } from '../../lib/utils';

interface HomeClientProps {
  categories: Category[];
}

const homepageContent = (commonStrings as any)?.homepage || {};
const introBullets = homepageContent?.intro?.bullets || [];
const authorityStats = homepageContent?.authority?.stats || [];
const authorityBullets = homepageContent?.authority?.bullets || [];
const faqPreview = homepageContent?.faqPreview || {};
const faqQuestions = faqPreview?.questions || [];
const ctaBanner = homepageContent?.ctaBanner || null;

const introIcons = [Award, RefreshCw, Shield];

const HomeClient: React.FC<HomeClientProps> = ({ categories }) => {
  return (
    <Layout
      categories={categories}
      showFloatingButtons={true}
      showBanner={false}
    >
      {/* Hero Section - Image Left, Text Right - Enhanced Design */}
      <section className="relative pt-20 md:pt-24 lg:pt-4 pb-8 md:pb-10 overflow-hidden -mt-16 lg:-mt-12 bg-gradient-to-b from-white to-orange-50/30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 lg:gap-12 items-center">
            {/* Left Column - Hero Image (hero1.png) - Smaller with 10% crop */}
            <div className="order-2 lg:order-1">
              <div className="relative w-full h-[260px] sm:h-[340px] lg:h-[420px] rounded-2xl overflow-hidden">
                <div className="absolute inset-0 w-full h-[120%] -top-[10%]">
                  <Image
                    src="/hero1.png"
                    alt={getString('product.altTexts.professionalTools')}
                    fill
                    className="object-cover"
                    style={{ objectPosition: 'center center' }}
                    sizes="(max-width: 1024px) 100vw, 50vw"
                    priority={true}
                  />
                </div>
                </div>
            </div>

            {/* Right Column - Text Content - Enhanced Styling */}
            <div className="order-1 lg:order-2 space-y-5 lg:space-y-6 text-left pt-4 lg:pt-0">
              {/* Badge */}
              <div className="inline-flex items-center gap-2 px-4 py-1.5 bg-orange-100 rounded-full border border-orange-200/50 shadow-sm">
                <div className="flex items-center gap-1">
                  {[...Array(5)].map((_, i) => (
                    <Star key={i} className="w-3 h-3 fill-orange-500 text-orange-500" />
                  ))}
                </div>
                <span className="text-xs font-semibold text-orange-700">{getString('hero.expertise.expertSelection')}</span>
              </div>

              {/* Main Headline */}
              <div className="space-y-3 lg:space-y-4">
                <h1 className="text-4xl md:text-5xl lg:text-6xl font-extrabold text-gray-900 leading-[1.1] tracking-tight">
                  <span className="bg-gradient-to-r from-orange-600 to-orange-500 bg-clip-text text-transparent">
                  {getString('hero.expertise.title')}
                  </span>
                </h1>
                <p className="text-lg md:text-xl lg:text-2xl text-gray-700 leading-relaxed font-medium max-w-xl">
                  {getString('hero.expertise.subtitle')}
                </p>
              </div>

              {/* CTA Button - Enhanced */}
              <div className="pt-2">
                <Link href="/categories">
                  <Button 
                    size="lg" 
                    className="group bg-gradient-to-r from-orange-500 to-orange-600 hover:from-orange-600 hover:to-orange-700 text-white px-8 py-4 text-lg font-bold rounded-xl shadow-xl hover:shadow-2xl transition-all duration-300 transform hover:scale-105 border border-orange-400/20"
                  >
                    <span className="flex items-center gap-2">
                    {getString('hero.expertise.cta')}
                      <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                    </span>
                  </Button>
                </Link>
              </div>

              {/* Trust Indicators */}
              <div className="flex items-center gap-6 pt-2 text-sm text-gray-600">
                <div className="flex items-center gap-1.5">
                  <Shield className="w-4 h-4 text-orange-500" />
                  <span className="font-medium">{getString('hero.expertise.verifiedReviews')}</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <Award className="w-4 h-4 text-orange-500" />
                  <span className="font-medium">{getString('hero.expertise.certifiedExperts')}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Intro / Value Proposition */}
      <section className="pt-8 pb-16 bg-white">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          <p className="text-sm font-semibold uppercase tracking-[0.3em] text-orange-500 mb-3">
            {getString('homepage.intro.eyebrow')}
          </p>
          <div className="max-w-3xl space-y-4">
            <h2 className="text-3xl md:text-4xl font-bold text-slate-900 leading-tight">
              {getString('homepage.intro.title')}
            </h2>
            <p className="text-lg text-slate-600 leading-relaxed">
              {getString('homepage.intro.description')}
            </p>
          </div>
          
          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {introBullets.map((bullet: { title: string; description: string }, index: number) => {
              const Icon = introIcons[index % introIcons.length];
              return (
                <div
                  key={bullet.title}
                  className="group h-full rounded-3xl border border-orange-100 bg-orange-50/40 p-6 shadow-sm transition hover:-translate-y-1 hover:shadow-lg"
                >
                  <div className="mb-4 inline-flex rounded-2xl border border-orange-200 bg-white p-3 text-orange-600 shadow-sm">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-lg font-semibold text-slate-900 mb-2">
                    {bullet.title}
                  </h3>
                  <p className="text-sm text-slate-600 leading-relaxed">
                    {bullet.description}
                  </p>
                </div>
              );
            })}
                                    </div>
                                </div>
      </section>

      {/* Authority / Proof Section */}
      <section className="py-16 bg-slate-50 border-t border-slate-100">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid gap-10 lg:grid-cols-2 lg:items-center">
            <div className="space-y-6">
              <h2 className="text-3xl font-bold text-slate-900 leading-tight">
                {getString('homepage.authority.title')}
              </h2>
              <p className="text-lg text-slate-600 leading-relaxed">
                {getString('homepage.authority.description')}
              </p>

              <ul className="space-y-3">
                {authorityBullets.map((item: string) => (
                  <li key={item} className="flex items-start gap-3">
                    <ArrowRight className="mt-1 h-4 w-4 text-orange-500" />
                    <span className="text-sm text-slate-600 leading-relaxed">
                      {item}
                    </span>
                  </li>
                ))}
              </ul>
                              </div>
                              
            <div className="grid gap-4 sm:grid-cols-3">
              {authorityStats.map((stat: { value: string; label: string }) => (
                <div
                  key={stat.label}
                  className="rounded-3xl border border-orange-200 bg-white px-4 py-6 text-center shadow-sm"
                >
                  <span className="text-3xl font-extrabold text-orange-600">
                    {stat.value}
                                  </span>
                  <p className="mt-2 text-xs font-semibold uppercase tracking-[0.2em] text-slate-500">
                    {stat.label}
                  </p>
                            </div>
                        ))}
                      </div>
                    </div>
                </div>
      </section>

      {/* FAQ Preview */}
      <section className="py-16 bg-white border-t border-slate-100">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto">
            <h2 className="text-3xl font-bold text-slate-900 leading-tight">
              {getString('homepage.faqPreview.title')}
            </h2>
            <p className="mt-3 text-base text-slate-600 leading-relaxed">
              {getString('homepage.faqPreview.subtitle')}
            </p>
            </div>

          <div className="mt-10 space-y-4">
            {faqQuestions.map((faq: { question: string; answer: string }) => (
              <div
                key={faq.question}
                className="rounded-3xl border border-orange-100 bg-orange-50/40 p-6 shadow-sm"
              >
                <h3 className="text-lg font-semibold text-slate-900 mb-2">
                  {faq.question}
                </h3>
                <p className="text-sm text-slate-600 leading-relaxed">
                  {faq.answer}
                </p>
              </div>
            ))}
          </div>
          
        </div>
      </section>

      {/* CTA Banner */}
      {ctaBanner && (
        <section className="py-16">
          <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="relative overflow-hidden rounded-[40px] bg-gradient-to-br from-orange-500 via-orange-600 to-orange-700 px-8 py-12 text-center shadow-xl">
              <div className="absolute inset-0 opacity-20 bg-[radial-gradient(circle_at_top,_rgba(255,255,255,0.6),_transparent_60%)]" />
              <div className="relative z-10 space-y-4">
                <h2 className="text-3xl font-bold text-white leading-tight">
                  {getString('homepage.ctaBanner.title')}
                </h2>
                <p className="text-base text-white/90 leading-relaxed max-w-3xl mx-auto">
                  {getString('homepage.ctaBanner.subtitle')}
                </p>
                <div className="pt-2">
                  <Link href="/categories">
                    <Button className="inline-flex items-center gap-2 bg-white text-orange-600 hover:text-orange-700 font-semibold px-8 py-3 rounded-full shadow-lg hover:shadow-xl transition">
                      {getString('homepage.ctaBanner.button')}
                      <ArrowRight className="h-4 w-4" />
                    </Button>
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </section>
      )}
      
      {/* Interlinks Section - SEO External Links */}
      <section className="py-12 bg-slate-50 border-t border-slate-100">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 md:p-8 shadow-sm">
            <div className="flex items-center gap-2 mb-4">
              <ExternalLink className="w-5 h-5 text-slate-600" />
              <h3 className="text-lg font-semibold text-slate-900">
                {getString('interlinksSection.title')}
              </h3>
            </div>
            <div className="space-y-3 text-slate-700 leading-relaxed">
              {getInterlinkSites().map((site, index) => {
                const interlinkText = getInterlinkText(site.domain);
                return (
                  <div 
                    key={site.domain}
                    className="text-sm md:text-base"
                    dangerouslySetInnerHTML={{ __html: interlinkText }}
                  />
                );
              })}
            </div>
          </div>
        </div>
      </section>
      
      {/* Author Section */}
      <section className="py-16 bg-gray-50">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
            <Author 
              productCategory={getString('defaultProductCategory')}
            />
        </div>
      </section>
      
    </Layout>
  );
};

export default HomeClient; 