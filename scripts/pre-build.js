const fs = require('fs');
const path = require('path');

// Temporarily rename API route files during static export build
// This prevents Next.js from trying to process API routes with output: 'export'
const apiDir = path.join(process.cwd(), 'src', 'app', 'api');

function renameRouteFiles(dir, action = 'hide') {
  if (!fs.existsSync(dir)) return;
  
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  
  for (const entry of entries) {
    const fullPath = path.join(dir, entry.name);
    
    if (entry.isDirectory()) {
      renameRouteFiles(fullPath, action);
    } else if (entry.isFile() && entry.name === 'route.ts') {
      const backupPath = fullPath + '.bak';
      try {
        if (action === 'hide') {
          // Rename route.ts to route.ts.bak
          if (fs.existsSync(backupPath)) {
            fs.unlinkSync(backupPath);
          }
          fs.renameSync(fullPath, backupPath);
        } else {
          // Restore route.ts.bak to route.ts
          if (fs.existsSync(backupPath)) {
            if (fs.existsSync(fullPath)) {
              fs.unlinkSync(fullPath);
            }
            fs.renameSync(backupPath, fullPath);
          }
        }
      } catch (error) {
        // Ignore errors for individual files
      }
    } else if (entry.isFile() && entry.name === 'route.tsx') {
      const backupPath = fullPath + '.bak';
      try {
        if (action === 'hide') {
          if (fs.existsSync(backupPath)) {
            fs.unlinkSync(backupPath);
          }
          fs.renameSync(fullPath, backupPath);
        } else {
          if (fs.existsSync(backupPath)) {
            if (fs.existsSync(fullPath)) {
              fs.unlinkSync(fullPath);
            }
            fs.renameSync(backupPath, fullPath);
          }
        }
      } catch (error) {
        // Ignore errors for individual files
      }
    }
  }
}

try {
  console.log('📦 Temporarily renaming API route files for static export...');
  renameRouteFiles(apiDir, 'hide');
  console.log('✅ API route files renamed');
} catch (error) {
  console.warn('⚠️  Could not rename API routes:', error.message);
  // Continue anyway
}

