export const metadata = { title: '찾아가는 교육' };

const programs = {
  literacy: ['AI 리터러시 히어로', '디지털 시민에게 필요한 AI 활용법을 배워요.'],
  story: ['AI 독서 히어로', '책에서 발견한 질문을 AI와 함께 탐구해요.'],
  analytics: ['데이터분석 히어로', '공공 데이터를 읽고 AI로 시각화해요.'],
  topic: ['주제탐구 히어로', '관심 있는 진로에서 탐구 주제를 찾아요.'],
  startup: ['스타트업 히어로', '아이디어를 창업 프로젝트로 발전시켜요.'],
  vibe: ['바이브코딩 히어로', '해결하고 싶은 문제를 골라 웹서비스를 만들어요.'],
  prompt: ['프롬프트 히어로', '학교생활기록부 상담을 돕는 챗봇을 만들어요.'],
  smartchat: ['스마트챗 히어로', '생성형 AI를 활용해 미션을 수행해요.'],
  digitalworld: ['디지털월드 히어로', '일상에서 접하는 정보의 사실 여부를 확인해요.'],
  ai: ['인공지능 히어로', '체험 활동으로 인공지능을 처음 만나요.'],
  strategy: ['히어로 전략 사령부 (고교학점제 캠프)', '고교학점제에서 진로에 맞는 과목을 설계해요.'],
  selflead: ['자기주도 히어로 (자기주도학습 캠프)', '자신의 목표에 맞춰 공부 계획과 습관을 만들어요.'],
  value: ['가치투자 히어로 (경제/금융 교육)', '나의 가치관을 기준으로 기업을 고르고 모의 투자해요.'],
  trend: ['트렌드 히어로', '사회와 직업의 변화가 내 삶에 미칠 영향을 살펴봐요.'],
  entrepreneur: ['기업가정신 히어로', '팀 프로젝트를 통해 새로운 가치를 만드는 과정을 경험해요.'],
  career: ['진로 히어로', '내가 좋아하고 원하는 것에서 진로의 실마리를 찾아요.'],
  emotion: ['감정탐험 히어로 (사회정서교육)', '초등학생이 자신과 친구의 감정을 읽는 연습을 해요.'],
  relationship: ['관계 히어로 (사회정서교육)', '중학생이 친구와의 관계를 돌아보고 소통을 연습해요.'],
};

const categories = [
  { id: 'new', name: '신규', items: ['literacy', 'story', 'analytics', 'topic', 'startup', 'vibe'] },
  { id: 'tech-ai', name: '디지털·AI', items: ['literacy', 'analytics', 'topic', 'vibe', 'prompt', 'smartchat', 'digitalworld', 'ai'] },
  { id: 'career-econ', name: '진로·경제', items: ['startup', 'strategy', 'selflead', 'value', 'trend', 'entrepreneur', 'career'] },
  { id: 'sel-character', name: '사회정서·인성', items: ['emotion', 'relationship'] },
  { id: 'reading', name: '독서', items: ['story'] },
];

export default function VisitPage() {
  return <div className="visit">
    <section className="visit-intro" aria-labelledby="visit-title">
      <div>
        <h1 id="visit-title">찾아가는 교육</h1>
        <p>히어로코치가 학교로 찾아가 학생들과 함께하는 대면 수업이에요. 학생들은 관심 있는 주제를 고르고, 직접 실습하며 해결 방법을 찾아가요.</p>
        <p>이 페이지는 <a href="https://hero-school.net/visit/">히어로스쿨 공식 홈페이지의 ‘찾아가는 교육’</a>을 참고해 만들었어요.</p>
      </div>
      <img src="/visit-assets/literacy.webp" width="220" height="220" alt="" />
    </section>
    <nav className="visit-nav" aria-label="프로그램 분류">
      {categories.map(({ id, name }) => <a key={id} href={'#' + id}>{name}</a>)}
    </nav>
    {categories.map(({ id, name, items }) => (
      <section className="program-group" key={id} id={id} aria-labelledby={id + '-title'}>
        <h2 id={id + '-title'}>{name} 프로그램</h2>
        <ul>
          {items.map(slug => {
            const [title, description] = programs[slug];
            return <li key={slug}>
              <a href={'https://hero-school.net/visit/' + slug + '/'}>
                <img src={'/visit-assets/' + slug + '.webp'} width="88" height="88" loading="lazy" alt="" />
                <h3>{title}</h3>
                <p>{description}</p>
              </a>
            </li>;
          })}
        </ul>
      </section>
    ))}
  </div>;
}
