# AGENTS.md — AI 에이전트 작업 지침

## 1. 프로젝트 개요

- 소유자: 정건희 (동국대학교 WISE캠퍼스 컴퓨터공학과)
- 목적: GitHub Pages 기반 정적 개인 포트폴리오 웹사이트 + 장기 확장 가능한 개인 경험 아카이브 + AI 활용 데이터 허브
- 저장소: `https://github.com/geonhee0504-debug/-.git`
- 배포 주소: `https://geonhee0504-debug.github.io/-/`

## 2. 필수 선행 독해 파일

작업 전 다음 문서를 먼저 확인:
1. `DATA_SCHEMA.md` — 데이터 형식, 공개 범위 경계, 자동 생성 파일 구조
2. `DESIGN.md` — 디자인 토큰, 페이지별 레이아웃 규칙, GSAP 애니메이션 규칙, 문구 규칙
3. `llms.txt` — 전체 공개 아카이브 요약 및 조회 경로

## 3. 절대 준수 규칙

### 사실 기반 응답 (자기소개서·면접·포트폴리오 활용 시)
- `content/profile.json`, `content/experiences/*.md`, `experiences.json`, `archive.md`에 기록된 사실만 사용.
- 기록에 없는 성과, 수치, 날짜, 역할, 프로젝트 내용을 임의로 생성 금지.
- 모든 경험 인용 시 반드시 근거 `id`와 `sourcePath` (예: `exp-2026-iap-award`, `content/experiences/exp-2026-iap-award.md`) 명시.
- 정보 부족 시 추정하지 말고 필요한 추가 정보 목록 요청.

### 문구 및 스타일
- 사족 배제, 자체 신조어 생성 금지.
- 문장형('~했습니다') 대신 명사형·단어 종결 우선('요약', '~수상', '~참가', '~수료').

### 공개 범위 보호
- `private/` 디렉터리는 `.gitignore` 대상. 절대 공개 저장소에 커밋 금지.
- `visibility !== "public"` 레코드는 정적 빌드 결과(`dist/`) 및 AI 공개 데이터(`experiences.json`, `archive.md`, `llms.txt`)에 포함 금지.

## 4. 자주 수행하는 유지보수 작업 경로

- **경험 추가·수정**: `content/experiences/<id>.md` 편집 후 `npm run generate:data` 및 `npm run build`
- **프로필 변경**: `content/profile.json` 편집
- **새 카테고리 추가**: `content/categories.json`에 항목 추가 (자동으로 `/category/<id>/` 정적 페이지 및 아카이브 필터 생성)
- **갤러리 사진 배치**: 공개 사진을 `public/media/gallery/`에 저장 후 `content/gallery.json`의 해당 슬롯 `src`에 `/media/gallery/<파일명>` 입력 (템플릿 9종: `cover`, `index-strip`, `section-divider`, `split-feature`, `three-grid`, `asymmetric-pair`, `vertical-meta`, `collage-sheet`, `panoramic`)
- **전체 디자인 교체**: `src/styles/tokens.css`, `src/layouts/`, `src/components/` 수정 (`content/` 무변경)
- **애니메이션 변경**: `src/animations/motion.ts` 수정
- **로컬 관리 프로그램**: `manager/server.py` 및 `manager/index.html` (`관리프로그램_실행.bat`)
