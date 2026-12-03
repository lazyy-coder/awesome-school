import Link from 'next/link';

export function CourseImage({ course, className, decorative = false }) {
  if (course.image_url) {
    return <img className={className} src={course.image_url} alt={decorative ? "" : `${course.title} 대표 이미지`} />;
  }
  return <div className={`pattern ${className ?? ''}`} aria-hidden="true" />;
}

export default function CourseList({ courses }) {
  if (!courses.length) return <p className="lead">현재 등록된 교육이 없습니다.</p>;
  return (
    <ul className="course-list">
      {courses.map((course) => (
        <li key={course.slug}>
          <Link className="course-row" href={`/courses/${course.slug}`} aria-label={course.title}>
            <CourseImage className="thumb" course={course} decorative />
            <div>
              <h3>{course.title}</h3>
              <p>{course.summary}</p>
            </div>
          </Link>
        </li>
      ))}
    </ul>
  );
}
