/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        navy:  {950: '#07090f',900: '#0d1117', 800: '#131920',700: '#1a2332',600: '#22304a', 500: '#2d3f63' },
        cyan:  { 400: '#22d3ee', 500: '#06b6d4', 600: '#0891b2' },
        coral: { 400: '#fb7185', 500: '#f43f5e', 600: '#e11d48' },
        safe:  { DEFAULT: '#10b981', light: '#d1fae5' },
        phish: { DEFAULT: '#f43f5e', light: '#ffe4e6' },
      },
      fontFamily: {
        sans:  ['Sora', 'system-ui', 'sans-serif'],
        mono:  ['JetBrains Mono', 'monospace'],
      },
      animation: {
        'pulse-slow':    'pulse 3s cubic-bezier(0.4,0,0.6,1) infinite',
        'slide-up':      'slideUp 0.4s ease-out',
        'fade-in':       'fadeIn 0.3s ease-out',
        'scan-line':     'scanLine 1.5s linear infinite',
        'glow':          'glow 2s ease-in-out infinite alternate',
      },
      keyframes: {
        slideUp:  { '0%': { opacity:0, transform:'translateY(16px)' }, '100%': { opacity:1, transform:'translateY(0)' } },
        fadeIn:   { '0%': { opacity:0 }, '100%': { opacity:1 } },
        scanLine: { '0%': { top:'0%' }, '100%': { top:'100%' } },
        glow:     { '0%': { boxShadow:'0 0 8px rgba(34,211,238,0.3)' }, '100%': { boxShadow:'0 0 24px rgba(34,211,238,0.7)' } },
      },
      backdropBlur: { xs: '2px' },
    },
  },
  plugins: [],
}
