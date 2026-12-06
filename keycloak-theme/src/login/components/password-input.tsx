import { EyeIcon, EyeOffIcon } from "lucide-react"
import { useState, type ComponentProps } from "react"

import { InputGroup, InputGroupAddon, InputGroupButton, InputGroupInput } from "@/components/ui/input-group"
import type { I18n } from "../i18n"

type PasswordInputProps = Omit<ComponentProps<typeof InputGroupInput>, "type"> & {
  id: string
  i18n: I18n
}

export function PasswordInput({ id, i18n, ...props }: PasswordInputProps) {
  const [revealed, setRevealed] = useState(false)
  const { msgStr } = i18n

  return (
    <InputGroup>
      <InputGroupInput id={id} type={revealed ? "text" : "password"} {...props} />
      <InputGroupAddon align="inline-end">
        <InputGroupButton
          size="icon-xs"
          aria-label={msgStr(revealed ? "hidePassword" : "showPassword")}
          aria-controls={id}
          onClick={() => setRevealed((value) => !value)}
        >
          {revealed ? <EyeOffIcon /> : <EyeIcon />}
        </InputGroupButton>
      </InputGroupAddon>
    </InputGroup>
  )
}
