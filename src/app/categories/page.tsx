import Link from 'next/link';
import type { Metadata } from 'next';
import Layout from '../../../components/layout/Layout';
import { getCategories } from '../../../lib/getCategories';
import { getLocalizedSiteConfig, getString } from '../../../lib/utils';
import commonStrings from '../../../locales/common.json';
import { Layers, ChefHat, Timer, ArrowRight, Grid, Sparkles } from 'lucide-react';

const categoriesPageStrings = (commonStrings as any)?.categoriesPage || {};
const heroHighlights = categoriesPageStrings?.hero?.highlights || [];
const overviewBullets = categoriesPageStrings?.overview?.bullets || [];
const faqItems = categoriesPageStrings?.faq || [];
const metadataKeywords: string[] = categoriesPageStrings?.metadata?.keywords || [];

const highlightIcons = [Layers, ChefHat, Timer];

export const revalidate = 86400;

export async function generateMetadata(): Promise<Metadata> {
  const siteConfig = getLocalizedSiteConfig();

  return {
    title: getString('categoriesPage.metadata.title'),
    description: getString('categoriesPage.metadata.description'),
    keywords: metadataKeywords.join(', '),
    openGraph: {
      title: getString('categoriesPage.metadata.title'),
      description: getString('categoriesPage.metadata.description'),
      siteName: siteConfig.site.name,
      url: `${siteConfig.site.url}/categories`,
      type: 'website',
    },
    alternates: {
      canonical: `${siteConfig.site.url}/categories`,
    },
  };
}

const CategoriesPage = async () => {
  const categories = await getCategories(true);
  const topCategories = categories
    .filter((category) => category.level === 0)
    .sort((a, b) => (a.categoryNameCanonical || '').localeCompare(b.categoryNameCanonical || ''));

  const categoriesWithChildren = topCategories.map((category) => ({
    ...category,
    children: categories
      .filter((child) => child.parentCategoryId === category.categoryId)
      .sort((a, b) => (a.categoryNameCanonical || '').localeCompare(b.categoryNameCanonical || '')),
  }));

  return (
    <Layout categories={categories} showFloatingButtons={true} showBanner={false}>
      {/* Hero */}
      <section className="bg-gradient-to-b from-orange-50 via-white to-white pb-16 pt-12">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
          <p className="text-sm font-semibold uppercase tracking-[0.35em] text-orange-500">
            {getString('categoriesPage.hero.eyebrow')}
          </p>
          <div className="mt-4 max-w-3xl space-y-4">
            <h1 className="text-3xl font-bold leading-tight text-slate-900 sm:text-4xl md:text-5xl">
              {getString('categoriesPage.hero.title')}
            </h1>
            <p className="text-lg leading-relaxed text-slate-600">
              {getString('categoriesPage.hero.description')}
            </p>
          </div>

          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {heroHighlights.map((highlight: { title: string; description: string }, index: number) => {
              const Icon = highlightIcons[index % highlightIcons.length];
              return (
                <div
                  key={highlight.title}
                  className="group h-full rounded-3xl border border-orange-100 bg-white/80 p-6 shadow-sm transition hover:-translate-y-1 hover:shadow-lg"
                >
                  <div className="mb-4 inline-flex rounded-2xl border border-orange-200 bg-orange-50 p-3 text-orange-600 shadow-sm">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-lg font-semibold text-slate-900">{highlight.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">{highlight.description}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Quick Interlinks */}
      {categoriesWithChildren.length > 0 && (
        <section className="border-t border-slate-100 bg-white py-12">
          <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
            <div className="mb-6 flex items-center gap-2">
              <div className="rounded-xl border border-orange-200 bg-orange-100 p-2 text-orange-600">
                <ArrowRight className="h-4 w-4" />
              </div>
              <h2 className="text-xl font-semibold text-slate-900">
                {getString('categoriesPage.interlinks.title')}
              </h2>
            </div>

            <div className="flex flex-wrap gap-3">
              {categoriesWithChildren.slice(0, 8).map((category) => (
                <Link
                  key={category.slug}
                  href={`/category/${category.slug}`}
                  className="group inline-flex items-center gap-2 rounded-full border border-orange-200 bg-orange-50 px-4 py-2 text-sm font-semibold text-orange-600 transition hover:border-orange-300 hover:bg-orange-100"
                >
                  <span>{category.categoryNameCanonical || category.name}</span>
                  <ArrowRight className="h-4 w-4 transition group-hover:translate-x-1" />
                </Link>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* Overview */}
      <section className="border-t border-slate-100 bg-white py-16">
        <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8">
          <div className="inline-flex items-center gap-2 rounded-full border border-orange-200 bg-orange-50 px-4 py-1 text-sm font-semibold text-orange-600">
            <Sparkles className="h-4 w-4" />
            {getString('categoriesPage.overview.title')}
          </div>
          <p className="mt-5 text-lg leading-relaxed text-slate-600">
            {getString('categoriesPage.overview.description')}
          </p>

          <ul className="mt-6 space-y-3">
            {overviewBullets.map((bullet: string) => (
              <li key={bullet} className="flex items-start gap-3">
                <ArrowRight className="mt-1 h-4 w-4 flex-shrink-0 text-orange-500" />
                <span className="text-sm leading-relaxed text-slate-600">{bullet}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {/* Categories Listing */}
      <section className="border-t border-slate-100 bg-slate-50 py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
          <div className="mb-10 flex items-center gap-3">
            <div className="rounded-xl border border-orange-200 bg-orange-100 p-2 text-orange-600">
              <Grid className="h-5 w-5" />
            </div>
            <h2 className="text-2xl font-bold text-slate-900">{getString('categories.availableCategories')}</h2>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            {categoriesWithChildren.map((category) => (
              <article
                key={category.slug}
                className="flex h-full flex-col rounded-3xl border border-orange-100 bg-white p-6 shadow-sm transition hover:-translate-y-1 hover:shadow-lg"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="space-y-2">
                    <Link href={`/category/${category.slug}`}>
                      <h3 className="text-xl font-semibold text-orange-600 transition hover:underline">
                        {category.categoryNameCanonical || category.name}
                      </h3>
                    </Link>
                    <p className="text-sm leading-relaxed text-slate-600">{category.description}</p>
                  </div>
                  <span className="rounded-full bg-orange-50 px-3 py-1 text-xs font-semibold text-orange-600">
                    {getString('categories.subcategoriesCount', { count: category.children.length.toString() })}
                  </span>
                </div>

                {category.children.length > 0 && (
                  <div className="mt-5 grid gap-3">
                    {category.children.map((subcategory) => (
                      <Link
                        key={subcategory.slug}
                        href={`/category/${subcategory.slug}`}
                        className="group flex items-center justify-between rounded-2xl border border-slate-100 bg-white px-4 py-3 text-sm transition hover:border-orange-200 hover:bg-orange-50/80"
                      >
                        <div>
                          <p className="font-semibold text-slate-900 group-hover:text-orange-600">
                            {subcategory.categoryNameCanonical || subcategory.name}
                          </p>
                          {subcategory.description && (
                            <p className="text-xs text-slate-500">{subcategory.description}</p>
                          )}
                        </div>
                        <ArrowRight className="h-4 w-4 text-slate-300 transition group-hover:text-orange-500" />
                      </Link>
                    ))}
                  </div>
                )}
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section className="border-t border-slate-100 bg-white py-16">
        <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8">
          <div className="text-center">
            <h2 className="text-3xl font-bold text-slate-900">{getString('categoriesPage.faqSection.title')}</h2>
            <p className="mt-3 text-base text-slate-600">
              {getString('categoriesPage.faqSection.subtitle')}
            </p>
          </div>

          <div className="mt-10 space-y-4">
            {faqItems.map((faq: { question: string; answer: string }) => (
              <div
                key={faq.question}
                className="rounded-3xl border border-orange-100 bg-orange-50/40 p-6 shadow-sm"
              >
                <h3 className="text-lg font-semibold text-slate-900">{faq.question}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">{faq.answer}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </Layout>
  );
};

export default CategoriesPage;
