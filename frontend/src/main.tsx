import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { StrictMode } from "react"
import { createRoot } from "react-dom/client"
import { AuthProvider } from "react-oidc-context"

import App from "@/App"
import { ThemeProvider } from "@/components/theme-provider"
import { oidcConfig } from "@/lib/auth"
import "@/index.css"

// Keycloak's issuer and redirect URIs are pinned to localhost; on 127.0.0.1 the login round
// trip would land on a different origin (and different sessionStorage). Normalise in dev.
if (import.meta.env.DEV && window.location.hostname === "127.0.0.1") {
  window.location.replace(window.location.href.replace("127.0.0.1", "localhost"))
}

const queryClient = new QueryClient()

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <ThemeProvider>
      <AuthProvider {...oidcConfig}>
        <QueryClientProvider client={queryClient}>
          <App />
        </QueryClientProvider>
      </AuthProvider>
    </ThemeProvider>
  </StrictMode>,
)
