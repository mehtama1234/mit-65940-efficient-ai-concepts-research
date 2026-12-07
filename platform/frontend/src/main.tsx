import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@mehtama1234/signal-desk-ui/css/core.css";
import "@mehtama1234/signal-desk-ui/fonts.css";
import "@mehtama1234/signal-desk-ui/css/editor.css";
import "@mehtama1234/signal-desk-ui/css/finance.css";
import "@mehtama1234/signal-desk-ui/css/flow/Architecture.css";
import "@mehtama1234/signal-desk-ui/css/boards/ScLedger.css";
import "@mehtama1234/signal-desk-ui/css/boards/EvSealed.css";
import { App } from "./App";
import "./signal-desk-ui.css";
import "./styles.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
