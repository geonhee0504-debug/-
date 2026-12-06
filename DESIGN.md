# DESIGN.md — 디자인 시스템 규칙

## 1. 디자인 방향

- 선택 시안: **시안 C — 다크 인터랙티브 아카이브 스튜디오**
- 기본 테마: 다크 모드 (`data-theme="dark"`), 라이트 모드 전환 지원 (`data-theme="light"`)
- 레퍼런스: Framer Marketplace, Land-book, Aceternity UI, Magic UI, Apple 제품 정보 위계
- 핵심 원칙:
  - 다크 스튜디오 기반의 고대비 타이포그래피와 1px 정밀 경계선
  - 콘텐츠 유형별 레이아웃 차별화 (동일 카드 그리드 반복 금지)
  - 과도한 장식 배제, 명사형 간결한 UI 문구 사용
  - 모든 디자인 토큰을 `src/styles/tokens.css`에 격리하여 디자인 전면 교체 시 `content/` 무변경 유지

## 2. 색상 토큰 (`src/styles/tokens.css`)

### 다크 모드 (기본)
| 토큰 | 값 | 용도 |
|---|---|---|
| `--bg-base` | `#0A0C10` | 페이지 기본 배경 |
| `--bg-surface` | `#11151D` | 카드, 패널 배경 |
| `--bg-elevated` | `#171C26` | 호버, 모달, 드로어 배경 |
| `--text-primary` | `#F0F3F7` | 제목, 핵심 텍스트 |
| `--text-secondary` | `#94A0B4` | 본문, 설명 |
| `--text-muted` | `#647084` | 날짜, 보조 메타 정보 |
| `--border-subtle` | `#202736` | 기본 1px 경계선 |
| `--border-strong` | `#323C50` | 강조 경계선, 포커스 링 보조 |
| `--accent` | `#3B82F6` | 주요 인터랙션, 활성 탭, 링크 |
| `--accent-soft` | `rgba(59, 130, 246, 0.14)` | 활성 배지, 선택 영역 배경 |
| `--status-active` | `#10B981` | 공개 상태, 복사 완료, 누적 지표 |

### 라이트 모드
| 토큰 | 값 | 용도 |
|---|---|---|
| `--bg-base` | `#F7F8FA` | 페이지 기본 배경 |
| `--bg-surface` | `#FFFFFF` | 카드, 패널 배경 |
| `--bg-elevated` | `#EEF1F6` | 호버, 모달 배경 |
| `--text-primary` | `#0F172A` | 제목, 핵심 텍스트 |
| `--text-secondary` | `#475569` | 본문, 설명 |
| `--text-muted` | `#64748B` | 날짜, 보조 메타 정보 |
| `--border-subtle` | `#E2E8F0` | 기본 1px 경계선 |
| `--border-strong` | `#CBD5E1` | 강조 경계선 |
| `--accent` | `#2563EB` | 주요 인터랙션, 활성 탭 |
| `--accent-soft` | `rgba(37, 99, 235, 0.10)` | 활성 배지 배경 |
| `--status-active` | `#059669` | 공개 상태, 완료 표시 |

## 3. 타이포그래피

- 한글·본문: `"Pretendard Variable", "Pretendard", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif`
- 영문·디스플레이: `"Space Grotesk", "Pretendard Variable", sans-serif`
- 코드·ID·날짜·AI 데이터: `"IBM Plex Mono", ui-monospace, monospace`
- 제목 자간: `-0.03em`, 행간: `1.08 ~ 1.2`
- 본문 크기: `16px`, 행간: `1.65`, `word-break: keep-all`, 최대 가독 폭 `72ch`
- 숫자 정렬: `font-variant-numeric: tabular-nums`

## 4. 페이지별 레이아웃 규칙

| 페이지 | 경로 | 레이아웃 방식 |
|---|---|---|
| 메인 및 프로필 | `/` | 대형 타이포 헤더 + 비대칭 Bento Grid 요약 + Sticky 대표 경험 + 최근 타임라인 |
| 전체 아카이브 | `/archive/` | 카테고리 탭 필터 + 태그 필터 + 정렬 + 리스트/그리드 전환 |
| 경험 상세 | `/experience/[id]/` | 좌측 Sticky 메타 사이드바 + 우측 사례 연구 본문 + 사진 뷰어 |
| 대학 생활 및 학습 | `/campus/` | 학력·장학·교내활동·봉사 66H 대시보드 + 항목별 상세 인덱스 |
| 프로젝트 | `/projects/` | 2단 비대칭 사례 연구 카드 (문제·실행·결과 구조) |
| 과제 및 보고서 | `/assignments/` | 구조화 인덱스 테이블 (분류·제목·기간·요약) |
| 특별한 경험 | `/special/` | 대형 스포트라이트 패널 (수상·대외활동·멘토링·해커톤) |
| 독서 | `/reading/` | 서재 책등/표지 선반 UI + 상태 필터 + 독서 메모 패널 |
| 여행 | `/travel/` | 인터랙티브 지도 핀 뷰 + 지역 필터 + 사진 갤러리 |
| 기타 활동 | `/etc/` | 고밀도 리스트 인덱스 |
| 전체 타임라인 | `/timeline/` | 좌측 연도 Sticky 고정 + 스크롤 진행선 + 연대기 목록 |
| 사진 갤러리 | `/gallery/` | 2열 16:10 에디토리얼 보드 룩북 (화이트/다크 보드 전환, 2열/1열 전환, 9종 슬라이드 템플릿 + 라이트박스) |
| 검색 및 태그 | `/search/` | 실시간 검색 + 태그 클라우드 + 전역 `Ctrl+K` 검색 모달 |
| AI 데이터 | `/ai-data/` | `llms.txt` / JSON / Markdown 열람·필터 내보내기·복사·프롬프트 템플릿 |

## 5. 애니메이션 규칙 (`src/animations/`)

- 엔진: GSAP (`gsap` + `ScrollTrigger` + `Flip`) + Astro View Transitions
- 원칙:
  - 페이지당 핵심 연출 1~2개 집중, 무분별한 반복 페이드 금지
  - `transform` (`x`, `y`, `scale`) 및 `autoAlpha`만 애니메이션 (레이아웃 속성 금지)
  - `gsap.matchMedia()`로 `prefers-reduced-motion: reduce` 완전 준수
  - `astro:before-swap`에서 모든 ScrollTrigger 및 tween 정리 (`ctx.revert()`)
- 적용 구간:
  - 메인 히어로: 초기 1회 스태거 진입 + 스크롤 패럴랙스
  - 메인 Bento Grid: `ScrollTrigger.batch()` 1회 진입 + 포인터 좌표 미세 보더 하이라이트
  - 타임라인: `ScrollTrigger` 스크럽 기반 수직 진행 바
  - 아카이브 필터: 부드러운 상태 전환

## 6. 카피 및 문구 규칙

- 사족 금지, 자체 신조어 금지
- 문장형('~했습니다', '~입니다') 대신 명사형·단어 종결 우선 ('요약', '학력', '수상', '봉사', '~참가', '~수료')
- 확인되지 않은 수치·성과·날짜 생성 금지

## 7. 디자인 전면 교체 가이드

1. 색상·간격·폰트 변경: `src/styles/tokens.css` 수정
2. 레이아웃 변경: `src/layouts/` 및 `src/pages/` 수정
3. 애니메이션 변경: `src/animations/motion.ts` 수정
4. 데이터(`content/`)는 일절 수정 불필요
