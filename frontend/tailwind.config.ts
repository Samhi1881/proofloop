import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./src/**/*.{js,ts,jsx,tsx,mdx}'],
  theme: { extend: { colors: { ink: '#091321', panel: '#101e30', teal: '#20c7b5', muted: '#8fa1b8' } } },
  plugins: [],
};
export default config;
