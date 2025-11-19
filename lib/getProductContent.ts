import { MDXRemoteSerializeResult } from 'next-mdx-remote';
import fs from 'fs';
import path from 'path';

export interface ProductContent {
  content: MDXRemoteSerializeResult;
  slug: string;
  frontmatter?: Record<string, unknown>;
}

// Server-side function to load product content from static files
export const getStaticMdxContent = async (slug: string): Promise<ProductContent | null> => {
  try {
    const contentPath = path.join(process.cwd(), 'public', 'api-data', 'product-content', `${slug}.json`);
    
    if (fs.existsSync(contentPath)) {
      const contentData = JSON.parse(fs.readFileSync(contentPath, 'utf8'));
      return contentData.content ? {
        content: contentData.content,
        slug: contentData.slug || slug,
        frontmatter: contentData.frontmatter
      } : null;
    }
    
    return null;
  } catch (error) {
    console.error(`Error loading product content for ${slug}:`, error);
    return null;
  }
};

// Client-side function (for backward compatibility)
export const getProductContent = async (slug: string): Promise<ProductContent | null> => {
  try {
    const response = await fetch(`/api-data/product-content/${slug}.json`);
    if (!response.ok) {
      return null;
    }
    const data = await response.json();
    return data.content ? { content: data.content, slug: data.slug, frontmatter: data.frontmatter } : null;
  } catch (error) {
    console.error('Error fetching product content:', error);
    return null;
  }
}; 