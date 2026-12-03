import './awesome.css';
import Link from 'next/link';
import { getTenant } from '../../lib/education';
import SiteFooter from '../components/site-footer';

export const metadata = {
  title: { default: '어썸스쿨', template: '%s · 어썸스쿨' },
  description: '어썸스쿨의 교육을 살펴보고 신청하세요.',
};

export default async function SchoolLayout({ children }) {
  const institution = await getTenant();
  const adminUrl = process.env.ADMIN_URL || '/admin/';
  return (
    <div className="awesome-site">
      <header className="site-header">
        <div className="shell navbar">
          <Link className="brand" href="/">{institution.name}</Link>
          <nav aria-label="주 메뉴">
            <Link href="/courses">교육 목록</Link>
          </nav>
        </div>
      </header>
      <main>{children}</main>
      <SiteFooter institution={institution} adminUrl={adminUrl} />
    </div>
  );
}
