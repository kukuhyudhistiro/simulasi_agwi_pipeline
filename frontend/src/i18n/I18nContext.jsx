import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import id from './id.json'
import en from './en.json'

// UI language: Bahasa Indonesia by default, English on toggle. Technical terms
// (Gabor kernel, orientation, feature map, edge map) stay in English in both.
const DICTS = { id, en }
const I18nCtx = createContext(null)

export function I18nProvider({ children }) {
  const [lang, setLang] = useState(() => localStorage.getItem('lang') || 'id')
  useEffect(() => {
    localStorage.setItem('lang', lang)
    document.documentElement.lang = lang
  }, [lang])
  // t('a.b.c') looks up the dictionary; pick({id, en}) selects a bilingual field
  // (used for formulas.json and trace notes).
  const t = useCallback(
    (key) => key.split('.').reduce((o, k) => (o == null ? o : o[k]), DICTS[lang]) ?? key,
    [lang],
  )
  const pick = useCallback((obj) => (obj == null ? '' : obj[lang] ?? obj.id ?? ''), [lang])
  const value = useMemo(() => ({ lang, setLang, t, pick }), [lang, t, pick])
  return <I18nCtx.Provider value={value}>{children}</I18nCtx.Provider>
}

export const useI18n = () => useContext(I18nCtx)
