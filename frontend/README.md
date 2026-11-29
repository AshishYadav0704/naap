# Naap web app

React 19 + TypeScript + Vite + Tailwind CSS 4. See the main [README](../README.md) for the product, architecture and setup.

```bash
npm ci
npm run dev        # http://localhost:5173 (proxies /api to the API on :3000)
npm run build      # type-check + production build into dist/
```

Key modules: `src/voice/useVoice.ts` (hands-free recognition and voice-activity detection), `src/fitting/model.ts` (fitting state), `src/components/TapeReader.tsx` (the sliding tape), `src/screens/Measure.tsx` (the fitting screen).
