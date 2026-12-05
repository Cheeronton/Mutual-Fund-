# web

Next.js front end. See the repository README for setup; from this folder:

- `npm run dev`: development server on http://localhost:3000
- `npm test`: Vitest unit tests
- `npm run test:e2e`: Playwright tests (needs `npm run build` first)
- `npm run lint`, `npm run typecheck`, `npm run format:check`

Design tokens live in `app/globals.css` (CSS variables) and `lib/tokens.ts` (the same
values as data, so tests can check WCAG contrast). Fund colours: `lib/palette.ts`.
Indian number and date formatting: `lib/format.ts`.
