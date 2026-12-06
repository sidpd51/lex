import { AlertCircleIcon, BuildingIcon, LayersIcon, UserIcon } from "lucide-react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import {
  Item,
  ItemActions,
  ItemContent,
  ItemDescription,
  ItemGroup,
  ItemMedia,
  ItemTitle,
} from "@/components/ui/item"
import { Skeleton } from "@/components/ui/skeleton"
import { useMe, type WorkspaceSummary } from "@/hooks/use-me"

const typeLabel: Record<WorkspaceSummary["workspace_type"], string> = {
  PERSONAL: "Personal workspace",
  ORGANIZATION: "Organization workspace",
}

function WorkspaceItem({ workspace }: { workspace: WorkspaceSummary }) {
  const Icon = workspace.workspace_type === "PERSONAL" ? UserIcon : BuildingIcon
  return (
    <Item variant="outline" role="listitem">
      <ItemMedia variant="icon" title={typeLabel[workspace.workspace_type]}>
        <Icon aria-label={typeLabel[workspace.workspace_type]} />
      </ItemMedia>
      <ItemContent>
        <ItemTitle>{workspace.name}</ItemTitle>
        <ItemDescription className="font-mono text-xs">{workspace.slug}</ItemDescription>
      </ItemContent>
      <ItemActions>
        {workspace.workspace_type === "ORGANIZATION" && (
          <Badge variant="outline">Organization</Badge>
        )}
        {workspace.is_owner && <Badge variant="secondary">Owner</Badge>}
        {workspace.status === "SUSPENDED" && <Badge variant="destructive">Suspended</Badge>}
      </ItemActions>
    </Item>
  )
}

export function WorkspacesCard() {
  const me = useMe()

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <LayersIcon className="size-4 text-muted-foreground" />
          Your workspaces
        </CardTitle>
        <CardDescription>
          Each workspace keeps its own clients and matters. Your personal workspace was created
          when you first signed in.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {me.isPending && (
          <div className="grid gap-2">
            <Skeleton className="h-14 w-full" />
          </div>
        )}
        {me.isError && (
          <Alert variant="destructive">
            <AlertCircleIcon />
            <AlertTitle>Couldn't load your workspaces</AlertTitle>
            <AlertDescription>{me.error.message}</AlertDescription>
          </Alert>
        )}
        {me.data &&
          (me.data.workspaces.length > 0 ? (
            <ItemGroup>
              {me.data.workspaces.map((workspace) => (
                <WorkspaceItem key={workspace.id} workspace={workspace} />
              ))}
            </ItemGroup>
          ) : (
            <p className="text-sm text-muted-foreground">You don't have access to any workspace.</p>
          ))}
      </CardContent>
    </Card>
  )
}
