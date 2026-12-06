import type { I18n } from "./i18n"
import type { KcContext } from "./KcContext"

/** Props of our shadcn pages: unlike Keycloakify's PageProps, no Template/classes/default CSS. */
export type PageProps<PageId extends KcContext["pageId"]> = {
  kcContext: Extract<KcContext, { pageId: PageId }>
  i18n: I18n
}
