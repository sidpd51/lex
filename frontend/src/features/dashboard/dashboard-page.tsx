import { AlertCircleIcon, BadgeCheckIcon, ClockIcon, ShieldCheckIcon } from "lucide-react"
import type { ReactNode } from "react"
import { useAuth } from "react-oidc-context"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"
import { Skeleton } from "@/components/ui/skeleton"
import { WorkspacesCard } from "@/features/workspaces/workspaces-card"
import { useMe } from "@/hooks/use-me"
import { ApiError } from "@/lib/api"

const timeFormat = new Intl.DateTimeFormat("en-IN", { timeStyle: "short", dateStyle: "medium" })

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="grid gap-1 sm:grid-cols-[10rem_1fr] sm:items-center">
      <dt className="text-sm text-muted-foreground">{label}</dt>
      <dd className="min-w-0 text-sm">{children}</dd>
    </div>
  )
}

function IdentityCard() {
  const me = useMe()

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <ShieldCheckIcon className="size-4 text-muted-foreground" />
          Signed in as
        </CardTitle>
        <CardDescription>Returned by the LexWorkspace API after it validated your token.</CardDescription>
      </CardHeader>
      <CardContent>
        {me.isPending && (
          <div className="grid gap-3">
            <Skeleton className="h-5 w-2/3" />
            <Skeleton className="h-5 w-1/2" />
            <Skeleton className="h-5 w-3/4" />
          </div>
        )}
        {me.isError && (
          <Alert variant="destructive">
            <AlertCircleIcon />
            <AlertTitle>
              {me.error instanceof ApiError && me.error.status
                ? `The API rejected the request (${me.error.status})`
                : "Couldn't load your profile"}
            </AlertTitle>
            <AlertDescription>{me.error.message}</AlertDescription>
          </Alert>
        )}
        {me.data && (
          <dl className="grid gap-3">
            <Field label="Name">{me.data.name ?? "—"}</Field>
            <Field label="Email">
              <span className="flex flex-wrap items-center gap-2">
                <span className="truncate">{me.data.email ?? "—"}</span>
                {me.data.email_verified ? (
                  <Badge variant="secondary">
                    <BadgeCheckIcon data-icon="inline-start" />
                    Verified
                  </Badge>
                ) : (
                  <Badge variant="outline">Unverified</Badge>
                )}
              </span>
            </Field>
            <Field label="Keycloak user ID">
              <code className="font-mono text-xs break-all text-muted-foreground">
                {me.data.keycloak_user_id}
              </code>
            </Field>
          </dl>
        )}
      </CardContent>
    </Card>
  )
}

function SessionCard() {
  const user = useAuth().user
  if (!user) return null
  const audience = user.profile.aud
  const audiences = Array.isArray(audience) ? audience : [audience]

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <ClockIcon className="size-4 text-muted-foreground" />
          Session
        </CardTitle>
        <CardDescription>Your access token renews automatically before it expires.</CardDescription>
      </CardHeader>
      <CardContent>
        <dl className="grid gap-3">
          <Field label="Access token expires">
            {user.expires_at ? timeFormat.format(new Date(user.expires_at * 1000)) : "—"}
          </Field>
          <Separator />
          <Field label="Signed in via">
            <span className="flex flex-wrap gap-1">
              {audiences.map((aud) => (
                <Badge key={aud} variant="outline" className="font-mono">
                  {aud}
                </Badge>
              ))}
            </span>
          </Field>
        </dl>
      </CardContent>
    </Card>
  )
}

export function DashboardPage() {
  const profile = useAuth().user?.profile
  const firstName = profile?.given_name ?? profile?.name?.split(" ")[0]

  return (
    <div className="grid gap-6">
      <div className="grid gap-1">
        <h1 className="font-heading text-2xl font-semibold tracking-tight">
          {firstName ? `Welcome, ${firstName}` : "Welcome"}
        </h1>
        <p className="text-sm text-muted-foreground">
          Clients and matters will appear here as they're built.
        </p>
      </div>
      <WorkspacesCard />
      <div className="grid gap-6 lg:grid-cols-2">
        <IdentityCard />
        <SessionCard />
      </div>
    </div>
  )
}
