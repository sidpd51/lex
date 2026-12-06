import { kcSanitize } from "keycloakify/lib/kcSanitize"
import type { PageProps } from "../PageProps"

import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { AuthLayout } from "../components/auth-layout"
import { PasswordInput } from "../components/password-input"

type Props = PageProps<"login-update-password.ftl">

export default function LoginUpdatePassword({ kcContext, i18n }: Props) {
  const { url, messagesPerField, isAppInitiatedAction } = kcContext
  const { msg, msgStr } = i18n
  const anyError = messagesPerField.existsError("password", "password-confirm")
  const passwordError = messagesPerField.existsError("password")
    ? kcSanitize(messagesPerField.get("password"))
    : undefined
  const confirmError = messagesPerField.existsError("password-confirm")
    ? kcSanitize(messagesPerField.get("password-confirm"))
    : undefined

  return (
    <AuthLayout
      kcContext={kcContext}
      i18n={i18n}
      title={msg("updatePasswordTitle")}
      description="Choose a new password for your account."
      displayMessage={!anyError}
    >
      <form id="kc-passwd-update-form" action={url.loginAction} method="post">
        <FieldGroup>
          <Field data-invalid={anyError || undefined}>
            <FieldLabel htmlFor="password-new">{msg("passwordNew")}</FieldLabel>
            <PasswordInput
              id="password-new"
              name="password-new"
              i18n={i18n}
              autoFocus
              autoComplete="new-password"
              aria-invalid={anyError}
            />
            {passwordError && (
              <FieldError id="input-error-password">
                <span dangerouslySetInnerHTML={{ __html: passwordError }} />
              </FieldError>
            )}
          </Field>
          <Field data-invalid={anyError || undefined}>
            <FieldLabel htmlFor="password-confirm">{msg("passwordConfirm")}</FieldLabel>
            <PasswordInput
              id="password-confirm"
              name="password-confirm"
              i18n={i18n}
              autoComplete="new-password"
              aria-invalid={anyError}
            />
            {confirmError && (
              <FieldError id="input-error-password-confirm">
                <span dangerouslySetInnerHTML={{ __html: confirmError }} />
              </FieldError>
            )}
          </Field>
          <Field orientation="horizontal">
            <Checkbox id="logout-sessions" name="logout-sessions" value="on" />
            <FieldLabel htmlFor="logout-sessions" className="font-normal">
              {msg("logoutOtherSessions")}
            </FieldLabel>
          </Field>
          <div className="grid gap-2">
            <Button id="kc-update-password" type="submit" size="lg">
              {msgStr("doSubmit")}
            </Button>
            {isAppInitiatedAction && (
              <Button type="submit" name="cancel-aia" value="true" variant="outline" size="lg">
                {msg("doCancel")}
              </Button>
            )}
          </div>
        </FieldGroup>
      </form>
    </AuthLayout>
  )
}
