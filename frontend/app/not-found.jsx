import Link from 'next/link';

export default function NotFound() {
  return (
    <main className="shell block">
      <h1>페이지를 찾을 수 없습니다</h1>
      <p className="lead">교육 주소를 확인해 주세요.</p>
      <Link className="button" href="/">교육 목록</Link>
    </main>
  );
}
