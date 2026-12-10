import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  base: './', // relative paths so it works under https://USER.github.io/LostnFound/
  plugins: [react()],
  server: { port: 5173 },
});
