import Link from 'next/link';

export default function SiteFooter({ institution, adminUrl = '/admin/' }) {
  const email = institution?.contact_email;
  const demoEmail = email?.endsWith('@example.test');

  return (
    <footer className="site-footer">
      <div className="shell">
        <div className="footer-grid">
          <div className="footer-brand">
            <Link className="brand" href="/">{institution?.name ?? '어썸스쿨'}</Link>
            {institution && <p>{institution.home_intro}</p>}
          </div>
          <nav className="footer-links" aria-label="푸터 메뉴">
            {institution && <Link href="/courses">교육 목록</Link>}
            <a href={adminUrl}>운영자 로그인</a>
          </nav>
          {email && (
            <address className="footer-contact">
              <strong>교육 문의</strong>
              {demoEmail ? <span>{email} <small>(데모)</small></span> : <a href={`mailto:${email}`}>{email}</a>}
            </address>
          )}
        </div>
        <div className="footer-bottom"><span>어썸스쿨 · 교육 신청 서비스</span></div>
      </div>
    </footer>
  );
}
