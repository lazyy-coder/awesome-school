import './globals.css';

export const metadata = {
  title: { default: '어썸스쿨', template: '%s · 어썸스쿨' },
  description: '어썸스쿨의 교육을 살펴보고 신청하세요.',
};

export default function RootLayout({ children }) {
  return <html lang="ko"><body>{children}</body></html>;
}
