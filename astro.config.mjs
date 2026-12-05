import { defineConfig } from 'astro/config';
import tailwindcss from '@tailwindcss/vite';
import fs from 'node:fs';
import path from 'node:path';

const siteConfigPath = path.resolve('./content/site.config.json');
const siteConfig = JSON.parse(fs.readFileSync(siteConfigPath, 'utf-8'));

export default defineConfig({
  site: siteConfig.siteUrl || 'https://geonhee0504-debug.github.io',
  base: siteConfig.basePath || '/-',
  output: 'static',
  trailingSlash: 'always',
  vite: {
    plugins: [tailwindcss()],
  },
});
