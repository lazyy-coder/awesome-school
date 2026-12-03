import Link from 'next/link';
import { getCourse } from '../../../../../lib/education';
import { todayInSeoul } from '../../../../../lib/seoul-date';
import { CourseImage } from '../../course-list';
import ApplicationForm from './application-form';

export const metadata = { title: '교육 신청' };

export default async function ApplyPage({ params }) {
  const { course } = await params;
  const item = await getCourse(course);
  const base = `/courses/${course}`;
  return (
    <section className="shell block apply-layout">
      <Link className="back" href={base}><span aria-hidden="true">‹</span> 교육 상세</Link>
      <div className="apply-columns">
        <header>
          <h1>교육 신청</h1>
          <article className="application-course">
            <CourseImage course={item} className="apply-image" decorative />
            <div>
              <h2>{item.title}</h2>
              <p>{item.summary}</p>
            </div>
          </article>
        </header>
        <ApplicationForm endpoint={`${base}/apply/submit`} minDate={todayInSeoul()} coursesUrl="/courses" />
      </div>
    </section>
  );
}
