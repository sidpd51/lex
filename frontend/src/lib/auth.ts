import { WebStorageStateStore } from "oidc-client-ts"
import type { AuthProviderProps } from "react-oidc-context"

const origin = import.meta.env.VITE_APP_ORIGIN ?? "http://localhost:5174"

export const oidcConfig: AuthProviderProps = {
  authority: import.meta.env.VITE_KEYCLOAK_ISSUER ?? "http://localhost:8080/realms/lexworkspace",
  client_id: import.meta.env.VITE_KEYCLOAK_CLIENT_ID ?? "lexworkspace-web",
  // Must exactly match the redirect URIs registered on the Keycloak client.
  redirect_uri: `${origin}/auth/callback`,
  post_logout_redirect_uri: `${origin}/`,
  scope: "openid profile email",
  // Authorization Code + PKCE (S256) is oidc-client-ts's default for response_type "code".
  // Tokens live in sessionStorage: gone when the tab closes, not shared across tabs.
  userStore: new WebStorageStateStore({ store: window.sessionStorage }),
  // Drop ?code=&state= from the URL once the login callback has been processed.
  onSigninCallback: () => window.history.replaceState({}, document.title, "/"),
}
