import Link from 'next/link';
import { getCourse } from '../../../../lib/education';
import { CourseImage } from '../course-list';

export async function generateMetadata({ params }) {
  const { course } = await params;
  return { title: (await getCourse(course)).title };
}

export default async function CoursePage({ params }) {
  const { course } = await params;
  const item = await getCourse(course);
  const base = '/courses';
  const applyUrl = `${base}/${course}/apply`;

  return (
    <article className="shell block course-page">
      <Link className="back" href={base}>교육 목록</Link>
      <header className="course-intro">
        <div>
          <h1>{item.title}</h1>
          <p className="lead">{item.summary}</p>
          <Link className="button" href={applyUrl}>이 교육 신청하기</Link>
        </div>
        <CourseImage className="detail-image" course={item} />
      </header>

      <nav className="course-sections" aria-label="교육 상세 목차">
        <a href="#curriculum">커리큘럼</a>
        <a href="#application-guide">신청 안내</a>
        <a href="#questions">자주 묻는 질문</a>
      </nav>

      <section className="course-section panel" id="curriculum" aria-labelledby="curriculum-title">
        <h2 id="curriculum-title">커리큘럼</h2>
        {item.curriculum.length > 0 ? (
          <ol className="curriculum" role="list">{item.curriculum.map((part, index) => (
            <li key={index}><span aria-hidden="true">{index + 1}</span>{part}</li>
          ))}</ol>
        ) : <p>커리큘럼이 등록되면 이곳에 표시됩니다.</p>}
      </section>

      <section className="course-section course-guide" id="application-guide" aria-labelledby="guide-title">
        <div>
          <h2 id="guide-title">신청 안내</h2>
          <p>신청할 때 연락 가능일을 선택해 주세요. 선택한 날 오전 10시(한국 시간)에 입력하신 이메일로 안내를 보내드려요.</p>
        </div>
        <Link className="button" href={applyUrl}>이 교육 신청하기</Link>
      </section>

      <section className="course-section panel" id="questions" aria-labelledby="questions-title">
        <h2 id="questions-title">자주 묻는 질문</h2>
        <div className="course-questions">
          <details>
            <summary>신청할 때 로그인이 필요한가요?</summary>
            <p>신청 화면에서 연락처와 연락 가능일을 입력하면 바로 접수할 수 있어요.</p>
          </details>
          <details>
            <summary>오늘 오전 10시가 지난 뒤에 신청하면 언제 안내받나요?</summary>
            <p>연락 가능일을 오늘로 선택했다면 다음 메일 발송 작업에서 처리돼요.</p>
          </details>
        </div>
      </section>
    </article>
  );
}
