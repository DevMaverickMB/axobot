/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  // Use prefix to avoid conflicts with host site
  prefix: 'axo-',
  theme: {
    extend: {
      colors: {
        primary: 'var(--axo-primary-color, #4F46E5)',
        secondary: 'var(--axo-secondary-color, #F3F4F6)',
      },
      animation: {
        'bounce-slow': 'bounce 2s infinite',
        'pulse-slow': 'pulse 3s infinite',
        'typing': 'typing 1s ease-in-out infinite',
      },
      keyframes: {
        typing: {
          '0%, 100%': { opacity: 0.2 },
          '50%': { opacity: 1 },
        },
      },
    },
  },
  plugins: [],
  // Important to avoid conflicts
  important: true,
}
