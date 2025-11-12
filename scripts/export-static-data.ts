#!/usr/bin/env node
/**
 * Export all JSON data files to /public/data/ for static hosting
 * This allows the site to work without API routes
 */

const fs = require('fs');
const path = require('path');

const dataDir = path.join(process.cwd(), 'data');
const publicDataDir = path.join(process.cwd(), 'public', 'data');

console.log('📦 Exporting static data files...');
console.log(`   Source: ${dataDir}`);
console.log(`   Destination: ${publicDataDir}`);

// Ensure public/data directory exists
if (!fs.existsSync(publicDataDir)) {
  fs.mkdirSync(publicDataDir, { recursive: true });
  console.log('✅ Created /public/data directory');
}

// Copy all JSON files recursively
function copyRecursive(src: string, dest: string, relativePath: string = ''): number {
  let fileCount = 0;
  
  if (!fs.existsSync(src)) {
    console.warn(`⚠️  Source directory does not exist: ${src}`);
    return 0;
  }
  
  const entries = fs.readdirSync(src, { withFileTypes: true });
  
  for (const entry of entries) {
    const srcPath = path.join(src, entry.name);
    const destPath = path.join(dest, entry.name);
    const currentRelativePath = relativePath ? `${relativePath}/${entry.name}` : entry.name;
    
    if (entry.isDirectory()) {
      // Skip node_modules and other non-data directories
      if (entry.name === 'node_modules' || entry.name.startsWith('.')) {
        continue;
      }
      
      fs.mkdirSync(destPath, { recursive: true });
      const subCount = copyRecursive(srcPath, destPath, currentRelativePath);
      fileCount += subCount;
    } else if (entry.name.endsWith('.json')) {
      fs.copyFileSync(srcPath, destPath);
      fileCount++;
      if (fileCount % 100 === 0) {
        process.stdout.write(`   Copied ${fileCount} files...\r`);
      }
    }
  }
  
  return fileCount;
}

try {
  const totalFiles = copyRecursive(dataDir, publicDataDir);
  console.log(`\n✅ Successfully exported ${totalFiles} JSON files to /public/data/`);
  console.log('   Your site can now be deployed as a static site!');
} catch (error) {
  console.error('❌ Error exporting data:', error);
  process.exit(1);
}

