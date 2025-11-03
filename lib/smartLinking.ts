interface ProductData {
  productId: string;
  name: string;
  slug: string;
  price?: string;
}

interface ProductMatch {
  product: ProductData;
  matchedText: string;
  startIndex: number;
  endIndex: number;
}

class SmartProductLinker {
  private products: ProductData[] = [];
  private productCache: Map<string, ProductData> = new Map();
  private initialized = false;
  private readonly CACHE_KEY = 'smartLinker_products';
  private readonly CACHE_TTL = 24 * 60 * 60 * 1000; // 24 hours

  constructor() {
    // Don't load products in constructor for client-side
  }

  /**
   * Get cached products from localStorage
   */
  private getCachedProducts(): ProductData[] | null {
    if (typeof window === 'undefined') return null;
    
    try {
      const cached = localStorage.getItem(this.CACHE_KEY);
      if (!cached) return null;

      const cacheItem = JSON.parse(cached);
      const now = Date.now();

      // Check if cache is expired
      if (now - cacheItem.timestamp > this.CACHE_TTL) {
        localStorage.removeItem(this.CACHE_KEY);
        return null;
      }

      return cacheItem.data;
    } catch (error) {
      console.error('Error reading smart linker cache:', error);
      localStorage.removeItem(this.CACHE_KEY);
      return null;
    }
  }

  /**
   * Save products to localStorage cache
   */
  private setCachedProducts(products: ProductData[]): void {
    if (typeof window === 'undefined') return;
    
    try {
      const cacheItem = {
        data: products,
        timestamp: Date.now(),
        ttl: this.CACHE_TTL,
      };
      localStorage.setItem(this.CACHE_KEY, JSON.stringify(cacheItem));
    } catch (error) {
      console.error('Error setting smart linker cache:', error);
    }
  }

  /**
   * Initialize the linker by fetching products from API or cache
   */
  private async initialize(): Promise<void> {
    if (this.initialized) return;
    
    // Try to get from cache first
    const cachedProducts = this.getCachedProducts();
    if (cachedProducts && cachedProducts.length > 0) {
      this.products = cachedProducts;
      this.products.forEach(product => {
        this.productCache.set(product.productId, product);
      });
      this.initialized = true;
      console.log(`Loaded ${this.products.length} products from cache for smart linking`);
      return;
    }
    
    try {
      const response = await fetch('/api/products/list');
      const data = await response.json();
      this.products = data.products || [];
      
      // Save to cache
      this.setCachedProducts(this.products);
      
      // Create cache for faster lookups
      this.products.forEach(product => {
        this.productCache.set(product.productId, product);
      });
      
      this.initialized = true;
      console.log(`Loaded ${this.products.length} products from API for smart linking`);
    } catch (error) {
      console.error('Error loading products for smart linking:', error);
      this.products = [];
      this.initialized = true;
    }
  }

  /**
   * Find product mentions in text and return matches with their positions
   */
  private findProductMentions(text: string): ProductMatch[] {
    const matches: ProductMatch[] = [];
    
    // Sort products by name length (longest first) to avoid partial matches
    const sortedProducts = [...this.products].sort((a, b) => b.name.length - a.name.length);
    
    for (const product of sortedProducts) {
      if (!product.name || !product.slug) continue;
      
      // Create various patterns to match the product name
      const patterns = [
        // Exact product name
        product.name,
        // Brand + model (e.g., "WORX Landroid Plus")
        this.extractBrandModel(product.name),
        // Just the model name (e.g., "Landroid Plus")
        this.extractModel(product.name),
        // Brand only (e.g., "WORX")
        this.extractBrand(product.name)
      ].filter(Boolean);

      for (const pattern of patterns) {
        if (!pattern) continue;
        
        // Use case-insensitive regex to find all occurrences
        const regex = new RegExp(this.escapeRegex(pattern), 'gi');
        let match: RegExpExecArray | null;
        
        while ((match = regex.exec(text)) !== null) {
          // Check if this match is already covered by a longer match
          const isOverlapped = matches.some(existingMatch => 
            match!.index >= existingMatch.startIndex && 
            match!.index < existingMatch.endIndex
          );
          
          // Check if the match is contextually appropriate
          const isContextuallyAppropriate = this.isContextuallyAppropriate(text, match.index, match[0].length);
          
          if (!isOverlapped && isContextuallyAppropriate) {
            matches.push({
              product,
              matchedText: match[0],
              startIndex: match.index,
              endIndex: match.index + match[0].length
            });
          }
        }
      }
    }
    
    // Sort by start index
    return matches.sort((a, b) => a.startIndex - b.startIndex);
  }

  /**
   * Extract brand and model from product name (e.g., "WORX Landroid Plus WR165E" -> "WORX Landroid Plus")
   */
  private extractBrandModel(name: string): string | null {
    // Remove common suffixes like model numbers, capacity, etc.
    const cleaned = name
      .replace(/\s+(WR\d+[A-Z]*|MCM\d+[A-Z]*|PC-KM\s+\d+).*$/i, '') // Remove model numbers
      .replace(/\s+\d+[A-Z]*\s*W.*$/i, '') // Remove power ratings
      .replace(/\s+\d+[.,]\d+\s*L.*$/i, '') // Remove capacity
      .replace(/\s+\d+\s*kg.*$/i, '') // Remove weight
      .trim();
    
    return cleaned.length > 10 ? cleaned : null;
  }

  /**
   * Extract just the model name (e.g., "WORX Landroid Plus WR165E" -> "Landroid Plus")
   */
  private extractModel(name: string): string | null {
    const parts = name.split(' ');
    if (parts.length >= 2) {
      // Take the second and third parts (usually the model name)
      const model = parts.slice(1, 3).join(' ');
      return model.length > 5 ? model : null;
    }
    return null;
  }

  /**
   * Extract just the brand name (e.g., "WORX Landroid Plus WR165E" -> "WORX")
   */
  private extractBrand(name: string): string | null {
    const parts = name.split(' ');
    const brand = parts[0];
    
    // Only return brand if it's substantial and not a common word
    const commonWords = ['robot', 'kitchen', 'kitchenaid', 'bosch', 'worx', 'cheflee', 'facelle'];
    if (brand.length > 2 && !commonWords.includes(brand.toLowerCase())) {
      return brand;
    }
    return null;
  }

  /**
   * Check if a product mention is contextually appropriate for linking
   */
  private isContextuallyAppropriate(text: string, startIndex: number, length: number): boolean {
    // Get context around the match (50 characters before and after)
    const contextStart = Math.max(0, startIndex - 50);
    const contextEnd = Math.min(text.length, startIndex + length + 50);
    const context = text.slice(contextStart, contextEnd).toLowerCase();
    
    
    
    // Default to false for safety - only link when context is clearly appropriate
    return false;
  }

  /**
   * Escape special regex characters
   */
  private escapeRegex(string: string): string {
    return string.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }

  /**
   * Convert text with product mentions to HTML with clickable links
   */
  public async linkProducts(text: string): Promise<string> {
    if (!text || typeof text !== 'string') return text;
    
    // Initialize if not already done
    await this.initialize();
    
    const matches = this.findProductMentions(text);
    if (matches.length === 0) return text;
    
    // Limit the number of links to avoid over-linking (max 1 per paragraph)
    const limitedMatches = this.limitLinksPerParagraph(text, matches, 1);
    
    let result = '';
    let lastIndex = 0;
    
    for (const match of limitedMatches) {
      // Add text before the match
      result += text.slice(lastIndex, match.startIndex);
      
      // Add the linked product with better anchor text
      const linkText = this.createBetterAnchorText(match.matchedText, match.product);
      const productUrl = `/product/${match.product.slug}`;
      
      result += `<a href="${productUrl}" class="text-orange-600 hover:text-orange-800 underline font-medium transition-colors" title="Voir le produit ${match.product.name}">${linkText}</a>`;
      
      lastIndex = match.endIndex;
    }
    
    // Add remaining text
    result += text.slice(lastIndex);
    
    return result;
  }

  /**
   * Limit the number of links per paragraph to avoid over-linking
   */
  private limitLinksPerParagraph(text: string, matches: ProductMatch[], maxPerParagraph: number): ProductMatch[] {
    const paragraphs = text.split(/\n\s*\n/);
    const limitedMatches: ProductMatch[] = [];
    
    for (const paragraph of paragraphs) {
      const paragraphMatches = matches.filter(match => 
        match.startIndex >= text.indexOf(paragraph) && 
        match.endIndex <= text.indexOf(paragraph) + paragraph.length
      );
      
      // Sort by match length (longest first) and take only the best matches
      const sortedMatches = paragraphMatches.sort((a, b) => b.matchedText.length - a.matchedText.length);
      const selectedMatches = sortedMatches.slice(0, maxPerParagraph);
      
      limitedMatches.push(...selectedMatches);
    }
    
    return limitedMatches.sort((a, b) => a.startIndex - b.startIndex);
  }

  /**
   * Create better anchor text for links
   */
  private createBetterAnchorText(matchedText: string, product: ProductData): string {
    // If the matched text is already a good anchor (brand + model), use it as is
    if (matchedText.length > 10 && matchedText.split(' ').length >= 2) {
      return matchedText;
    }
    
    // Otherwise, create a better anchor from the product name
    const productName = product.name;
    const words = productName.split(' ');
    
    // Take first 2-3 words for a good anchor, but make it more natural
    if (words.length >= 3) {
      // Use first 2 words + "model" or similar contextual word
      return `${words.slice(0, 2).join(' ')} model`;
    } else if (words.length >= 2) {
      return words.slice(0, 2).join(' ');
    } else {
      return words[0] || matchedText;
    }
  }

  /**
   * Get product by ID
   */
  public async getProductById(productId: string): Promise<ProductData | null> {
    await this.initialize();
    return this.productCache.get(productId) || null;
  }

  /**
   * Get all products
   */
  public async getAllProducts(): Promise<ProductData[]> {
    await this.initialize();
    return [...this.products];
  }
}

// Create singleton instance
const smartLinker = new SmartProductLinker();

export default smartLinker;
export { SmartProductLinker };
export type { ProductData, ProductMatch };
