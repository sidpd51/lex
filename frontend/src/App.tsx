import { AlertCircleIcon, Loader2Icon } from "lucide-react"
import { useAuth } from "react-oidc-context"

import { AppShell } from "@/components/layout/app-shell"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { signIn } from "@/lib/auth"
import { SignInPage } from "@/features/auth/sign-in-page"
import { DashboardPage } from "@/features/dashboard/dashboard-page"

function FullPageMessage({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-svh items-center justify-center bg-muted/40 p-4">{children}</div>
  )
}

export default function App() {
  const auth = useAuth()

  if (auth.isLoading || auth.activeNavigator) {
    return (
      <FullPageMessage>
        <Loader2Icon className="size-6 animate-spin text-muted-foreground" aria-label="Loading" />
      </FullPageMessage>
    )
  }

  if (auth.error) {
    return (
      <FullPageMessage>
        <Alert variant="destructive" className="max-w-md">
          <AlertCircleIcon />
          <AlertTitle>Sign-in failed</AlertTitle>
          <AlertDescription className="grid gap-3">
            <p>{auth.error.message}</p>
            <Button variant="outline" onClick={() => void signIn(auth)}>
              Try again
            </Button>
          </AlertDescription>
        </Alert>
      </FullPageMessage>
    )
  }

  if (!auth.isAuthenticated) return <SignInPage />

  return (
    <AppShell>
      <DashboardPage />
    </AppShell>
  )
}
