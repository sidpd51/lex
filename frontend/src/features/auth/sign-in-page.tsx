import { LogInIcon, UserPlusIcon } from "lucide-react"
import { useAuth } from "react-oidc-context"

import { Brand } from "@/components/brand"
import { ModeToggle } from "@/components/mode-toggle"
import { Button } from "@/components/ui/button"
import { signIn } from "@/lib/auth"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"

export function SignInPage() {
  const auth = useAuth()

  return (
    <div className="flex min-h-svh flex-col bg-muted/40">
      <header className="flex items-center justify-between p-4">
        <Brand />
        <ModeToggle />
      </header>
      <main className="flex flex-1 items-center justify-center p-4">
        <Card className="w-full max-w-sm">
          <CardHeader>
            <CardTitle className="text-xl">Welcome to LexWorkspace</CardTitle>
            <CardDescription>
              Clients, matters, court cases, drafts and legal research for Indian law practices,
              in one secure workspace.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-2">
            <Button size="lg" onClick={() => void signIn(auth)}>
              <LogInIcon data-icon="inline-start" />
              Sign in
            </Button>
            <Button
              size="lg"
              variant="outline"
              onClick={() => void signIn(auth, { prompt: "create" })}
            >
              <UserPlusIcon data-icon="inline-start" />
              Create an account
            </Button>
          </CardContent>
          <CardFooter className="text-xs text-muted-foreground">
            Sign-in is handled by LexWorkspace's identity service. Your password is never shared
            with this app.
          </CardFooter>
        </Card>
      </main>
    </div>
  )
}
