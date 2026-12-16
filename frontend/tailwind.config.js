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
      borderRadius: { lg: 'var(--radius)' },
    },
  },
};
