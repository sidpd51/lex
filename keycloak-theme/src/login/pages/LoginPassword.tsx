import { useState } from "react"
import { kcSanitize } from "keycloakify/lib/kcSanitize"

import { Button } from "@/components/ui/button"
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { AuthLayout } from "../components/auth-layout"
import { PasswordInput } from "../components/password-input"
import type { PageProps } from "../PageProps"

/** Step 2 of identity-first login. The layout shows the email from step 1 with a "restart" link. */
export default function LoginPassword({ kcContext, i18n }: PageProps<"login-password.ftl">) {
  const { realm, url, messagesPerField } = kcContext
  const { msg, msgStr } = i18n
  const [submitting, setSubmitting] = useState(false)

  const passwordError = messagesPerField.existsError("password")
    ? kcSanitize(messagesPerField.get("password"))
    : undefined

  return (
    <AuthLayout
      kcContext={kcContext}
      i18n={i18n}
      title={msg("loginAccountTitle")}
      description="Enter your password to continue."
      displayMessage={!passwordError}
    >
      <form id="kc-form-login" action={url.loginAction} method="post" onSubmit={() => setSubmitting(true)}>
        <FieldGroup>
          <Field data-invalid={passwordError ? true : undefined}>
            <div className="flex items-center justify-between">
              <FieldLabel htmlFor="password">{msg("password")}</FieldLabel>
              {realm.resetPasswordAllowed && (
                <a
                  href={url.loginResetCredentialsUrl}
                  className="text-sm text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
                >
                  {msg("doForgotPassword")}
                </a>
              )}
            </div>
            <PasswordInput
              id="password"
              name="password"
              i18n={i18n}
              autoFocus
              autoComplete="current-password"
              aria-invalid={!!passwordError}
            />
            {passwordError && (
              <FieldError id="input-error-password">
                <span dangerouslySetInnerHTML={{ __html: passwordError }} />
              </FieldError>
            )}
          </Field>
          <Button id="kc-login" name="login" type="submit" size="lg" disabled={submitting}>
            {msgStr("doLogIn")}
          </Button>
        </FieldGroup>
      </form>
    </AuthLayout>
  )
}
