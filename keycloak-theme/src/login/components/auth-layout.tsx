import "@/index.css"

import { AlertCircleIcon, CheckCircle2Icon, InfoIcon, RotateCcwIcon, TriangleAlertIcon } from "lucide-react"
import { useEffect, type ReactNode } from "react"
import { kcSanitize } from "keycloakify/lib/kcSanitize"
import { useInitialize } from "keycloakify/login/Template.useInitialize"

import { Brand } from "@/components/brand"
import { ModeToggle } from "@/components/mode-toggle"
import { ThemeProvider } from "@/components/theme-provider"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import type { I18n } from "../i18n"
import type { KcContext } from "../KcContext"

type AuthLayoutProps = {
  kcContext: KcContext
  i18n: I18n
  title: ReactNode
  description?: ReactNode
  /** Show Keycloak's page-level message (errors, info). Pages turn this off when they show the
   * message next to a field instead. */
  displayMessage?: boolean
  footer?: ReactNode
  children?: ReactNode
}

const messageIcons = {
  error: AlertCircleIcon,
  warning: TriangleAlertIcon,
  success: CheckCircle2Icon,
  info: InfoIcon,
} as const

/** Replaces Keycloakify's Template: same behaviour, shadcn/ui look. */
export function AuthLayout(props: AuthLayoutProps) {
  const { kcContext, i18n, title, description, displayMessage = true, footer, children } = props
  const { realm, auth, url, message, isAppInitiatedAction } = kcContext
  const { msg, msgStr } = i18n

  useEffect(() => {
    document.title = msgStr("loginTitle", realm.displayName || realm.name)
  }, [msgStr, realm.displayName, realm.name])

  // Keeps Keycloak's own scripts: session polling, "logged in from another tab" detection and any
  // realm-provided scripts. Default CSS stays off; Tailwind/shadcn provide all styling.
  const { isReadyToRender } = useInitialize({ kcContext, doUseDefaultCss: false })
  if (!isReadyToRender) return null

  const showMessage =
    displayMessage &&
    message !== undefined &&
    // App-initiated actions shouldn't nag about the action the user is already doing.
    (message.type !== "warning" || !isAppInitiatedAction)
  const MessageIcon = message ? messageIcons[message.type] : InfoIcon
  const showAttemptedUsername = auth?.showUsername && !auth.showResetCredentials

  return (
    <ThemeProvider>
      <div className="flex min-h-svh flex-col bg-muted/40">
        <header className="flex items-center justify-between p-4">
          <Brand />
          <ModeToggle />
        </header>
        <main className="flex flex-1 items-start justify-center p-4 sm:items-center">
          <Card className="w-full max-w-sm">
            <CardHeader>
              <CardTitle className="text-xl">{title}</CardTitle>
              {description && <CardDescription>{description}</CardDescription>}
              {showAttemptedUsername && (
                <div className="flex items-center justify-between gap-2 rounded-md border bg-muted/50 px-2.5 py-1.5 text-sm">
                  <span className="truncate" id="kc-attempted-username">
                    {auth.attemptedUsername}
                  </span>
                  <Button
                    variant="ghost"
                    size="icon-xs"
                    nativeButton={false}
                    render={<a href={url.loginRestartFlowUrl} id="reset-login" />}
                    aria-label={msgStr("restartLoginTooltip")}
                    title={msgStr("restartLoginTooltip")}
                  >
                    <RotateCcwIcon />
                  </Button>
                </div>
              )}
            </CardHeader>
            <CardContent className="grid gap-4">
              {showMessage && message && (
                <Alert variant={message.type === "error" ? "destructive" : "default"}>
                  <MessageIcon />
                  <AlertDescription>
                    <span dangerouslySetInnerHTML={{ __html: kcSanitize(message.summary) }} />
                  </AlertDescription>
                </Alert>
              )}
              {children}
              {auth?.showTryAnotherWayLink && (
                <form id="kc-select-try-another-way-form" action={url.loginAction} method="post">
                  <input type="hidden" name="tryAnotherWay" value="on" />
                  <Button type="submit" variant="link" className="h-auto p-0">
                    {msg("doTryAnotherWay")}
                  </Button>
                </form>
              )}
            </CardContent>
            {footer && (
              <CardFooter className="justify-center text-sm text-muted-foreground">{footer}</CardFooter>
            )}
          </Card>
        </main>
      </div>
    </ThemeProvider>
  )
}

/** A text link styled like shadcn's link button, for plain navigations inside forms. */
export function TextLink({ href, children, id }: { href: string; children: ReactNode; id?: string }) {
  return (
    <a
      id={id}
      href={href}
      className="font-medium text-foreground underline-offset-4 hover:underline"
    >
      {children}
    </a>
  )
}

/** Keycloak's link texts carry « » arrows ("« Back to Application"); drop them for buttons.
 * Real Keycloak sends them as HTML entities (`&laquo;`), so decode before stripping. */
export function linkLabel(text: string): string {
  const decoded = new DOMParser().parseFromString(text, "text/html").documentElement.textContent ?? text
  return decoded.replace(/^[«»]\s*/, "").replace(/\s*[«»]$/, "").trim()
}
