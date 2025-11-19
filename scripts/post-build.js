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
const nextDir = path.join(process.cwd(), '.next');

// Check if .next directory exists first
if (!fs.existsSync(nextDir)) {
  console.error('❌ ERROR: .next directory does not exist!');
  console.error('   Build did not complete successfully.');
  process.exit(1);
}

// List contents of .next directory to debug
console.log('📁 Contents of .next directory:');
try {
  const nextContents = fs.readdirSync(nextDir);
  console.log(`   ${nextContents.join(', ')}`);
} catch (error) {
  console.warn('   Could not read .next directory:', error.message);
}

// Check for output directory with retry (sometimes there's a small delay)
let outputExists = fs.existsSync(outputDir);
if (!outputExists) {
  // Wait a moment and retry (in case of timing issue)
  console.log('⏳ Output directory not found immediately, checking again...');
  const startTime = Date.now();
  while (!outputExists && Date.now() - startTime < 2000) {
    await new Promise(resolve => setTimeout(resolve, 100));
    outputExists = fs.existsSync(outputDir);
  }
}

if (outputExists) {
  try {
    const files = fs.readdirSync(outputDir);
    console.log(`✅ Build output directory exists: .next/out`);
    console.log(`📁 Contains ${files.length} items`);
    if (files.length > 0) {
      console.log(`   First few items: ${files.slice(0, 5).join(', ')}`);
    }
  } catch (error) {
    console.warn('⚠️  Could not read output directory:', error.message);
    // Don't fail - directory exists, just can't read it
  }
} else {
  console.error('❌ ERROR: Build output directory .next/out does not exist!');
  console.error('   Next.js export should create this directory.');
  console.error('   Check if build completed successfully (should see "✓ Exporting" in logs).');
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

