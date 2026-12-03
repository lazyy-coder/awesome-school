import { createApplication } from '../../../../../../lib/education';

export async function POST(request, { params }) {
  if (request.headers.get('content-type')?.split(';')[0] !== 'application/json') {
    return Response.json({ detail: '지원하지 않는 요청 형식입니다.' }, { status: 415 });
  }
  const origin = request.headers.get('origin');
  if (origin && origin !== new URL(request.url).origin && request.headers.get('sec-fetch-site') !== 'same-origin') {
    return Response.json({ detail: '다른 사이트에서 전송할 수 없습니다.' }, { status: 403 });
  }

  let fields;
  try {
    fields = await request.json();
  } catch {
    return Response.json({ detail: '입력 데이터를 확인해 주세요.' }, { status: 400 });
  }

  const { course } = await params;
  try {
    const response = await createApplication(course, fields, request.headers.get('Idempotency-Key'));
    if (response.ok || [400, 404].includes(response.status)) {
      return Response.json(await response.json(), { status: response.status });
    }
  } catch {
    // Use the same response for upstream failures and timeouts.
  }
  return Response.json({ detail: '지금은 신청을 처리할 수 없습니다. 잠시 후 다시 시도해 주세요.' }, { status: 502 });
}
