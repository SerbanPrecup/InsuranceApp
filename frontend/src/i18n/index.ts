import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import en from './locales/en.json'
import ro from './locales/ro.json'

export type Lang = 'ro' | 'en'
export const LANGS: Lang[] = ['ro', 'en']
const STORAGE_KEY = 'insuranceapp.lang'

const stored = localStorage.getItem(STORAGE_KEY)
const initial: Lang = stored === 'en' || stored === 'ro' ? stored : 'ro'

i18n.use(initReactI18next).init({
  resources: { ro: { translation: ro }, en: { translation: en } },
  lng: initial,
  fallbackLng: 'ro',
  interpolation: { escapeValue: false },
})

i18n.on('languageChanged', (lng) => {
  localStorage.setItem(STORAGE_KEY, lng)
  document.documentElement.lang = lng
})
document.documentElement.lang = initial

export default i18n
