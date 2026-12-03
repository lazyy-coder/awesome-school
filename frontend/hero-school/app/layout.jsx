import './school.css';
import Link from 'next/link';

export const metadata = { title: { default: '히어로스쿨', template: '%s · 히어로스쿨' } };

export default function Layout({ children }) {
  return <html lang="ko"><body>
    <header className="school-header">
      <Link href="/visit"><img src="/visit-assets/wordmark.png" width="151" height="38" alt="히어로스쿨" /></Link>
      <nav aria-label="주 메뉴"><Link href="/visit">찾아가는 교육</Link></nav>
    </header>
    <main>{children}</main>
  </body></html>;
}
