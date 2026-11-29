# GarageDesk

A front-end-only React app that takes a car from drop-off to a paid invoice. Vite + React 18, `useReducer` + Context, no backend, no browser storage (a refresh resets to `src/data/seed.js` on purpose).

## Run
```
npm install
npm run dev      # start
npm test         # unit tests (reducer and selectors)
npm run build    # production build
```

## Features
- **Tier 1:** dashboard, new job form with validation, job board, job detail with live GST estimate, invoice and payment (read-only once paid, print view).
- **Tier 2:** search and filter, role switcher (Advisor, Mechanic, Owner), customers list.
- **Tier 3 (partial):** real bay allocation with no double-booking, dark theme. Not built: parts stock, appointments, revenue chart.
- **Extras:** vehicle problem map (3D with flat fallback), drag and drop between columns, undo on moves, view transitions, keyboard shortcuts (`/` search, `N` new job), phone tab bar.

## Structure
`src/data` seed and constants, `src/state` reducer, store and selectors, `src/utils`, `src/components`, `src/pages`, `src/styles/tokens.css`.

## Design
Research, personas, flows, wireframes, tokens, states, accessibility audit and the decisions log are in `docs/DESIGN.md`.

## Screenshots
Add screenshots of the dashboard, job board, job detail and invoice here.
