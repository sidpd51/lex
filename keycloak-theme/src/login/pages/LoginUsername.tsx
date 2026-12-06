import { useState } from "react"

import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { AuthLayout, TextLink } from "../components/auth-layout"
import { SocialProviders } from "../components/social-providers"
import type { PageProps } from "../PageProps"

/** Step 1 of identity-first login. Keycloak uses it once the realm has organizations, so it can
 * route a user by email domain (e.g. to their firm's SSO) before asking for a password. */
export default function LoginUsername({ kcContext, i18n }: PageProps<"login-username.ftl">) {
  const { social, realm, url, usernameHidden, login, registrationDisabled, messagesPerField } = kcContext
  const { msg, msgStr } = i18n
  const [submitting, setSubmitting] = useState(false)

  const usernameError = messagesPerField.existsError("username")
    ? messagesPerField.getFirstError("username")
    : undefined
  const canRegister = realm.password && realm.registrationAllowed && !registrationDisabled

  return (
    <AuthLayout
      kcContext={kcContext}
      i18n={i18n}
      title={msg("loginAccountTitle")}
      description="Welcome back. Enter your email to continue."
      displayMessage={!usernameError}
      footer={
        canRegister && (
          <span>
            {msg("noAccount")} <TextLink href={url.registrationUrl}>{msg("doRegister")}</TextLink>
          </span>
        )
      }
    >
      {realm.password && (
        <form id="kc-form-login" action={url.loginAction} method="post" onSubmit={() => setSubmitting(true)}>
          <FieldGroup>
            {!usernameHidden && (
              <Field data-invalid={usernameError ? true : undefined}>
                <FieldLabel htmlFor="username">
                  {!realm.loginWithEmailAllowed
                    ? msg("username")
                    : !realm.registrationEmailAsUsername
                      ? msg("usernameOrEmail")
                      : msg("email")}
                </FieldLabel>
                <Input
                  id="username"
                  name="username"
                  type="text"
                  defaultValue={login.username ?? ""}
                  autoFocus
                  autoComplete="username"
                  aria-invalid={!!usernameError}
                />
                {usernameError && <FieldError id="input-error">{usernameError}</FieldError>}
              </Field>
            )}
            {realm.rememberMe && !usernameHidden && (
              <Field orientation="horizontal">
                <Checkbox id="rememberMe" name="rememberMe" value="on" defaultChecked={!!login.rememberMe} />
                <FieldLabel htmlFor="rememberMe" className="font-normal">
                  {msg("rememberMe")}
                </FieldLabel>
              </Field>
            )}
            <Button id="kc-login" name="login" type="submit" size="lg" disabled={submitting}>
              {msgStr("doContinue")}
            </Button>
          </FieldGroup>
        </form>
      )}
      <SocialProviders providers={realm.password ? social?.providers : undefined} i18n={i18n} />
    </AuthLayout>
  )
}
