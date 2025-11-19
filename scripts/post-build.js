const fs = require('fs');
const path = require('path');

// Restore API route files after build
const apiDir = path.join(process.cwd(), 'src', 'app', 'api');

function restoreRouteFiles(dir) {
  if (!fs.existsSync(dir)) return;
  
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  
  for (const entry of entries) {
    const fullPath = path.join(dir, entry.name);
    
    if (entry.isDirectory()) {
      restoreRouteFiles(fullPath);
    } else if (entry.isFile() && (entry.name === 'route.ts.bak' || entry.name === 'route.tsx.bak')) {
      const originalPath = fullPath.replace(/\.bak$/, '');
      try {
        if (fs.existsSync(originalPath)) {
          fs.unlinkSync(originalPath);
        }
        fs.renameSync(fullPath, originalPath);
      } catch (error) {
        // Ignore errors for individual files
      }
    }
  }
}

// Verify build output directory exists
const outputDir = path.join(process.cwd(), '.next', 'out');
if (fs.existsSync(outputDir)) {
  const files = fs.readdirSync(outputDir);
  console.log(`✅ Build output directory exists: .next/out`);
  console.log(`📁 Contains ${files.length} items`);
  if (files.length > 0) {
    console.log(`   First few items: ${files.slice(0, 5).join(', ')}`);
  }
} else {
  console.error('❌ ERROR: Build output directory .next/out does not exist!');
  console.error('   This means the build did not complete successfully.');
  process.exit(1);
}

try {
  console.log('📦 Restoring API route files after build...');
  restoreRouteFiles(apiDir);
  console.log('✅ API route files restored');
} catch (error) {
  console.warn('⚠️  Could not restore API routes:', error.message);
  // Continue anyway - this is not critical for the build
}

