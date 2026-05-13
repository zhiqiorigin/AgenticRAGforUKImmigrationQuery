import { translate } from './dictionaries'
import { useUserPreferenceStore } from '../store/useUserPreferenceStore'

export function useTranslation() {
  const locale = useUserPreferenceStore((state) => state.locale)
  const setLocale = useUserPreferenceStore((state) => state.setLocale)
  const toggleLocale = useUserPreferenceStore((state) => state.toggleLocale)

  return {
    locale,
    setLocale,
    toggleLocale,
    t: (key: string) => translate(locale, key),
  }
}
