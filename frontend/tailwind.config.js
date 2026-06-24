/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{vue,js,ts}'],
  theme: {
    extend: {
      fontFamily: {
        heading: ['Outfit', 'sans-serif'],
        body: ['Plus Jakarta Sans', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      colors: {
        background: 'var(--c-background)',
        surface: 'var(--c-surface)',
        'surface-hover': 'var(--c-surface-hover)',
        border: 'var(--c-border)',
        primary: 'var(--c-text-primary)',
        secondary: 'var(--c-text-secondary)',
        muted: 'var(--c-text-muted)',
        brand: 'var(--c-brand)',
        'brand-hover': 'var(--c-brand-hover)',
        positive: 'var(--c-positive)',
        negative: 'var(--c-negative)',
        warning: 'var(--c-warning)',
      },
    },
  },
  plugins: [],
};
