// Run against local Compose after migrate and seed_demo.
import assert from 'node:assert/strict';
import http from 'node:http';
import test from 'node:test';

const port = Number(process.env.WEB_PORT || 8080);
const awesome = process.env.AWESOME_DOMAIN || 'awesome.localhost';
const hero = process.env.HERO_DOMAIN || 'hero.localhost';

async function get(host, path) {
  const response = await new Promise((resolve, reject) => {
    http.get({ hostname: '127.0.0.1', port, path, headers: { Host: `${host}:${port}` } }, resolve)
      .on('error', reject);
  });
  let body = '';
  for await (const chunk of response.setEncoding('utf8')) body += chunk;
  return { status: response.statusCode, location: response.headers.location, body };
}

test('each domain keeps its public pages and backend scope', async () => {
  const home = await get(awesome, '/');
  assert.equal(home.status, 200);
  assert.match(home.body, /href="\/courses\/moa"/);
  assert.equal((await get(awesome, '/courses/moa/apply')).status, 200);

  const redirect = await get(hero, '/');
  assert.equal(redirect.status, 307);
  assert.equal(redirect.location, '/visit');
  const visit = await get(hero, '/visit');
  assert.equal(visit.status, 200);
  assert.match(visit.body, /찾아가는 교육/);

  for (const [host, slug] of [[awesome, 'awesome'], [hero, 'hero']]) {
    const tenants = await get(host, '/api/tenants/');
    assert.deepEqual(JSON.parse(tenants.body).map(tenant => tenant.slug), [slug]);
    assert.match((await get(host, '/admin/')).location, /\/admin\/login\//);
    for (const path of ['/awesome/courses/moa', '/hero/visit']) {
      assert.equal((await get(host, path)).status, 404, `${host}${path}`);
    }
  }
  assert.equal((await get(hero, '/courses/moa/apply')).status, 404);
  assert.equal((await get(awesome, '/visit')).status, 404);
});
