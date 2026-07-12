import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { Locale } from '../types/api'

type UserPreferenceState = {
  locale: Locale
  setLocale: (locale: Locale) => void
  toggleLocale: () => void
}

export const useUserPreferenceStore = create<UserPreferenceState>()(
  persist(
    (set, get) => ({
      locale: 'en',
      setLocale: (locale) => set({ locale }),
      toggleLocale: () => set({ locale: get().locale === 'en' ? 'zh-CN' : 'en' }),
    }),
    {
      name: 'ukvisacompass-user-preferences',
      version: 1,
    },
  ),
)

