import Link from 'next/link';
import { getTenant } from '../../lib/education';
import SiteFooter from '../components/site-footer';

export default async function SchoolLayout({ children }) {
  const institution = await getTenant();
  const adminUrl = process.env.ADMIN_URL || '/admin/';
  return (
    <>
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
    </>
  );
}
