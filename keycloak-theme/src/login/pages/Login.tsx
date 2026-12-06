import { useState } from "react"
import { kcSanitize } from "keycloakify/lib/kcSanitize"
import type { PageProps } from "../PageProps"

import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { AuthLayout, TextLink } from "../components/auth-layout"
import { PasswordInput } from "../components/password-input"
import { SocialProviders } from "../components/social-providers"

type LoginProps = PageProps<"login.ftl">

export default function Login({ kcContext, i18n }: LoginProps) {
  const { social, realm, url, usernameHidden, login, auth, registrationDisabled, messagesPerField } =
    kcContext
  const { msg, msgStr } = i18n
  const [submitting, setSubmitting] = useState(false)

  const hasCredentialError = messagesPerField.existsError("username", "password")
  const credentialError = hasCredentialError
    ? kcSanitize(messagesPerField.getFirstError("username", "password"))
    : undefined
  const usernameLabel = !realm.loginWithEmailAllowed
    ? msg("username")
    : !realm.registrationEmailAsUsername
      ? msg("usernameOrEmail")
      : msg("email")
  const providers = realm.password ? social?.providers : undefined
  const canRegister = realm.password && realm.registrationAllowed && !registrationDisabled

  return (
    <AuthLayout
      kcContext={kcContext}
      i18n={i18n}
      title={msg("loginAccountTitle")}
      description="Welcome back. Sign in to continue to your workspace."
      displayMessage={!hasCredentialError}
      footer={
        canRegister && (
          <span>
            {msg("noAccount")} <TextLink href={url.registrationUrl}>{msg("doRegister")}</TextLink>
          </span>
        )
      }
    >
      {realm.password && (
        <form
          id="kc-form-login"
          action={url.loginAction}
          method="post"
          onSubmit={() => setSubmitting(true)}
        >
          <FieldGroup>
            {!usernameHidden && (
              <Field data-invalid={hasCredentialError || undefined}>
                <FieldLabel htmlFor="username">{usernameLabel}</FieldLabel>
                <Input
                  id="username"
                  name="username"
                  type="text"
                  defaultValue={login.username ?? ""}
                  autoFocus
                  autoComplete="username"
                  aria-invalid={hasCredentialError}
                />
              </Field>
            )}
            <Field data-invalid={hasCredentialError || undefined}>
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
                autoComplete="current-password"
                aria-invalid={hasCredentialError}
              />
              {credentialError && (
                <FieldError id="input-error">
                  <span dangerouslySetInnerHTML={{ __html: credentialError }} />
                </FieldError>
              )}
            </Field>
            {realm.rememberMe && !usernameHidden && (
              <Field orientation="horizontal">
                <Checkbox
                  id="rememberMe"
                  name="rememberMe"
                  value="on"
                  defaultChecked={!!login.rememberMe}
                />
                <FieldLabel htmlFor="rememberMe" className="font-normal">
                  {msg("rememberMe")}
                </FieldLabel>
              </Field>
            )}
            <input type="hidden" id="id-hidden-input" name="credentialId" value={auth.selectedCredential} />
            <Button id="kc-login" name="login" type="submit" size="lg" disabled={submitting}>
              {msgStr("doLogIn")}
            </Button>
          </FieldGroup>
        </form>
      )}
      <SocialProviders providers={providers} i18n={i18n} />
    </AuthLayout>
  )
}
