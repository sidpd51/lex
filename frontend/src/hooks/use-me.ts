import { useQuery } from "@tanstack/react-query"
import { useAuth } from "react-oidc-context"

import { apiGet } from "@/lib/api"

export type WorkspaceSummary = {
  id: string
  name: string
  slug: string
  workspace_type: "PERSONAL" | "ORGANIZATION"
  status: "ACTIVE" | "SUSPENDED" | "ARCHIVED"
  is_owner: boolean
}

export type Me = {
  id: string
  keycloak_user_id: string
  email: string | null
  email_verified: boolean | null
  name: string | null
  status: string
  workspaces: WorkspaceSummary[]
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
