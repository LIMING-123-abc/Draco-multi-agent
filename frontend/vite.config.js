import { defineConfig } from 'vite';

export default defineConfig({
  server: {
    port: 3000,
    open: '/login.html',
  },
  build: {
    rollupOptions: {
      input: {
        login: 'login.html',
        register: 'register.html',
        main: 'index.html',
      },
    },
  },
});
