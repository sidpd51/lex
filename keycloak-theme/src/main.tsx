import { StrictMode } from "react"
import { createRoot } from "react-dom/client"

import { KcPage } from "./kc.gen"
import type { KcContext } from "./login/KcContext"

async function bootstrap() {
  // `npm run dev`: preview a page with mock data, e.g. http://localhost:5175/?page=register.ftl
  // (Keycloak injects window.kcContext in production; the mock is never bundled for it.)
  if (import.meta.env.DEV && !window.kcContext) {
    const { getKcContextMock } = await import("./login/KcPageStory")
    const pageId = (new URLSearchParams(window.location.search).get("page") ??
      "login.ftl") as KcContext["pageId"]
    window.kcContext = getKcContextMock({ pageId })
  }

  createRoot(document.getElementById("root")!).render(
    <StrictMode>
      {window.kcContext ? <KcPage kcContext={window.kcContext} /> : <h1>No Keycloak Context</h1>}
    </StrictMode>,
  )
}

void bootstrap()
