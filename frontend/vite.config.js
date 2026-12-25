import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
    host: "127.0.0.1",
    proxy: {
      '/api/ask': {
        target: `http://127.0.0.1:${process.env.ORCHESTRATOR_PORT || 8001}`,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\/ask/, '/ask')
      },
      '/api/registry': {
        target: 'http://127.0.0.1:8003',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\/registry/, '')
      }
    }
  }
});
