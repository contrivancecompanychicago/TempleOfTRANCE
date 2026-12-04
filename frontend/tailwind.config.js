export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#101827',
        surface: '#182438',
        mint: '#85f0c1',
        lilac: '#c4b5fd',
      },
      boxShadow: { glow: '0 12px 40px rgba(0, 0, 0, 0.24)' },
    },
  },
  plugins: [],
};
