/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        hydro: {
          background: '#071426',
          surface: '#0D1F35',
          card: '#102A43',
          cyan: '#22D3EE',
          blue: '#3B82F6',
        },
      },
    },
  },
  plugins: [],
}
