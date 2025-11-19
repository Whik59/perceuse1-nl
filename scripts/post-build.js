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

try {
  console.log('📦 Restoring API route files after build...');
  restoreRouteFiles(apiDir);
  console.log('✅ API route files restored');
} catch (error) {
  console.warn('⚠️  Could not restore API routes:', error.message);
  // Continue anyway - this is not critical for the build
}

