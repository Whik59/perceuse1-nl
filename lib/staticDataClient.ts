'use client';

type CacheEntry<T> = {
  data: T;
  timestamp: number;
};

const staticDataCache = new Map<string, CacheEntry<unknown>>();
const DEFAULT_TTL = 5 * 60 * 1000; // 5 minutes

export async function getStaticJson<T>(
  url: string,
  options?: { ttl?: number; fallback?: T | null }
): Promise<T | null> {
  const cacheKey = url;
  const ttl = options?.ttl ?? DEFAULT_TTL;

  const cached = staticDataCache.get(cacheKey);
  if (cached && Date.now() - cached.timestamp <= ttl) {
    return cached.data as T;
  }

  try {
    const response = await fetch(url, { cache: 'force-cache' });
    if (!response.ok) {
      if (response.status === 404) {
        return options?.fallback ?? null;
      }
      throw new Error(`Failed to load static data from ${url}`);
    }

    const data: T = await response.json();
    staticDataCache.set(cacheKey, { data, timestamp: Date.now() });
    return data;
  } catch (error) {
    console.error(`Error fetching static data (${url}):`, error);
    return options?.fallback ?? null;
  }
}

