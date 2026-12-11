import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => ({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': {
        target: loadEnv(mode, '.', 'NORTHSTAR_').NORTHSTAR_API_PROXY_TARGET || 'http://api:8000',
        changeOrigin: true,
      },
    },
  },
}));
