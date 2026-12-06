# LexWorkspace Keycloak login theme

Keycloak's login, registration and password pages, rebuilt with **shadcn/ui** using
[Keycloakify](https://docs.keycloakify.dev) 11. The setup matches `frontend/`: Base UI with the Nova
preset, Tailwind v4 and the same theme tokens, so the sign-in pages look like the app. Light, dark
and system mode are all supported.

## Pages

| Keycloak page | Implementation |
| --- | --- |
| `login.ftl` | `src/login/pages/Login.tsx`. Passkey (conditional WebAuthn) login falls back to the default page. |
| `login-username.ftl`, `login-password.ftl` | `LoginUsername.tsx`, `LoginPassword.tsx`. Once the realm has any organization, Keycloak asks for the email first (`login-username.ftl`), then shows `login.ftl` with the username fixed. `login-password.ftl` only appears if the browser flow is set up with separate username and password steps. |
| `register.ftl` | `src/login/pages/Register.tsx`. Fields come from the realm's user profile. Falls back to the default page if the profile uses select, multivalued or radio fields, or if reCAPTCHA is on. |
| `login-reset-password.ftl` | `src/login/pages/LoginResetPassword.tsx` |
| `login-update-password.ftl` | `src/login/pages/LoginUpdatePassword.tsx` |
| `error.ftl`, `info.ftl` | `src/login/pages/Error.tsx`, `Info.tsx` |
| Everything else (OTP, verify email, update profile, logout confirm, terms, IdP linking, ...) | Keycloakify's default PatternFly look, unchanged |

`src/login/components/auth-layout.tsx` replaces Keycloakify's `Template`. It shows Keycloak's
messages as shadcn `Alert`s and keeps Keycloak's session-polling scripts. Tailwind is imported only
by the custom pages, so it never restyles the fallback pages.

Keep the element IDs and `name`s (`#username`, `#password`, `#kc-login`, `credentialId`, and so on).
Keycloak's form handling, `backend/devtools` and the browser tests rely on them.

## Theme

The app sends the user's choice as `?ui_theme=light|dark|system` on the login URL
(`frontend/src/lib/auth.ts`). The inline script in `index.html` saves it to Keycloak's origin and
applies it before first paint. With no choice passed, the pages follow the OS.
`src/lib/theme.ts` and `src/components/theme-provider.tsx` are copies of the app's files, so keep
them identical.

## Develop

```bash
npm install
npm run dev                         # http://localhost:5175/?page=register.ftl  (mock data)
npx shadcn@latest add <component>   # same components.json as the app
```

Any page ID works in `?page=`, for example `login.ftl`, `login-update-password.ftl` or `error.ftl`.
The port is fixed at 5175, because the app uses 5174.

## Build and load into Keycloak

```bash
npm run build-keycloak-theme        # = ./scripts/build-theme.sh
docker compose restart keycloak     # from the repo root
```

The script builds `dist_keycloak/lexworkspace-keycloak-theme.jar` (Keycloak 26 only) and copies it to
`infra/keycloak/providers/`, which compose mounts as Keycloak's `providers/`. Keycloakify needs
Maven. If `mvn` isn't installed, `scripts/docker-maven/mvn` runs it in the `maven:3.9` Docker image
as your user. The first build pulls the image and takes about 2 minutes; later builds take about 25 seconds.

The realm selects the theme with `"loginTheme": "lexworkspace"`. If the JAR is missing, Keycloak
logs an error and falls back to its built-in theme.
