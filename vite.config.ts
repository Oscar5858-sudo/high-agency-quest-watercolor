import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import fs from 'fs';
import path from 'path';
import {defineConfig} from 'vite';

export default defineConfig(() => {
  const mimeMap: Record<string, string> = {
    '.zip': 'application/zip',
    '.pdf': 'application/pdf',
    '.svg': 'image/svg+xml',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.mp4': 'video/mp4',
  };
  const attachmentExts = new Set(['.zip', '.pdf', '.svg']);

  return {
    base: process.env.VITE_BASE || '/',
    plugins: [
      react(),
      tailwindcss(),
      {
        name: 'serve-public-downloads-direct',
        apply: 'serve',
        configureServer(server) {
          server.middlewares.use((req, res, next) => {
            const rawUrl = (req.url || '').split('?')[0];
            if (
              !rawUrl.startsWith('/downloads/') &&
              !rawUrl.startsWith('/clay-edition/') &&
              !rawUrl.startsWith('/clay-assets/')
            ) {
              return next();
            }
            const safeRel = path.normalize(decodeURIComponent(rawUrl)).replace(/^(\.\.(\/|\\|$))+/, '').replace(/^\/+/, '');
            const filePath = path.resolve(__dirname, 'public', safeRel);
            const publicRoot = path.resolve(__dirname, 'public');
            if (!filePath.startsWith(publicRoot) || !fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
              return next();
            }
            const ext = path.extname(filePath).toLowerCase();
            const stat = fs.statSync(filePath);
            const fileName = path.basename(filePath);
            const contentType = mimeMap[ext] || 'application/octet-stream';
            res.setHeader('Content-Type', contentType);
            res.setHeader('Accept-Ranges', 'bytes');
            if (attachmentExts.has(ext)) {
              res.setHeader('Content-Disposition', `attachment; filename="${fileName}"`);
            }
            const range = req.headers.range;
            if (range) {
              const m = /bytes=(\d+)-(\d*)/.exec(range);
              if (m) {
                const start = parseInt(m[1], 10);
                const end = m[2] ? Math.min(parseInt(m[2], 10), stat.size - 1) : stat.size - 1;
                res.statusCode = 206;
                res.setHeader('Content-Range', `bytes ${start}-${end}/${stat.size}`);
                res.setHeader('Content-Length', String(end - start + 1));
                fs.createReadStream(filePath, {start, end}).pipe(res);
                return;
              }
            }
            res.statusCode = 200;
            res.setHeader('Content-Length', String(stat.size));
            fs.createReadStream(filePath).pipe(res);
          });
        },
      },
      // Copies src/assets into dist/ so root-relative URLs like
      // "/src/assets/images/..." (e.g. generate_image output) still resolve
      // in production builds. Do not remove.
      {
        name: 'copy-unbundled-src-assets',
        apply: 'build',
        closeBundle(error?: Error): void {
          if (error) {
            return;
          }
          const distDir = path.resolve(__dirname, 'dist');
          const srcAssets = path.resolve(__dirname, 'src/assets');
          const distAssets = path.resolve(distDir, 'src/assets');
          if (fs.existsSync(distDir) && fs.existsSync(srcAssets)) {
            fs.cpSync(srcAssets, distAssets, {recursive: true, force: true});
          }
        },
      },
    ],
    // Pre-bundle pre-installed React hook libraries at boot so lazy discovery
    // with HMR disabled cannot split React across mismatched .vite/deps hashes.
    optimizeDeps: {
      include: ['react', 'react-dom', 'react-dom/client', 'lucide-react'],
    },
    resolve: {
      dedupe: ['react', 'react-dom'],
      alias: {
        '@': path.resolve(__dirname, '.'),
      },
    },
    server: {
      // HMR is disabled in AI Studio via DISABLE_HMR env var.
      // Do not modify—file watching is disabled to prevent flickering during agent edits.
      hmr: process.env.DISABLE_HMR !== 'true',
      // Disable file watching when DISABLE_HMR is true to save CPU during agent edits.
      watch: process.env.DISABLE_HMR === 'true' ? null : {},
    },
  };
});
