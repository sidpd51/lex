import { Fragment, useEffect } from "react"
import type { Attribute } from "keycloakify/login/KcContext"
import { useUserProfileForm, type FormFieldError } from "keycloakify/login/lib/useUserProfileForm"

import { Field, FieldDescription, FieldError, FieldLabel, FieldLegend } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import type { I18n } from "../i18n"
import type { KcContext } from "../KcContext"
import { PasswordInput } from "./password-input"

type ProfileKcContext = Extract<KcContext, { pageId: "register.ftl" }>

/** Input types this component renders. Anything else makes the page fall back to Keycloakify's
 * default form (see KcPage), so an admin adding e.g. a select attribute never breaks sign-up. */
export function isSupportedAttribute(attribute: Attribute): boolean {
  const type = attribute.annotations.inputType
  const singleValued = !attribute.multivalued
  return (
    singleValued &&
    (type === undefined || type === "text" || type === "textarea" || type === "hidden" || type.startsWith("html5-"))
  )
}

function htmlInputType(attribute: Attribute): string {
  if (attribute.name === "email") return "email"
  const type = attribute.annotations.inputType
  return type?.startsWith("html5-") ? type.slice(6) : "text"
}

function Errors({ id, errors }: { id: string; errors: FormFieldError[] }) {
  if (errors.length === 0) return null
  return (
    <FieldError id={id}>
      {errors.map(({ errorMessage }, i) => (
        <Fragment key={i}>
          {i > 0 && <br />}
          {errorMessage}
        </Fragment>
      ))}
    </FieldError>
  )
}

export function UserProfileFields(props: {
  kcContext: ProfileKcContext
  i18n: I18n
  onIsFormSubmittableValueChange: (submittable: boolean) => void
}) {
  const { kcContext, i18n, onIsFormSubmittableValueChange } = props
  const { advancedMsg, advancedMsgStr } = i18n
  const {
    formState: { formFieldStates, isFormSubmittable },
    dispatchFormAction,
  } = useUserProfileForm({ kcContext, i18n, doMakeUserConfirmPassword: true })

  useEffect(() => {
    onIsFormSubmittableValueChange(isFormSubmittable)
  }, [isFormSubmittable, onIsFormSubmittableValueChange])

  let currentGroup = ""

  return (
    <>
      {formFieldStates.map(({ attribute, displayableErrors, valueOrValues }) => {
        const value = typeof valueOrValues === "string" ? valueOrValues : (valueOrValues[0] ?? "")
        const { annotations } = attribute
        const errorId = `input-error-${attribute.name}`
        const invalid = displayableErrors.length > 0

        if (annotations.inputType === "hidden") {
          return <input key={attribute.name} type="hidden" name={attribute.name} value={value} />
        }

        const groupName = attribute.group?.name ?? ""
        const groupHeader =
          groupName !== currentGroup && groupName !== ""
            ? advancedMsg(attribute.group?.displayHeader || groupName)
            : null
        currentGroup = groupName

        const common = {
          id: attribute.name,
          name: attribute.name,
          value,
          disabled: attribute.readOnly,
          "aria-invalid": invalid,
          "aria-describedby": invalid ? errorId : undefined,
          onChange: (event: { target: { value: string } }) =>
            dispatchFormAction({ action: "update", name: attribute.name, valueOrValues: event.target.value }),
          onBlur: () => dispatchFormAction({ action: "focus lost", name: attribute.name, fieldIndex: undefined }),
        }
        const isPassword = attribute.name === "password" || attribute.name === "password-confirm"

        return (
          <Fragment key={attribute.name}>
            {groupHeader && <FieldLegend variant="label">{groupHeader}</FieldLegend>}
            <Field data-invalid={invalid || undefined}>
              <FieldLabel htmlFor={attribute.name}>
                {advancedMsg(attribute.displayName ?? attribute.name)}
                {!attribute.required && (
                  <span className="font-normal text-muted-foreground">(optional)</span>
                )}
              </FieldLabel>
              {annotations.inputHelperTextBefore && (
                <FieldDescription>{advancedMsg(annotations.inputHelperTextBefore)}</FieldDescription>
              )}
              {isPassword ? (
                <PasswordInput {...common} i18n={i18n} autoComplete="new-password" />
              ) : annotations.inputType === "textarea" ? (
                <Textarea {...common} />
              ) : (
                <Input
                  {...common}
                  type={htmlInputType(attribute)}
                  autoComplete={attribute.autocomplete}
                  placeholder={
                    annotations.inputTypePlaceholder
                      ? advancedMsgStr(annotations.inputTypePlaceholder)
                      : undefined
                  }
                  pattern={annotations.inputTypePattern}
                  maxLength={annotations.inputTypeMaxlength ? Number(annotations.inputTypeMaxlength) : undefined}
                  minLength={annotations.inputTypeMinlength ? Number(annotations.inputTypeMinlength) : undefined}
                />
              )}
              <Errors id={errorId} errors={displayableErrors} />
              {annotations.inputHelperTextAfter && (
                <FieldDescription>{advancedMsg(annotations.inputHelperTextAfter)}</FieldDescription>
              )}
            </Field>
          </Fragment>
        )
      })}
    </>
  )
}
