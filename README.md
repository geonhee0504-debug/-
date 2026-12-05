# 정건희 Personal Archive & Portfolio

GitHub Pages 기반 개인 포트폴리오 웹사이트, 개인 경험 아카이브, AI 활용 데이터 허브 및 로컬 기록 관리 프로그램.

- 배포 주소: https://geonhee0504-debug.github.io/-/
- 저장소: https://github.com/geonhee0504-debug/-.git

## 구조

- `content/`: 공개 프로필(`profile.json`), 카테고리(`categories.json`), 사이트 설정(`site.config.json`), 공개 경험(`experiences/*.md`)
- `public/media/`: 공개 승인된 사진 복사본
- `private/`: 비공개·초안 기록, 로컬 사진 경로 매핑, ZIP 백업 (`.gitignore` 제외)
- `src/`: Astro 정적 웹사이트 (디자인 토큰 `src/styles/tokens.css`, GSAP 모션 `src/animations/motion.ts`, 페이지 `src/pages/`)
- `scripts/generate-ai-data.mjs`: 공개 데이터에서 `llms.txt`, `profile.json`, `experiences.json`, `archive.md`, `public/data/search.json` 자동 생성
- `manager/`: 로컬 기록 관리 프로그램 (`관리프로그램_실행.bat` 더블클릭 실행)

## 주요 명령

```powershell
# 의존성 설치
npm install

# AI 데이터 생성
npm run generate:data

# 로컬 개발 서버 미리보기
npm run dev

# 정적 웹사이트 빌드
npm run build
```

## 기록 관리 프로그램 실행

저장소 폴더의 `관리프로그램_실행.bat` 실행 시 브라우저에서 로컬 관리 화면(`http://127.0.0.1:4876/`) 자동 실행.

## AI 및 유지보수 문서

- [AGENTS.md](./AGENTS.md): AI 에이전트 작업 규칙
- [GEMINI.md](./GEMINI.md): Gemini 컨텍스트 가이드
- [DESIGN.md](./DESIGN.md): 디자인 시스템 및 교체 규칙
- [DATA_SCHEMA.md](./DATA_SCHEMA.md): 데이터 형식 및 공개 범위 보안 규칙
- [llms.txt](./llms.txt): 전체 공개 아카이브 AI 인덱스
