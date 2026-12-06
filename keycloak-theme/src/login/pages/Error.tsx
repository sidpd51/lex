import { kcSanitize } from "keycloakify/lib/kcSanitize"
import type { PageProps } from "../PageProps"

import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { AlertCircleIcon } from "lucide-react"
import { AuthLayout, linkLabel } from "../components/auth-layout"

type Props = PageProps<"error.ftl">

export default function ErrorPage({ kcContext, i18n }: Props) {
  const { message, client, skipLink } = kcContext
  const { msg, msgStr } = i18n

  return (
    <AuthLayout kcContext={kcContext} i18n={i18n} title={msg("errorTitle")} displayMessage={false}>
      <Alert variant="destructive" id="kc-error-message">
        <AlertCircleIcon />
        <AlertDescription>
          <span dangerouslySetInnerHTML={{ __html: kcSanitize(message.summary) }} />
        </AlertDescription>
      </Alert>
      {!skipLink && !!client?.baseUrl && (
        <Button
          variant="outline"
          size="lg"
          nativeButton={false}
          render={<a id="backToApplication" href={client.baseUrl} />}
        >
          {linkLabel(msgStr("backToApplication"))}
        </Button>
      )}
    </AuthLayout>
  )
}
