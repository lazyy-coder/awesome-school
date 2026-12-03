'use client';

export default function ErrorPage({ reset }) {
  return (
    <main className="shell block">
      <h1>화면을 불러오지 못했습니다</h1>
      <p className="lead">잠시 후 다시 시도해 주세요.</p>
      <button className="button" type="button" onClick={reset}>다시 시도</button>
    </main>
  );
}
