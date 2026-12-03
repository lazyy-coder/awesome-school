const tenants = {
  moa: {
    name: '모아 스튜디오',
    headline: '좋은 질문을 함께 만드는 곳',
    intro: '관찰하고, 만들고, 서로의 피드백으로 발전시키는 소규모 실습 교육입니다.',
    courses: [
      ['design-thinking', '디자인 씽킹 워크숍', '일상 속 문제를 발견하고 해결 아이디어를 만들어 실험합니다.', ['사용자 관찰과 문제 정의', '아이디어 스케치와 종이 모형 만들기', '팀별 테스트와 피드백']],
      ['interview', '사용자 인터뷰 입문', '열린 질문을 설계하고 인터뷰에서 발견한 내용을 정리합니다.', ['질문 설계', '짝을 이뤄 인터뷰 연습', '인터뷰 기록에서 발견한 점 정리']],
      ['prototype', '하루 만에 만드는 프로토타입', '아이디어를 손에 잡히는 형태로 만들고 개선점을 찾습니다.', ['시나리오 만들기', '종이 모형 제작', '간단한 사용자 테스트']]
    ],
    applications: [
      { id: 101, course: 'design-thinking', name: '김예시', email: 'moa-101@example.test', address: '서울시 예시로 10', date: '2026-12-04', status: '접수', mail: '발송 예정' },
      { id: 102, course: 'interview', name: '이예시', email: 'moa-102@example.test', address: '서울시 예시로 12', date: '2026-12-01', status: '확인중', mail: '발송 완료', sent: '2026-12-01 10:00' },
      { id: 103, course: 'design-thinking', name: '박예시', email: 'moa-103@example.test', address: '서울시 예시로 14', date: '2026-12-01', status: '완료', mail: '재시도 예정' }
    ]
  },
  ieum: {
    name: '이음 러닝랩',
    headline: '배움을 팀의 일로 연결합니다',
    intro: '협업에 필요한 도구를 익히고 우리 팀에서 써볼 방법을 함께 찾습니다.',
    courses: [
      ['design-thinking', '팀 문제 해결 워크숍', '팀이 반복해서 겪는 문제를 발견하고 해결책을 실험합니다.', ['팀의 문제 정리', '해결 아이디어 비교', '작은 실험 설계']],
      ['writing', '함께 쓰는 업무 문서', '여러 사람이 읽기 쉽고 수정하기 쉬운 문서를 작성합니다.', ['문서의 독자 정의', '구조와 문장 다듬기', '동료 검토']]
    ],
    applications: [
      { id: 201, course: 'design-thinking', name: '최예시', email: 'ieum-201@example.test', address: '부산시 예시로 20', date: '2026-12-05', status: '접수', mail: '발송 예정' }
    ]
  }
};
const statuses = ['접수', '확인중', '완료'];
const signedIn = new Set();
try {
  for (const key of Object.keys(tenants)) {
    if (sessionStorage.getItem('education-preview:' + key) === 'signed-in') signedIn.add(key);
  }
} catch {
  // The demo still works when the browser disables storage for local files.
}
const app = document.getElementById('app');
const tenantPicker = document.getElementById('tenant');
const tenantRoute = document.getElementById('tenant-route');

const courseTitle = (tenant, slug) => tenant.courses.find(([id]) => id === slug)?.[1] ?? '교육';
const navLink = (url, label, active) => `<a href="${url}"${active ? ' aria-current="page"' : ''}>${label}</a>`;
const buttonLink = (url, label, secondary = false) => `<a class="btn${secondary ? ' secondary' : ''}" href="${url}">${label}</a>`;
const workshopImage = '<img src="../workshop.jpg" width="1280" height="853" alt="팀이 종이와 메모지로 아이디어를 구체화하는 워크숍">';
const options = (entries) => entries.map(([value, label]) => `<option value="${value}">${label}</option>`).join('');

function courseCards(tenant, base) {
  return `<div class="cards">${tenant.courses.map(([slug, title, summary], index) => `
    <article class="course-card">
      ${index === 0 ? workshopImage : '<div class="graphic" aria-hidden="true"></div>'}
      <div class="course-copy"><h3><a href="${base}/courses/${slug}">${title}</a></h3><p>${summary}</p></div>
    </article>`).join('')}</div>`;
}

function showHome(tenant, base) {
  return `<section class="hero"><div class="shell">
    <div class="hero-copy"><h1>${tenant.headline}</h1><p>${tenant.intro}</p>${buttonLink(base + '/courses', '교육 찾아보기')}</div>
    ${workshopImage}
  </div></section>
  <section class="shell block"><h2>신청할 수 있는 교육</h2>${courseCards(tenant, base)}</section>`;
}

function showCourse(base, course) {
  const [slug, title, summary, curriculum] = course;
  return `<section class="shell block">
    <a class="crumb" href="${base}/courses">교육 목록</a>
    <h1>${title}</h1><p class="lead">${summary}</p>
    <div class="split course-detail">
      <div><h2>커리큘럼</h2><ol class="curriculum">${curriculum.map(item => `<li>${item}</li>`).join('')}</ol>
      ${buttonLink(base + '/courses/' + slug + '/apply', '이 교육 신청하기')}</div>
      <div>
        ${slug === 'design-thinking' ? workshopImage : '<div class="graphic" aria-hidden="true"></div>'}
        <aside class="panel"><h2>신청 안내</h2><p class="hint">신청서에서 연락 가능일을 선택해 주세요. 선택한 날 오전 10시(한국 시간)에 입력하신 이메일로 안내를 보내드립니다.</p></aside>
      </div>
    </div>
  </section>`;
}

function showApplication(base, course) {
  return `<section class="shell block split">
    <div><a class="crumb" href="${base}/courses/${course[0]}">${course[1]}</a><h1>교육 신청</h1>
      <p class="lead">입력한 이메일로 연락 가능일에 신청 안내를 보내드립니다.</p></div>
    <form id="application" class="panel">
      <div class="fields">
        <label>이름<input name="applicant" required maxlength="80" autocomplete="off"></label>
        <label>이메일<input name="email" type="email" required maxlength="254" autocomplete="off"></label>
        <label class="wide">주소<input name="address" required maxlength="255" autocomplete="off"></label>
        <label class="wide">연락 가능일<input name="contact_date" type="date" required></label>
      </div>
      <p class="hint">시안 체험에는 예시 정보를 입력해 주세요.</p>
      <div class="actions"><button class="btn" type="submit">신청 시연하기</button></div>
      <p class="feedback" role="status"></p>
    </form>
  </section>`;
}

function showLogin(tenant) {
  return `<section class="shell block"><div class="login panel">
    <h1>운영자 로그인</h1><p class="lead">${tenant.name} 신청 관리</p>
    <div class="fields">
      <label>아이디<input value="demo-staff" readonly></label>
      <label>비밀번호<input type="password" value="demo-only" readonly></label>
    </div>
    <p class="hint">시안 계정으로 현재 기관의 신청 목록을 체험합니다.</p>
    <div class="actions"><button class="btn" type="button" id="demo-login">시안 계정으로 로그인</button></div>
  </div></section>`;
}

function applicationTable(rows, tenant, base, exported = false) {
  if (!rows.length) return '<p class="hint">조건에 맞는 신청이 없습니다.</p>';
  return `<div class="table-wrap" role="region" aria-label="${exported ? '내보내기 미리보기 표' : '신청 목록 표'}" tabindex="0">
    <table><thead><tr><th scope="col">신청자</th><th scope="col">교육</th><th scope="col">연락 가능일</th><th scope="col">신청 상태</th><th scope="col">${exported ? '이메일' : '안내 메일'}</th></tr></thead>
    <tbody>${rows.map(record => `<tr>
      <td>${exported ? record.name : `<a href="${base}/admin/${record.id}">${record.name}</a>`}</td><td>${courseTitle(tenant, record.course)}</td>
      <td>${record.date}</td><td><span class="tag">${record.status}</span></td><td>${exported ? record.email : record.mail}</td>
    </tr>`).join('')}</tbody></table></div>`;
}

function showList(tenant, base) {
  return `<section class="shell block">
    <p class="hint">${tenant.name}</p><h1>신청 목록</h1>
    <div class="controls">
      <label>교육<select id="course-filter"><option value="">전체 교육</option>${options(tenant.courses)}</select></label>
      <label>상태<select id="status-filter"><option value="">전체 상태</option>${options(statuses.map(status => [status, status]))}</select></label>
      <button class="btn" id="export" type="button" aria-controls="export-result" aria-expanded="false">Google Sheets 내보내기</button>
    </div>
    <div id="applications"></div>
    <section class="panel" id="export-result" aria-labelledby="export-title" hidden>
      <h2 id="export-title">내보내기 미리보기</h2>
      <p class="hint">대상 스프레드시트 · ${tenant.name} 신청 목록</p>
      <div id="export-rows"></div>
      <p class="hint" id="export-feedback" role="status">이 시안에서는 현재 필터의 결과만 표시합니다.</p>
    </section>
  </section>`;
}

function showRecord(tenant, base, record) {
  return `<section class="shell block">
    <a class="crumb" href="${base}/admin">신청 목록</a><h1>신청 상세</h1><p class="lead">${courseTitle(tenant, record.course)} · ${tenant.name}</p>
    <div class="split">
      <section class="panel"><h2>신청 정보</h2><dl>
        <dt>신청자</dt><dd>${record.name}</dd><dt>이메일</dt><dd>${record.email}</dd><dt>주소</dt><dd>${record.address}</dd><dt>연락 가능일</dt><dd>${record.date}</dd>
      </dl></section>
      <section class="panel"><h2>운영 현황</h2><dl>
        <dt>안내 메일</dt><dd>${record.mail}</dd><dt>예약 시각</dt><dd>${record.date} 10:00 (KST)</dd><dt>발송 시각</dt><dd>${record.sent ?? '발송 기록 없음'}</dd>
      </dl><form id="record-status" class="fields">
        <label class="wide">신청 상태<select name="status">${options(statuses.map(status => [status, status]))}</select></label>
        <div class="actions wide"><button class="btn" type="submit">상태 저장</button></div>
        <p class="feedback wide" role="status"></p>
      </form></section>
    </div>
  </section>`;
}

function unavailable(base) {
  return `<section class="shell block"><h1>페이지를 찾을 수 없습니다</h1><p class="lead">현재 기관에서 이용할 수 있는 메뉴를 확인해 주세요.</p>${buttonLink(base, '기관 홈으로')}</section>`;
}

function bindInteractions(tenant, tenantKey, base, record) {
  const application = document.getElementById('application');
  if (application) {
    const parts = new Intl.DateTimeFormat('en', {
      timeZone: 'Asia/Seoul', year: 'numeric', month: '2-digit', day: '2-digit'
    }).formatToParts(new Date());
    const dateParts = Object.fromEntries(parts.map(({ type, value }) => [type, value]));
    application.elements.contact_date.min = `${dateParts.year}-${dateParts.month}-${dateParts.day}`;
    application.addEventListener('submit', event => {
      event.preventDefault();
      application.reset();
      application.querySelector('[role="status"]').textContent = '신청 완료 화면입니다. 입력값은 저장하거나 전송하지 않았습니다.';
    });
  }

  document.getElementById('demo-login')?.addEventListener('click', () => {
    signedIn.add(tenantKey);
    try {
      sessionStorage.setItem('education-preview:' + tenantKey, 'signed-in');
    } catch {
      // The current page keeps the demo sign-in in memory.
    }
    if (location.hash === base + '/admin') render();
    else location.hash = base + '/admin';
  });

  const table = document.getElementById('applications');
  if (table) {
    const course = document.getElementById('course-filter');
    const status = document.getElementById('status-filter');
    const exportButton = document.getElementById('export');
    const result = document.getElementById('export-result');
    const rows = () => tenant.applications.filter(item =>
      (!course.value || item.course === course.value) && (!status.value || item.status === status.value)
    );
    const updateList = () => {
      table.innerHTML = applicationTable(rows(), tenant, base);
      result.hidden = true;
      exportButton.setAttribute('aria-expanded', 'false');
    };
    course.addEventListener('change', updateList);
    status.addEventListener('change', updateList);
    exportButton.addEventListener('click', () => {
      const filtered = rows();
      document.getElementById('export-rows').innerHTML = applicationTable(filtered, tenant, base, true);
      result.hidden = false;
      exportButton.setAttribute('aria-expanded', 'true');
      document.getElementById('export-feedback').textContent = `선택한 조건에 해당하는 신청 ${filtered.length}건의 미리보기입니다. 외부로 전송하지 않았습니다.`;
    });
    updateList();
  }

  const edit = document.getElementById('record-status');
  if (edit) {
    edit.elements.status.value = record.status;
    edit.addEventListener('submit', event => {
      event.preventDefault();
      record.status = edit.elements.status.value;
      edit.querySelector('[role="status"]').textContent = '시안에서 신청 상태를 변경했습니다.';
    });
  }
}

function render() {
  const [incomingTenant, page, slug, action] = location.hash.slice(2).split('/');
  const tenantKey = incomingTenant || 'moa';
  if (!Object.hasOwn(tenants, tenantKey)) {
    tenantPicker.value = '';
    tenantRoute.textContent = '';
    app.innerHTML = '<main class="shell block"><h1>기관을 찾을 수 없습니다</h1><p class="lead">상단에서 기관을 선택해 주세요.</p></main>';
    return;
  }

  const tenant = tenants[tenantKey];
  const base = '#/' + tenantKey;
  tenantPicker.value = tenantKey;
  tenantRoute.textContent = '/' + tenantKey;
  document.querySelectorAll('[data-concept]').forEach(link => {
    link.href = link.dataset.concept + '.html' + (location.hash || base);
    if (link.dataset.concept === document.body.dataset.theme) link.setAttribute('aria-current', 'page');
  });

  const course = tenant.courses.find(([courseSlug]) => courseSlug === slug);
  const record = tenant.applications.find(item => String(item.id) === slug);
  let screen = unavailable(base);
  if (!page) screen = showHome(tenant, base);
  if (page === 'courses') {
    if (!slug) screen = `<section class="shell block"><h1>교육 목록</h1>${courseCards(tenant, base)}</section>`;
    else if (course) screen = action === 'apply' ? showApplication(base, course) : showCourse(base, course);
  }
  if (page === 'login') screen = showLogin(tenant);
  if (page === 'admin') {
    if (!signedIn.has(tenantKey)) screen = showLogin(tenant);
    else if (!slug) screen = showList(tenant, base);
    else if (record) screen = showRecord(tenant, base, record);
  }

  const operatorUrl = base + (signedIn.has(tenantKey) ? '/admin' : '/login');
  app.innerHTML = `<header class="site-header"><div class="shell">
    <a class="brand" href="${base}">${tenant.name}</a>
    <nav aria-label="메인 메뉴">
      ${navLink(base, '홈', !page)}${navLink(base + '/courses', '교육 목록', page === 'courses')}
      ${navLink(operatorUrl, signedIn.has(tenantKey) ? '신청 관리' : '운영자 로그인', page === 'admin' || page === 'login')}
    </nav>
  </div></header><main id="main">${screen}</main>
  <footer class="site-footer"><div class="shell"><strong>${tenant.name}</strong><span>가상 교육기관 · 화면 시안</span></div></footer>`;
  bindInteractions(tenant, tenantKey, base, record);
}

tenantPicker.addEventListener('change', () => { location.hash = '#/' + tenantPicker.value; });
window.addEventListener('hashchange', () => {
  render();
  const heading = app.querySelector('h1');
  heading.tabIndex = -1;
  heading.focus({ preventScroll: true });
  window.scrollTo(0, 0);
});
render();
