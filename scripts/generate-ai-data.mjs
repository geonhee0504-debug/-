import fs from 'node:fs';
import path from 'node:path';
import matter from 'gray-matter';

const ROOT = process.cwd();
const CONTENT_DIR = path.join(ROOT, 'content');
const EXP_DIR = path.join(CONTENT_DIR, 'experiences');
const PUBLIC_DIR = path.join(ROOT, 'public');
const PUBLIC_DATA_DIR = path.join(PUBLIC_DIR, 'data');

function ensureDir(dir) {
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
  }
}

function readJson(filePath, fallback) {
  if (!fs.existsSync(filePath)) return fallback;
  return JSON.parse(fs.readFileSync(filePath, 'utf-8'));
}

function sanitizeImage(img) {
  if (!img || typeof img !== 'object') return null;
  if (!img.src) return null;
  return {
    src: String(img.src),
    alt: String(img.alt || ''),
    caption: String(img.caption || ''),
  };
}

function sanitizeExperience(data, body, filename) {
  const id = String(data.id || path.basename(filename, '.md')).trim();
  const visibility = String(data.visibility || 'public').trim().toLowerCase();
  if (visibility !== 'public') return null;

  const images = Array.isArray(data.images)
    ? data.images.map(sanitizeImage).filter(Boolean)
    : [];

  const links = Array.isArray(data.links)
    ? data.links
        .filter((l) => l && l.url)
        .map((l) => ({ label: String(l.label || l.url), url: String(l.url) }))
    : [];

  return {
    id,
    title: String(data.title || id).trim(),
    category: String(data.category || 'etc').trim(),
    subcategory: String(data.subcategory || '').trim(),
    date: String(data.date || '').trim(),
    endDate: String(data.endDate || '').trim(),
    organization: String(data.organization || '').trim(),
    role: String(data.role || '').trim(),
    result: String(data.result || '').trim(),
    summary: String(data.summary || '').trim(),
    tags: Array.isArray(data.tags) ? data.tags.map((t) => String(t).trim()).filter(Boolean) : [],
    featured: Boolean(data.featured),
    visibility: 'public',
    coverImage: String(data.coverImage || '').trim(),
    images,
    links,
    metrics: Array.isArray(data.metrics) ? data.metrics.map((m) => String(m).trim()).filter(Boolean) : [],
    location: data.location && typeof data.location === 'object' ? data.location : null,
    book: data.book && typeof data.book === 'object' ? data.book : null,
    sourcePath: `content/experiences/${filename}`,
    body: body.trim(),
  };
}

function sortExperiences(items) {
  return [...items].sort((a, b) => {
    const da = a.date || '0000';
    const db = b.date || '0000';
    if (da !== db) return db.localeCompare(da);
    if (a.featured !== b.featured) return a.featured ? -1 : 1;
    return a.title.localeCompare(b.title, 'ko');
  });
}

function buildArchiveMarkdown(profile, categories, experiences) {
  const catMap = new Map(categories.map((c) => [c.id, c.label]));
  const lines = [];

  lines.push(`# ${profile.name} 개인 경험 아카이브`);
  lines.push('');
  lines.push('> 본 문서는 공개(`visibility: public`) 승인된 기록만 자동 집계한 AI·사람 공용 아카이브.');
  lines.push('> AI 활용 시 모든 서술은 아래 기록과 `sourcePath`, `id`에 근거하며, 기록에 없는 사실·수치·역할 생성 금지.');
  lines.push('');
  lines.push('## 프로필');
  lines.push(`- 이름: ${profile.name}${profile.nameEn ? ` (${profile.nameEn})` : ''}`);
  if (profile.headline) lines.push(`- 소속: ${profile.headline}`);
  if (Array.isArray(profile.education) && profile.education.length) {
    for (const edu of profile.education) {
      lines.push(`- 학위: ${edu.school} ${edu.major} (${edu.status})${edu.period ? ` | ${edu.period}` : ''}`);
    }
  }
  if (Array.isArray(profile.scholarships) && profile.scholarships.length) {
    lines.push(`- 장학: ${profile.scholarships.join(', ')}`);
  }
  if (profile.awardsSummary) {
    lines.push(`- 수상경력: 교내 ${profile.awardsSummary.internal}건, 교외 ${profile.awardsSummary.external}건`);
  }
  lines.push(`- 인턴경험: ${profile.internships || '해당 없음'}`);
  lines.push(`- 해외경험: ${profile.overseas || '해당 없음'}`);
  if (typeof profile.volunteerHours === 'number') {
    lines.push(`- 봉사시간: ${profile.volunteerHours}시간`);
  }
  if (Array.isArray(profile.campusActivities) && profile.campusActivities.length) {
    lines.push(`- 교내활동: ${profile.campusActivities.join(', ')}`);
  }
  if (profile.contact?.github) lines.push(`- GitHub: ${profile.contact.github}`);
  if (profile.contact?.website) lines.push(`- 웹사이트: ${profile.contact.website}`);
  lines.push('');
  lines.push(`## 전체 공개 기록 (${experiences.length}건)`);
  lines.push('');

  for (const exp of experiences) {
    const catLabel = catMap.get(exp.category) || exp.category;
    lines.push(`### ${exp.title}`);
    lines.push(`- ID: \`${exp.id}\``);
    lines.push(`- 파일 경로: \`${exp.sourcePath}\``);
    lines.push(`- 카테고리: ${catLabel}${exp.subcategory ? ` / ${exp.subcategory}` : ''}`);
    lines.push(`- 기간: ${exp.date ? `${exp.date}${exp.endDate ? ` ~ ${exp.endDate}` : ''}` : '시기 미입력'}`);
    if (exp.organization) lines.push(`- 기관: ${exp.organization}`);
    if (exp.role) lines.push(`- 역할: ${exp.role}`);
    if (exp.result) lines.push(`- 결과: ${exp.result}`);
    if (exp.summary) lines.push(`- 요약: ${exp.summary}`);
    if (exp.tags.length) lines.push(`- 태그: ${exp.tags.join(', ')}`);
    if (exp.metrics.length) lines.push(`- 지표: ${exp.metrics.join(', ')}`);
    if (exp.book) {
      lines.push(`- 도서 정보: ${exp.book.author || ''}${exp.book.publisher ? ` / ${exp.book.publisher}` : ''}${exp.book.status ? ` (${exp.book.status})` : ''}`);
    }
    if (exp.location) {
      lines.push(`- 위치: ${exp.location.name}${exp.location.region ? ` (${exp.location.region})` : ''}`);
    }
    if (exp.links.length) {
      lines.push(`- 링크: ${exp.links.map((l) => `[${l.label}](${l.url})`).join(', ')}`);
    }
    if (exp.body) {
      lines.push('');
      lines.push(exp.body);
    }
    lines.push('');
    lines.push('---');
    lines.push('');
  }

  return lines.join('\n');
}

function buildLlmsTxt(siteConfig, profile, categories, experiences) {
  const baseUrl = `${siteConfig.siteUrl.replace(/\/$/, '')}${siteConfig.basePath.replace(/\/$/, '')}`;
  const catMap = new Map(categories.map((c) => [c.id, c.label]));
  const lines = [
    `# ${profile.name} 개인 아카이브 & 포트폴리오`,
    '',
    `> ${profile.headline} | ${profile.summary}`,
    '',
    '## AI 활용 핵심 규칙',
    '- 이 저장소의 공개 데이터(`profile.json`, `experiences.json`, `archive.md`, `content/experiences/*.md`)만 사실 근거로 사용.',
    '- 기록에 없는 성과, 수치, 기간, 역할, 프로젝트 내용을 임의로 생성 금지.',
    '- 자기소개서·면접·포트폴리오 작성 시 각 내용의 근거 `id`와 `sourcePath` 명시.',
    '- 비공개(`private/`) 데이터는 저장소와 배포 결과에 포함되지 않음.',
    '',
    '## 핵심 데이터 파일',
    `- 전체 통합 Markdown: ${baseUrl}/data/archive.md (저장소 루트: archive.md)`,
    `- 전체 구조화 JSON: ${baseUrl}/data/experiences.json (저장소 루트: experiences.json)`,
    `- 프로필 JSON: ${baseUrl}/data/profile.json (저장소 루트: profile.json)`,
    `- 검색 인덱스 JSON: ${baseUrl}/data/search.json`,
    `- 데이터 스키마: DATA_SCHEMA.md`,
    `- 디자인 규칙: DESIGN.md`,
    `- 에이전트 지침: AGENTS.md`,
    '',
    '## 카테고리 목록',
    ...categories.map((c) => `- ${c.label} (\`${c.id}\`): ${baseUrl}${c.route} — ${c.description}`),
    '',
    `## 공개 경험 인덱스 (${experiences.length}건)`,
    ...experiences.map(
      (e) =>
        `- [${e.id}] ${e.title} | ${catMap.get(e.category) || e.category}${e.subcategory ? `/${e.subcategory}` : ''} | ${e.date || '시기 미입력'} | ${e.sourcePath}`
    ),
    '',
  ];
  return lines.join('\n');
}

function main() {
  ensureDir(PUBLIC_DIR);
  ensureDir(PUBLIC_DATA_DIR);

  const siteConfig = readJson(path.join(CONTENT_DIR, 'site.config.json'), {
    siteUrl: 'https://geonhee0504-debug.github.io',
    basePath: '/-',
  });
  const profile = readJson(path.join(CONTENT_DIR, 'profile.json'), {});
  const categories = readJson(path.join(CONTENT_DIR, 'categories.json'), []);

  const files = fs.existsSync(EXP_DIR)
    ? fs.readdirSync(EXP_DIR).filter((f) => f.endsWith('.md')).sort()
    : [];

  const experiences = [];
  for (const file of files) {
    const raw = fs.readFileSync(path.join(EXP_DIR, file), 'utf-8');
    const parsed = matter(raw);
    const sanitized = sanitizeExperience(parsed.data, parsed.content, file);
    if (sanitized) experiences.push(sanitized);
  }

  const sorted = sortExperiences(experiences);
  const generatedAt = new Date().toISOString();

  const experiencesPayload = {
    schemaVersion: '1.0.0',
    generatedAt,
    count: sorted.length,
    categories,
    items: sorted,
  };

  const searchPayload = sorted.map((e) => ({
    id: e.id,
    title: e.title,
    category: e.category,
    subcategory: e.subcategory,
    date: e.date,
    organization: e.organization,
    role: e.role,
    result: e.result,
    summary: e.summary,
    tags: e.tags,
    featured: e.featured,
    sourcePath: e.sourcePath,
    excerpt: e.body.replace(/[#>*`_\-\[\]()]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 240),
  }));

  const archiveMd = buildArchiveMarkdown(profile, categories, sorted);
  const llmsTxt = buildLlmsTxt(siteConfig, profile, categories, sorted);

  // Write to public/ (served on GitHub Pages)
  fs.writeFileSync(path.join(PUBLIC_DATA_DIR, 'profile.json'), JSON.stringify(profile, null, 2) + '\n', 'utf-8');
  fs.writeFileSync(path.join(PUBLIC_DATA_DIR, 'experiences.json'), JSON.stringify(experiencesPayload, null, 2) + '\n', 'utf-8');
  fs.writeFileSync(path.join(PUBLIC_DATA_DIR, 'search.json'), JSON.stringify(searchPayload, null, 2) + '\n', 'utf-8');
  fs.writeFileSync(path.join(PUBLIC_DATA_DIR, 'archive.md'), archiveMd, 'utf-8');
  fs.writeFileSync(path.join(PUBLIC_DIR, 'llms.txt'), llmsTxt, 'utf-8');

  // Mirror to repository root (for direct GitHub raw / AI repository reading)
  fs.writeFileSync(path.join(ROOT, 'profile.json'), JSON.stringify(profile, null, 2) + '\n', 'utf-8');
  fs.writeFileSync(path.join(ROOT, 'experiences.json'), JSON.stringify(experiencesPayload, null, 2) + '\n', 'utf-8');
  fs.writeFileSync(path.join(ROOT, 'archive.md'), archiveMd, 'utf-8');
  fs.writeFileSync(path.join(ROOT, 'llms.txt'), llmsTxt, 'utf-8');

  console.log(`[generate-ai-data] Generated outputs for ${sorted.length} public records.`);
}

main();
