/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: 'class',
  content: [
    "./src/**/*.{js,jsx,ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        background: '#0a0e1a',
        surface: '#1a1f2e',
        border: '#2d3548',
        primary: {
          400: '#60a5fa',
          500: '#0ea5e9',
          600: '#0284c7',
          700: '#0369a1',
        },
        gray: {
          100: '#f1f5f9',
          200: '#e2e8f0',
          400: '#94a3b8',
          800: '#1e293b',
        }
      },
      boxShadow: {
        'node': '0 4px 6px -1px rgb(0 0 0 / 0.3), 0 2px 4px -1px rgb(0 0 0 / 0.2)',
        'node-hover': '0 10px 15px -3px rgb(0 0 0 / 0.4), 0 4px 6px -2px rgb(0 0 0 / 0.3)',
      },
      borderRadius: {
        'node': '8px',
      }
    },
  },
  plugins: [],
}

