import { useQuery } from "@tanstack/react-query"
import { useAuth } from "react-oidc-context"

import { apiGet } from "@/lib/api"

export type Me = {
  keycloak_user_id: string
  email: string | null
  email_verified: boolean | null
  name: string | null
}

export function useMe() {
  const auth = useAuth()
  const token = auth.user?.access_token
  return useQuery({
    queryKey: ["me", auth.user?.profile.sub],
    queryFn: () => apiGet<Me>("/me", token!),
    enabled: Boolean(token),
    retry: false,
  })
}
