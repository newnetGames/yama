import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'path';

export default defineConfig({
  // 部署路径前缀（生产 nginx 以 /admin/ 路由）；本地 dev 默认 '/'
  base: process.env.APP_BASE || '/',
  plugins: [react()],
  resolve: {
    alias: {
      '@yama/shared': resolve(__dirname, '../shared/src'),
    },
  },
  server: {
    port: 3003,
    proxy: {
      '/api': {
        // 容器内 dev 通过 VITE_PROXY_TARGET 指向 api 服务；本地默认 localhost:8000
        target: process.env.VITE_PROXY_TARGET || 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom', 'react-router-dom'],
          'antd-vendor': ['antd', '@ant-design/pro-components'],
        },
      },
    },
  },
});
