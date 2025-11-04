import { getString } from './utils';
import commonStrings from '../locales/common.json';

// Cache for author data (excluding dates which are always dynamic)
interface CachedAuthor {
  id: string;
  name: string;
  title: string;
  bio: string;
  expertise: string;
  experience: string;
  image: string;
}

let authorCache: CachedAuthor | null = null;

// Define and export the Author type
export type Author = {
  id: string;
  name: string;
  title: string;
  bio: string;
  expertise: string;
  experience: string;
  image: string;
  publishedDate: string;
  updatedDate: string;
};

/**
 * Fetches and prepares author data, replacing placeholders.
 * Uses a simple cache to avoid reprocessing (dates are always calculated fresh).
 * @returns {Author} The processed author object.
 */
export function getAuthor(): Author {
  // Get cached author data (without dates)
  let cached: CachedAuthor | null = null;
  if (authorCache) {
    cached = authorCache;
  }

  // If not cached, process and cache (excluding dates)
  if (!cached) {
    // Directly use the imported JSON data
    const authorData = commonStrings.author;
    const domainName = getString('siteConfig.site.url').replace(/https?:\/\//, '');

    // Replace the {domainName} placeholder in the bio
    const bio = authorData.bio.replace('{domainName}', domainName);

    // Cache static data (excluding dates)
    cached = {
      id: authorData.id,
      name: authorData.name,
      title: authorData.title,
      bio: bio,
      expertise: authorData.expertise,
      experience: authorData.experience,
      image: authorData.image,
    };

    authorCache = cached;
  }

  // Always calculate dates dynamically (never cached)
  const today = new Date().toISOString().split('T')[0]; // Format: YYYY-MM-DD

  // Construct the final author object with fresh dates
  const author: Author = {
    ...cached,
    publishedDate: '2024-01-01', // Original publication date (static)
    updatedDate: today, // Always today's date (dynamic)
  };

  return author;
}
