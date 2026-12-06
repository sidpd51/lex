import { kcSanitize } from "keycloakify/lib/kcSanitize"
import type { PageProps } from "../PageProps"

import { Button } from "@/components/ui/button"
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { AuthLayout, TextLink } from "../components/auth-layout"

type Props = PageProps<"login-reset-password.ftl">

export default function LoginResetPassword({ kcContext, i18n }: Props) {
  const { url, realm, auth, messagesPerField } = kcContext
  const { msg, msgStr } = i18n
  const usernameError = messagesPerField.existsError("username")
    ? kcSanitize(messagesPerField.get("username"))
    : undefined

  return (
    <AuthLayout
      kcContext={kcContext}
      i18n={i18n}
      title={msg("emailForgotTitle")}
      description={realm.duplicateEmailsAllowed ? msg("emailInstructionUsername") : msg("emailInstruction")}
      displayMessage={!usernameError}
      footer={<TextLink href={url.loginUrl}>{msg("backToLogin")}</TextLink>}
    >
      <form id="kc-reset-password-form" action={url.loginAction} method="post">
        <FieldGroup>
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
              autoFocus
              autoComplete="username"
              defaultValue={auth.attemptedUsername ?? ""}
              aria-invalid={!!usernameError}
            />
            {usernameError && (
              <FieldError id="input-error-username">
                <span dangerouslySetInnerHTML={{ __html: usernameError }} />
              </FieldError>
            )}
          </Field>
          <Button id="kc-reset-password" type="submit" size="lg">
            {msgStr("doSubmit")}
          </Button>
        </FieldGroup>
      </form>
    </AuthLayout>
  )
}
