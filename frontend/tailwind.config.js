import defaultTheme from 'tailwindcss/defaultTheme';

const colors = Object.fromEntries(
  ['background', 'foreground', 'border', 'input', 'ring'].map((name) => [name, `hsl(var(--${name}))`]),
);

for (const name of ['card', 'primary', 'secondary', 'muted', 'accent', 'destructive']) {
  colors[name] = { DEFAULT: `hsl(var(--${name}))`, foreground: `hsl(var(--${name}-foreground))` };
}

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors,
      fontFamily: { sans: ['Inter', ...defaultTheme.fontFamily.sans] },
      // Type scale: [size, { lineHeight, letterSpacing }]
      fontSize: {
        xs: ['0.75rem', { lineHeight: '1.125rem' }],
        sm: ['0.875rem', { lineHeight: '1.375rem' }],
        base: ['1rem', { lineHeight: '1.625rem' }],
        lg: ['1.125rem', { lineHeight: '1.75rem' }],
        xl: ['1.25rem', { lineHeight: '1.75rem', letterSpacing: '-0.01em' }],
        '2xl': ['1.5rem', { lineHeight: '2rem', letterSpacing: '-0.02em' }],
        '3xl': ['1.875rem', { lineHeight: '2.25rem', letterSpacing: '-0.025em' }],
        '4xl': ['2.5rem', { lineHeight: '2.75rem', letterSpacing: '-0.03em' }],
        '5xl': ['3.25rem', { lineHeight: '1.1', letterSpacing: '-0.035em' }],
      },
      // Radius scale: controls 10px, cards 16px, panels 24px
      borderRadius: { lg: '0.625rem', xl: '1rem', '2xl': '1.5rem' },
      boxShadow: {
        card: '0 1px 2px hsl(var(--foreground) / 0.05), 0 8px 24px -12px hsl(var(--foreground) / 0.14)',
        lift: '0 1px 2px hsl(var(--foreground) / 0.06), 0 20px 40px -16px hsl(var(--primary) / 0.3)',
      },
      transitionTimingFunction: { out: 'cubic-bezier(0.22, 1, 0.36, 1)' },
      transitionDuration: { DEFAULT: '200ms' },
    },
  },
};
