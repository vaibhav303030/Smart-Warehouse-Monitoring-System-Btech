import { useTranslation } from 'react-i18next';

export default function LanguageSelector() {
  const { t, i18n } = useTranslation();
  const language = i18n.resolvedLanguage || 'en';

  return (
    <label className="flex items-center gap-2 text-xs text-stone-500">
      <span>{t('language')}</span>
      <select
        value={language}
        onChange={(event) => i18n.changeLanguage(event.target.value)}
        className="rounded-lg border border-stone-200 bg-white px-2 py-1.5 text-xs font-medium text-stone-700 focus:outline-none focus:ring-2 focus:ring-green-500"
        aria-label={t('language')}
      >
        <option value="en">{t('languages.en')}</option>
        <option value="hi">{t('languages.hi')}</option>
        <option value="mr">{t('languages.mr')}</option>
      </select>
    </label>
  );
}