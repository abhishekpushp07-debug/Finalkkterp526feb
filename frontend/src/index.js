import React from "react";
import ReactDOM from "react-dom/client";
import "./services/blankScreen";
import "@/index.css";
import App from "@/App";
import { enforceStrictBackendMatch } from "./guards/backendMatchGuard";
import { toast } from "sonner";
import axios from "axios";
import { installBusyReadRetry } from "./services/busyReadRetry";

// Direct axios users (e.g. Company Insights) also retry reads that overlapped a save.
installBusyReadRetry(axios);

// API validation errors arrive as arrays/objects; React cannot render them as a toast child (crash #31).
const toastText = m => (typeof m === "string" || React.isValidElement(m) || m == null ? m
  : Array.isArray(m) ? m.map(d => d?.msg || String(d)).join("; ") : m.msg || m.message || String(m));
const originalToastError = toast.error;
toast.error = (message, options) => originalToastError(toastText(message), options);

// S0_STRICT_BACKEND_MATCH — runs BEFORE React mount.
// Same-origin "/api" always passes. Blocks only on cross-origin mismatch.
const guardResult = enforceStrictBackendMatch(true);
if (!guardResult.ok) {
  // Block screen already rendered by the guard. Stop here.
} else {

// Suppress React hydration warnings caused by Emergent platform's
// data-ve-dynamic span injection. These are NOT app bugs — the platform
// injects <span> elements into the DOM after React renders, which React
// detects as mismatches. This only happens in the preview environment.
const originalError = console.error;
console.error = (...args) => {
  const msg = typeof args[0] === 'string' ? args[0] : '';
  if (msg.includes('cannot be a child of') || msg.includes('hydration error')) return;
  originalError.apply(console, args);
};

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(<App />);

}
