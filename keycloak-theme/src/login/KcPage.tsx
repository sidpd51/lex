import { lazy, Suspense } from "react"
import type { ClassKey } from "keycloakify/login"
import DefaultPage from "keycloakify/login/DefaultPage"
import Template from "keycloakify/login/Template"

import type { KcContext } from "./KcContext"
import { useI18n } from "./i18n"
import { isSupportedAttribute } from "./components/user-profile-fields"

// shadcn/ui pages. Each is lazy so Tailwind's CSS only loads with them and never touches the
// PatternFly-styled fallback pages below.
const Login = lazy(() => import("./pages/Login"))
const Register = lazy(() => import("./pages/Register"))
const LoginUsername = lazy(() => import("./pages/LoginUsername"))
const LoginPassword = lazy(() => import("./pages/LoginPassword"))
const LoginResetPassword = lazy(() => import("./pages/LoginResetPassword"))
const LoginUpdatePassword = lazy(() => import("./pages/LoginUpdatePassword"))
const ErrorPage = lazy(() => import("./pages/Error"))
const Info = lazy(() => import("./pages/Info"))
const UserProfileFormFields = lazy(() => import("keycloakify/login/UserProfileFormFields"))

export default function KcPage({ kcContext }: { kcContext: KcContext }) {
  const { i18n } = useI18n({ kcContext })

  // Pages (or page variants) we haven't designed yet render with Keycloakify's default look
  // rather than a half-working custom one.
  const fallback = (
    <DefaultPage
      kcContext={kcContext}
      i18n={i18n}
      classes={classes}
      Template={Template}
      doUseDefaultCss={true}
      UserProfileFormFields={UserProfileFormFields}
      doMakeUserConfirmPassword={true}
    />
  )

  return (
    <Suspense>
      {(() => {
        switch (kcContext.pageId) {
          case "login.ftl":
            // Passkey (conditional WebAuthn) login isn't designed yet.
            return kcContext.enableWebAuthnConditionalUI ? fallback : <Login kcContext={kcContext} i18n={i18n} />
          // Identity-first login (Keycloak switches to it once any organization exists).
          case "login-username.ftl":
            return kcContext.enableWebAuthnConditionalUI ? fallback : <LoginUsername kcContext={kcContext} i18n={i18n} />
          case "login-password.ftl":
            return kcContext.enableWebAuthnConditionalUI ? fallback : <LoginPassword kcContext={kcContext} i18n={i18n} />
          case "register.ftl": {
            const supported =
              !kcContext.recaptchaRequired &&
              Object.values(kcContext.profile.attributesByName).every(isSupportedAttribute)
            return supported ? <Register kcContext={kcContext} i18n={i18n} /> : fallback
          }
          case "login-reset-password.ftl":
            return <LoginResetPassword kcContext={kcContext} i18n={i18n} />
          case "login-update-password.ftl":
            return <LoginUpdatePassword kcContext={kcContext} i18n={i18n} />
          case "error.ftl":
            return <ErrorPage kcContext={kcContext} i18n={i18n} />
          case "info.ftl":
            return <Info kcContext={kcContext} i18n={i18n} />
          default:
            return fallback
        }
      })()}
    </Suspense>
  )
}

const classes = {} satisfies { [key in ClassKey]?: string }
