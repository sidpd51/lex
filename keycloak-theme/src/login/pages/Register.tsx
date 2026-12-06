import { useState } from "react"
import { kcSanitize } from "keycloakify/lib/kcSanitize"
import type { PageProps } from "../PageProps"

import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Field, FieldContent, FieldDescription, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { AuthLayout, TextLink } from "../components/auth-layout"
import { UserProfileFields } from "../components/user-profile-fields"

type RegisterProps = PageProps<"register.ftl">

export default function Register({ kcContext, i18n }: RegisterProps) {
  const { messageHeader, url, messagesPerField, termsAcceptanceRequired } = kcContext
  const { msg, msgStr, advancedMsg } = i18n
  const [isFormSubmittable, setIsFormSubmittable] = useState(false)
  const [areTermsAccepted, setAreTermsAccepted] = useState(false)
  const termsError = messagesPerField.existsError("termsAccepted")
    ? kcSanitize(messagesPerField.get("termsAccepted"))
    : undefined

  return (
    <AuthLayout
      kcContext={kcContext}
      i18n={i18n}
      title={messageHeader !== undefined ? advancedMsg(messageHeader) : "Create your account"}
      description="One account for your personal workspace and any firms that invite you."
      displayMessage={messagesPerField.exists("global")}
      footer={
        <span>
          Already have an account? <TextLink href={url.loginUrl}>{msg("doLogIn")}</TextLink>
        </span>
      }
    >
      <form id="kc-register-form" action={url.registrationAction} method="post">
        <FieldGroup>
          <UserProfileFields
            kcContext={kcContext}
            i18n={i18n}
            onIsFormSubmittableValueChange={setIsFormSubmittable}
          />
          {termsAcceptanceRequired && (
            <Field orientation="horizontal" data-invalid={termsError ? true : undefined}>
              <Checkbox
                id="termsAccepted"
                name="termsAccepted"
                value="on"
                checked={areTermsAccepted}
                onCheckedChange={(checked) => setAreTermsAccepted(checked === true)}
                aria-invalid={!!termsError}
              />
              <FieldContent>
                <FieldLabel htmlFor="termsAccepted">{msg("acceptTerms")}</FieldLabel>
                <FieldDescription>{msg("termsText")}</FieldDescription>
                {termsError && (
                  <FieldError id="input-error-terms-accepted">
                    <span dangerouslySetInnerHTML={{ __html: termsError }} />
                  </FieldError>
                )}
              </FieldContent>
            </Field>
          )}
          <Button
            id="kc-register"
            type="submit"
            size="lg"
            disabled={!isFormSubmittable || (termsAcceptanceRequired && !areTermsAccepted)}
          >
            {msgStr("doRegister")}
          </Button>
        </FieldGroup>
      </form>
    </AuthLayout>
  )
}
