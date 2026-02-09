/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'cyber-dark': '#080a0f',
        'cyber-darker': '#050608',
      },
      backdropBlur: {
        xs: '2px',
      },
      animation: {
        'pulse-glow': 'pulseGlow 3s ease-in-out infinite',
      },
      fontWeight: {
        'normal': '500',
        'medium': '600',
        'semibold': '700',
        'bold': '800',
      },
    },
  },
  plugins: [],
  safelist: [
    {
      pattern: /(bg|text|border|from|via|to|shadow)-(cyan|amber|red|gray)-(400|500)\/(5|10|20|30|40|50)/,
    },
  ],
}
