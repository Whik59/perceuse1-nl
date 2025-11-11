'use client';

import React from 'react';
import Image from 'next/image';
import Link from 'next/link';
import Layout from '../../components/layout/Layout';
import { Button } from '../../components/ui/Button';
import { Category } from '../../lib/types';
import { getString } from '../../lib/utils';
import commonStrings from '../../locales/common.json';

import { Star, Shield, RefreshCw, Award, ArrowRight } from 'lucide-react';
import Author from '../../components/Author';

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
      {/* Hero Section with Two Columns */}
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
                    priority={true}
                    sizes="100vw"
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
                <span className="text-orange-600 font-bold text-sm">{getString('hero.trust.rating')}</span>
              </div>

              {/* Main Headline */}
              <div className="space-y-1 text-center">
                <h1 className="text-xl md:text-2xl font-bold text-white leading-tight tracking-tight">
                  {getString('hero.expertise.title')}
                </h1>
                <p className="text-sm md:text-base text-white/90 leading-relaxed font-medium px-1">
                  {getString('hero.expertise.subtitle')}
                </p>
              </div>

              {/* CTA Button */}
              <div className="pt-0">
                <Link href="/categories">
                  <Button 
                    size="sm" 
                    className="bg-white hover:bg-orange-50 text-orange-600 hover:text-orange-700 px-8 py-2.5 text-sm font-bold rounded-full shadow-md hover:shadow-lg transition-all duration-300 hover:scale-102 transform border border-orange-200/50 hover:border-orange-300/50"
                  >
                    {getString('hero.expertise.cta')}
                  </Button>
                </Link>
              </div>
            </div>

            {/* Bottom Image - Mobile - Hidden */}
            <div className="hidden bg-white p-1 flex items-center justify-center overflow-hidden">
              <div className="w-full h-[300px] overflow-hidden">
                  <Image
                    src="/hero1.png"
                    alt={getString('product.altTexts.professionalTools')}
                    width={500}
                    height={375}
                    className="w-full h-full object-cover object-center"
                    style={{ objectPosition: 'center 40%' }}
                    loading="lazy"
                    sizes="100vw"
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
                  alt="Professional Massagegeräte 2"
                  width={800}
                  height={600}
                  className="w-auto h-auto max-w-lg"
                  priority={true}
                  sizes="33vw"
                />
              </div>
              
              {/* Center Background */}
              <div className="bg-transparent"></div>
              
              {/* Right Background Image */}
              <div className="bg-white p-2 lg:p-4 flex items-center justify-center">
                <Image
                  src="/hero1.png"
                  alt="Professional Massagegeräte"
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
                  <span className="text-orange-600 font-bold text-sm">{getString('hero.trust.rating')}</span>
                </div>

                {/* Main Headline */}
                <div className="space-y-2 text-center">
                  <h1 className="text-2xl md:text-3xl font-bold text-white leading-tight tracking-tight">
                    {getString('hero.expertise.title')}
                  </h1>
                  <p className="text-base md:text-lg text-white/90 leading-relaxed font-medium px-2">
                    {getString('hero.expertise.subtitle')}
                  </p>
                </div>

                {/* CTA Button */}
                <div className="pt-1">
                <Link href="/categories">
                    <Button 
                      size="lg" 
                      className="bg-white hover:bg-orange-50 text-orange-600 hover:text-orange-700 px-10 py-3 text-base font-bold rounded-full shadow-lg hover:shadow-xl transition-all duration-300 hover:scale-102 transform border border-orange-200/50 hover:border-orange-300/50"
                    >
                      {getString('hero.expertise.cta')}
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

      {/* Intro / Value Proposition */}
      <section className="py-16 bg-white">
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