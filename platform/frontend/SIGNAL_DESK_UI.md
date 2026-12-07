# Signal-Desk UI assets

RooflineOS Studio uses the local `signal-desk-ui` kit for its research-paper palette, typography, and review-note component styles. The source kit is tracked at `site/sd-kit/`; `site/site.json` records the upstream kit commit `94f8e64f9c5a3455a252cef282d6158441efbcb0`.

The frontend includes the kit stylesheet and its locally served WOFF2 fonts under `public/signal-desk-ui/`. `src/signal-desk-ui.css` maps the kit's light/dark design tokens into the existing platform component variables. The app imports assets locally and makes no CDN requests. The large static-site `site.js` bundle is not included in the app; interactive behavior remains in the React workspaces.
