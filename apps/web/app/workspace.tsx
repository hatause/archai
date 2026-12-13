import Link from 'next/link'
import {useTranslations} from 'next-intl'
export default function Workspace({compact}:{compact?:boolean}){const t=useTranslations();return <Link href="/try" className="btn primary" data-compact={compact}>{t('check')}</Link>}
