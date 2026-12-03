import { cache } from 'react';
import { notFound } from 'next/navigation';

const root = (process.env.DJANGO_API_URL ?? 'http://127.0.0.1:8000/api').replace(/\/$/, '');
const coursePath = (course) => 'tenants/awesome/courses/' + encodeURIComponent(course);

export function djangoRequest(path, options = {}) {
  return fetch(`${root}/${path}/`, {
    ...options,
    cache: 'no-store',
    signal: AbortSignal.timeout(8000),
  });
}

async function read(path) {
  const response = await djangoRequest(path);
  if (response.status === 404) notFound();
  if (!response.ok) throw new Error('Education API request failed.');
  return response.json();
}

export const getTenant = cache(() => read('tenants/awesome'));
export const getCourses = cache(() => read('tenants/awesome/courses'));
export const getCourse = cache((course) => read(coursePath(course)));
export const createApplication = (course, fields, submissionKey) => djangoRequest(coursePath(course) + '/applications', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json', ...(submissionKey && { 'Idempotency-Key': submissionKey }) },
  body: JSON.stringify(fields),
});
