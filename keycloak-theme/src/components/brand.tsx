import { ScaleIcon } from "lucide-react"

import { cn } from "@/lib/utils"

export function Brand({ className }: { className?: string }) {
  return (
    <div className={cn("flex items-center gap-2 font-heading font-semibold", className)}>
      <span className="flex size-7 items-center justify-center rounded-md bg-primary text-primary-foreground">
        <ScaleIcon className="size-4" />
      </span>
      LexWorkspace
    </div>
  )
}
