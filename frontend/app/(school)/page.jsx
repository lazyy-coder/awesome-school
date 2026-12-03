import Image from 'next/image';
import { getCourses, getTenant } from '../../lib/education';
import CourseList from './courses/course-list';

export default async function SchoolHome() {
  const [school, courses] = await Promise.all([getTenant(), getCourses()]);
  const heroSchoolUrl = process.env.HERO_SCHOOL_URL || 'http://hero.localhost:8080';
  return (
    <div className="shell">
      <section className="hero" aria-labelledby="school-mission">
        <div className="hero-body">
          <div>
            <p className="eyebrow">{school.name} 소개</p>
            <h1 id="school-mission">교육, 그 이상의 가치까지 실현하는 파트너</h1>
            <p className="hero-intro">
              어썸스쿨은 2013년부터 학교·기업·공공기관과 함께 청소년 교육을 만들어 왔어요.
              청소년이 기술을 익히고, 진로를 탐색하고, 지역사회의 문제를 직접 풀어보는 수업을 전국에서 운영해요.
            </p>
            <div className="hero-links">
              <a href="#courses" className="button">교육 목록 보기</a>
              <a href="https://awesome-school.net/">공식 홈페이지 <span aria-hidden="true">↗</span></a>
            </div>
          </div>
          <Image className="hero-image" src="/awesome-classroom.jpg" width={4000} height={3000}
            sizes="(max-width: 740px) 100vw, (max-width: 1136px) 40vw, 440px" preload
            alt="어썸스쿨 수업에서 손을 들고 활동에 참여하는 학생들" />
          <dl className="school-reach">
            <div><dt>협력 파트너</dt><dd>150곳 이상</dd></div>
            <div><dt>누적 교육 참여자</dt><dd>35만 명</dd></div>
            <div><dt>전국 학교 네트워크</dt><dd>4,000곳 이상</dd></div>
          </dl>
        </div>
      </section>
      <div className="block school-options">
        <section id="courses" aria-labelledby="courses-title">
          <h2 id="courses-title">신청할 수 있는 교육</h2>
          <p className="lead">{school.home_intro}</p>
          <CourseList courses={courses} />
        </section>
        <section className="hero-school-card" aria-labelledby="hero-school-title">
          <h2 id="hero-school-title">히어로스쿨 찾아가는 교육</h2>
          <p>히어로코치가 학교를 방문해 학생들과 함께하는 체험 수업이에요.</p>
          <ul>
            <li><img src={new URL('/visit-assets/literacy.webp', heroSchoolUrl).href} width="44" height="44" loading="lazy" alt="" />AI 리터러시 히어로</li>
            <li><img src={new URL('/visit-assets/story.webp', heroSchoolUrl).href} width="44" height="44" loading="lazy" alt="" />AI 독서 히어로</li>
          </ul>
          <a className="button" href={new URL('/visit', heroSchoolUrl).href}>찾아가는 교육 전체 보기 <span aria-hidden="true">→</span></a>
        </section>
      </div>
    </div>
  );
}
