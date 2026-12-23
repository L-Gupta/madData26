# frontend/

## Purpose
React app, built with Vite and Tailwind, deployed to Vercel.

## Contents
- `src/`: application source.
- `public/`: static files.
- `index.html`: page shell.
- `package.json`: scripts `dev`, `build`, `lint`, `preview`.
- `vite.config.js`: dev server, forwards `/api` to the backend, and the `@/` path.
- `tailwind.config.js`: theme.
- `postcss.config.js`: loads Tailwind.
- `postcss.config.mjs`: a second PostCSS file.
- `eslint.config.js`: lint rules.
- `jsconfig.json`: editor settings for the `@/` path.
- `components.json`: settings for the shadcn/ui generator.
- `next-env.d.ts`: left over from Next.js, unused.
- `vercel.json`: Vercel build, and sends every address to the app.
- `.env.example`: variables for the backend address.
- `.gitignore`: frontend-only ignores.
- `README.md`: the Vite template text.

## Gotchas
- The project README says Next.js. It is Vite.
