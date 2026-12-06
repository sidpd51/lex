import { kcSanitize } from "keycloakify/lib/kcSanitize"
import type { PageProps } from "../PageProps"

import { Button } from "@/components/ui/button"
import { AuthLayout, linkLabel } from "../components/auth-layout"

type Props = PageProps<"info.ftl">

export default function Info({ kcContext, i18n }: Props) {
  const { messageHeader, message, requiredActions, skipLink, pageRedirectUri, actionUri, client } =
    kcContext
  const { msgStr, advancedMsgStr } = i18n

  // Fall back to a neutral title if the header sanitizes to nothing (e.g. it only held markup).
  const rawTitle = kcSanitize(messageHeader ? advancedMsgStr(messageHeader) : message.summary)
  const title = rawTitle.replace(/<[^>]*>/g, "").trim() ? rawTitle : "Notice"
  let body = message.summary?.trim() ?? ""
  if (requiredActions) {
    body +=
      " <b>" +
      requiredActions.map((action) => advancedMsgStr(`requiredAction.${action}`)).join(", ") +
      "</b>"
  }

  const link = skipLink
    ? undefined
    : pageRedirectUri
      ? { href: pageRedirectUri, label: linkLabel(msgStr("backToApplication")) }
      : actionUri
        ? { href: actionUri, label: linkLabel(msgStr("proceedWithAction")) }
        : client.baseUrl
          ? { href: client.baseUrl, label: linkLabel(msgStr("backToApplication")) }
          : undefined

  return (
    <AuthLayout
      kcContext={kcContext}
      i18n={i18n}
      title={<span dangerouslySetInnerHTML={{ __html: title }} />}
      displayMessage={false}
    >
      <p
        id="kc-info-message"
        className="text-sm text-muted-foreground"
        dangerouslySetInnerHTML={{ __html: kcSanitize(body) }}
      />
      {link && (
        <Button size="lg" nativeButton={false} render={<a href={link.href} />}>
          {link.label}
        </Button>
      )}
    </AuthLayout>
  )
}
