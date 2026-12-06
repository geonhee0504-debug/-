# DATA_SCHEMA.md — 데이터 구조 명세

## 1. 디렉터리 및 공개 범위 경계

```text
portfolio/
├── content/                  # [공개 저장소 포함] 공개 데이터 원본
│   ├── site.config.json      # 사이트 설정 및 네비게이션
│   ├── profile.json          # 프로필 기본 정보
│   ├── categories.json       # 카테고리 정의 (동적 확장 가능)
│   ├── gallery.json          # 갤러리 에디토리얼 보드 룩북 템플릿 및 사진 슬롯
│   └── experiences/          # 공개 경험 Markdown + YAML Frontmatter
│       └── <id>.md
├── public/
│   ├── media/                # [공개 저장소 포함] 공개 승인된 사진만 복사
│   ├── data/                 # 빌드 시 자동 생성 (profile.json, experiences.json, archive.md, search.json)
│   └── llms.txt              # 빌드 시 자동 생성
├── private/                  # [.gitignore 제외] 비공개 데이터 (절대 커밋·배포 금지)
│   ├── records/              # visibility: private | draft 경험 파일
│   ├── media/                # 비공개 사진 및 로컬 매핑 메타데이터
│   └── backups/              # 백업 파일
├── llms.txt                  # 루트 AI 인덱스 (자동 생성)
├── profile.json              # 루트 공개 프로필 (자동 생성)
├── experiences.json          # 루트 공개 경험 JSON (자동 생성)
└── archive.md                # 루트 공개 통합 아카이브 Markdown (자동 생성)
```

## 2. `content/profile.json` 스키마

```json
{
  "name": "정건희",
  "nameEn": "Geonhee Jung",
  "headline": "동국대학교 WISE캠퍼스 컴퓨터공학과",
  "summary": "개인 경험 아카이브 및 포트폴리오",
  "education": [
    {
      "school": "동국대학교 WISE캠퍼스",
      "major": "컴퓨터공학과",
      "status": "1학년 재학",
      "period": ""
    }
  ],
  "scholarships": ["참사랑인재 학과장학", "성적우수장학"],
  "languages": [],
  "awardsSummary": { "internal": 4, "external": 0 },
  "internships": "해당 없음",
  "overseas": "해당 없음",
  "volunteerHours": 66,
  "campusActivities": ["동국대학교 WISE캠퍼스 공과대학 학생회 홍보부장"],
  "contact": {
    "email": "",
    "github": "https://github.com/geonhee0504-debug",
    "website": "https://geonhee0504-debug.github.io/-/"
  }
}
```

## 3. `content/categories.json` 스키마

배열 항목 구조:
- `id` (string, 필수): 카테고리 고유 키 (`campus`, `projects`, `assignments`, `special`, `reading`, `travel`, `etc` 등)
- `label` (string, 필수): 표시 이름
- `description` (string): 간결한 설명
- `route` (string, 필수): 페이지 경로 (기본 카테고리 전용 경로 또는 `/category/<id>`)
- `layout` (string): `campus` | `case-study` | `table` | `spotlight` | `bookshelf` | `map-gallery` | `index`
- `order` (number): 정렬 순서
- `showInNav` (boolean): 상단 네비게이션 노출 여부

## 4. 경험 파일 (`content/experiences/<id>.md`) Frontmatter 스키마

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `id` | string | 필수 | 고유 ID (예: `exp-2026-iap-award`), 파일명과 일치 |
| `title` | string | 필수 | 제목 (명사형 권장) |
| `category` | string | 필수 | `categories.json`의 `id` 중 하나 |
| `subcategory` | string | 선택 | 세부 분류 (`수상경력`, `봉사경험`, `교내활동`, `대외활동`, `장학`, `기타` 등) |
| `date` | string | 선택 | 시작일 (`YYYY`, `YYYY-MM`, `YYYY-MM-DD`, 미입력 시 `""`) |
| `endDate` | string | 선택 | 종료일 (미입력 시 `""`) |
| `organization` | string | 선택 | 주관·소속 기관 |
| `role` | string | 선택 | 담당 역할 |
| `result` | string | 선택 | 수상·수료·성과 결과 |
| `summary` | string | 필수 | 한 줄 요약 |
| `tags` | string[] | 필수 | 검색·분류 태그 목록 |
| `featured` | boolean | 필수 | 메인 페이지 대표 경험 노출 여부 |
| `visibility` | string | 필수 | `"public"` \| `"private"` \| `"draft"` (`"public"`만 빌드·배포) |
| `coverImage` | string | 선택 | 대표 이미지 경로 (`/media/...` 형식, 공개 사진만 허용) |
| `images` | object[] | 선택 | `{ src, alt, caption, originalPath? }` (`originalPath`는 공개 JSON 출력 시 자동 제거) |
| `links` | object[] | 선택 | `{ label, url }` |
| `metrics` | string[] | 선택 | 검증된 수치·지표 (임의 생성 금지) |
| `location` | object\|null | 선택 | 여행용 `{ name, region, lat, lng }` |
| `book` | object\|null | 선택 | 독서용 `{ author, publisher, rating, status }` |

### 본문 Markdown 표준 섹션

```markdown
## 개요
## 배경
## 역할
## 활동 내용
## 결과
## 배운 점
```

## 5. 공개 범위 보안 규칙

1. `visibility !== "public"`인 레코드는 로컬 관리 프로그램에서 `private/records/`에 저장.
2. 빌드 스크립트(`scripts/generate-ai-data.mjs`) 및 Astro 페이지 로더는 `visibility === "public"` 항목만 이중 필터링.
3. 로컬 원본 사진 경로(`originalPath`)는 `private/` 내부 메타에만 보관하며 공개 출력물(`experiences.json`, `archive.md`, `dist/`)에서 완전 제거.
4. 레코드를 `public` → `private`로 전환 시 `public/media/<id>/` 폴더 자동 삭제.

## 6. AI 데이터 생성 규격

`npm run generate:data` 실행 시 `content/`에서 다음 파일을 자동 생성:
- `llms.txt` 및 `public/llms.txt`: 저장소 구조, AI 준수 규칙, 전체 인덱스
- `profile.json` 및 `public/data/profile.json`: 공개 프로필 JSON
- `experiences.json` 및 `public/data/experiences.json`: 전체 공개 경험 구조화 JSON (파일 경로 `sourcePath`, 고유 `id` 포함)
- `archive.md` 및 `public/data/archive.md`: 전체 공개 경험 단일 Markdown 문서
- `public/data/search.json`: 프론트엔드 클라이언트 검색용 경량 인덱스
