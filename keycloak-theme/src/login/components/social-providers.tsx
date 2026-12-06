import { kcSanitize } from "keycloakify/lib/kcSanitize"

import { buttonVariants } from "@/components/ui/button"
import { FieldSeparator } from "@/components/ui/field"
import type { I18n } from "../i18n"
import type { KcContext } from "../KcContext"

type Provider = NonNullable<NonNullable<Extract<KcContext, { pageId: "login.ftl" }>["social"]>["providers"]>[number]

/** "Or sign in with" buttons for identity providers (Google, a firm's SSO, ...). */
export function SocialProviders({ providers, i18n }: { providers: Provider[] | undefined; i18n: I18n }) {
  if (!providers?.length) return null
  return (
    <div id="kc-social-providers" className="grid gap-4">
      <FieldSeparator>{i18n.msg("identity-provider-login-label")}</FieldSeparator>
      <div className="grid gap-2">
        {providers.map((provider) => (
          <a
            key={provider.alias}
            id={`social-${provider.alias}`}
            href={provider.loginUrl}
            className={buttonVariants({ variant: "outline", size: "lg" })}
          >
            <span dangerouslySetInnerHTML={{ __html: kcSanitize(provider.displayName) }} />
          </a>
        ))}
      </div>
    </div>
  )
}
