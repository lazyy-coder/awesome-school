import { NextResponse } from 'next/server';

export function proxy(request) {
  const host = request.headers.get('host')?.split(':')[0].toLowerCase().replace(/\.$/, '');
  const awesome = (process.env.AWESOME_DOMAIN || 'awesome.localhost').toLowerCase();
  const hero = (process.env.HERO_DOMAIN || 'hero.localhost').toLowerCase();
  const url = request.nextUrl.clone();

  if (host === awesome) {
    url.pathname = '/awesome' + url.pathname;
  } else if (host === hero) {
    url.pathname = '/hero' + url.pathname;
  } else {
    return new Response(null, { status: 404 });
  }
  return NextResponse.rewrite(url);
}

// Public files keep the same URLs on both domains.
export const config = {
  matcher: ['/((?!_next/|visit-assets/|awesome-classroom\\.jpg$|workshop\\.jpg$).*)'],
};
