import fs from 'node:fs';
import path from 'node:path';
import matter from 'gray-matter';
import { marked } from 'marked';

export interface SiteConfig {
  siteTitle: string;
  siteDescription: string;
  siteUrl: string;
  basePath: string;
  githubRepo: string;
  defaultTheme: 'dark' | 'light';
  designSystem: string;
  primaryNav: { label: string; href: string }[];
  secondaryNav: { label: string; href: string }[];
}

export interface ProfileData {
  name: string;
  nameEn?: string;
  headline: string;
  summary: string;
  education: { school: string; major: string; status: string; period?: string }[];
  scholarships: string[];
  languages: { name: string; score?: string; date?: string }[];
  awardsSummary: { internal: number; external: number };
  internships: string;
  overseas: string;
  volunteerHours: number;
  campusActivities: string[];
  contact: { email?: string; github?: string; website?: string };
}

export interface CategoryDef {
  id: string;
  label: string;
  shortLabel: string;
  description: string;
  route: string;
  layout: string;
  order: number;
  showInNav: boolean;
}

export interface ExperienceImage {
  src: string;
  alt: string;
  caption: string;
}

export interface ExperienceLink {
  label: string;
  url: string;
}

export interface ExperienceRecord {
  id: string;
  title: string;
  category: string;
  subcategory: string;
  date: string;
  endDate: string;
  organization: string;
  role: string;
  result: string;
  summary: string;
  tags: string[];
  featured: boolean;
  visibility: 'public';
  coverImage: string;
  images: ExperienceImage[];
  links: ExperienceLink[];
  metrics: string[];
  location: { name: string; region?: string; lat?: number; lng?: number } | null;
  book: { author?: string; publisher?: string; rating?: number; status?: string } | null;
  sourcePath: string;
  body: string;
  html: string;
}

const CONTENT_DIR = path.resolve(process.cwd(), 'content');
const EXP_DIR = path.join(CONTENT_DIR, 'experiences');

export function withBase(routePath: string): string {
  const base = (import.meta.env.BASE_URL || '/').replace(/\/$/, '');
  if (!routePath || routePath === '/') return `${base}/`;
  if (/^https?:\/\//.test(routePath)) return routePath;
  const normalized = routePath.startsWith('/') ? routePath : `/${routePath}`;
  if (base && normalized.startsWith(`${base}/`)) return normalized;
  return `${base}${normalized}`;
}

export function getSiteConfig(): SiteConfig {
  const raw = fs.readFileSync(path.join(CONTENT_DIR, 'site.config.json'), 'utf-8');
  return JSON.parse(raw) as SiteConfig;
}

export function getProfile(): ProfileData {
  const raw = fs.readFileSync(path.join(CONTENT_DIR, 'profile.json'), 'utf-8');
  return JSON.parse(raw) as ProfileData;
}

export function getCategories(): CategoryDef[] {
  const raw = fs.readFileSync(path.join(CONTENT_DIR, 'categories.json'), 'utf-8');
  const list = JSON.parse(raw) as CategoryDef[];
  return list.sort((a, b) => (a.order ?? 99) - (b.order ?? 99));
}

export function getCategoryMap(): Map<string, CategoryDef> {
  return new Map(getCategories().map((c) => [c.id, c]));
}

export function getPublicExperiences(): ExperienceRecord[] {
  if (!fs.existsSync(EXP_DIR)) return [];
  const files = fs.readdirSync(EXP_DIR).filter((f) => f.endsWith('.md')).sort();
  const records: ExperienceRecord[] = [];

  for (const file of files) {
    const raw = fs.readFileSync(path.join(EXP_DIR, file), 'utf-8');
    const parsed = matter(raw);
    const data = parsed.data || {};
    const visibility = String(data.visibility || 'public').trim().toLowerCase();
    // Strict public-only guard
    if (visibility !== 'public') continue;

    const id = String(data.id || path.basename(file, '.md')).trim();
    const images: ExperienceImage[] = Array.isArray(data.images)
      ? data.images
          .filter((img: any) => img && img.src)
          .map((img: any) => ({
            src: String(img.src),
            alt: String(img.alt || ''),
            caption: String(img.caption || ''),
          }))
      : [];

    const links: ExperienceLink[] = Array.isArray(data.links)
      ? data.links
          .filter((l: any) => l && l.url)
          .map((l: any) => ({ label: String(l.label || l.url), url: String(l.url) }))
      : [];

    const body = parsed.content.trim();
    const html = body ? String(marked.parse(body)) : '';

    records.push({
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
      tags: Array.isArray(data.tags) ? data.tags.map((t: any) => String(t).trim()).filter(Boolean) : [],
      featured: Boolean(data.featured),
      visibility: 'public',
      coverImage: String(data.coverImage || '').trim(),
      images,
      links,
      metrics: Array.isArray(data.metrics) ? data.metrics.map((m: any) => String(m).trim()).filter(Boolean) : [],
      location: data.location && typeof data.location === 'object' ? data.location : null,
      book: data.book && typeof data.book === 'object' ? data.book : null,
      sourcePath: `content/experiences/${file}`,
      body,
      html,
    });
  }

  return records.sort((a, b) => {
    const da = a.date || '0000';
    const db = b.date || '0000';
    if (da !== db) return db.localeCompare(da);
    if (a.featured !== b.featured) return a.featured ? -1 : 1;
    return a.title.localeCompare(b.title, 'ko');
  });
}

export function getTagCounts(experiences: ExperienceRecord[]): { tag: string; count: number }[] {
  const counts = new Map<string, number>();
  for (const exp of experiences) {
    for (const tag of exp.tags) {
      counts.set(tag, (counts.get(tag) || 0) + 1);
    }
  }
  return [...counts.entries()]
    .map(([tag, count]) => ({ tag, count }))
    .sort((a, b) => b.count - a.count || a.tag.localeCompare(b.tag, 'ko'));
}

export function getAllGalleryPhotos(experiences: ExperienceRecord[]) {
  const photos: {
    src: string;
    alt: string;
    caption: string;
    experienceId: string;
    experienceTitle: string;
    category: string;
    date: string;
  }[] = [];

  for (const exp of experiences) {
    const seen = new Set<string>();
    if (exp.coverImage) {
      seen.add(exp.coverImage);
      photos.push({
        src: exp.coverImage,
        alt: exp.title,
        caption: exp.summary,
        experienceId: exp.id,
        experienceTitle: exp.title,
        category: exp.category,
        date: exp.date,
      });
    }
    for (const img of exp.images) {
      if (seen.has(img.src)) continue;
      seen.add(img.src);
      photos.push({
        src: img.src,
        alt: img.alt || exp.title,
        caption: img.caption || exp.title,
        experienceId: exp.id,
        experienceTitle: exp.title,
        category: exp.category,
        date: exp.date,
      });
    }
  }
  return photos;
}

export interface GalleryPhotoSlot {
  slot?: string;
  src: string;
  alt: string;
  label?: string;
  caption?: string;
  ratio?: string;
}

export interface GalleryIndexItem {
  num: string;
  label: string;
  sub?: string;
  category?: string;
  slot?: string;
  src: string;
  alt: string;
}

export interface GalleryBoard {
  id: string;
  template:
    | 'cover'
    | 'index-strip'
    | 'section-divider'
    | 'split-feature'
    | 'three-grid'
    | 'asymmetric-pair'
    | 'vertical-meta'
    | 'collage-sheet'
    | 'panoramic';
  number: string;
  category: string;
  title?: string;
  titleTop?: string;
  titleMain?: string;
  subtitle?: string;
  footerLeft?: string;
  verticalLabel?: string;
  summary?: string;
  summaryLeft?: string;
  summaryRight?: string;
  caption?: string;
  experienceId?: string;
  meta?: { label: string; value: string }[];
  items?: GalleryIndexItem[];
  photos?: GalleryPhotoSlot[];
}

export interface GalleryConfig {
  defaultBoardTone: 'paper' | 'dark';
  defaultColumns: 2 | 1;
  headerLeft: string;
  headerCenter: string;
  boards: GalleryBoard[];
}

export function getGalleryConfig(): GalleryConfig {
  const filePath = path.join(CONTENT_DIR, 'gallery.json');
  if (!fs.existsSync(filePath)) {
    return {
      defaultBoardTone: 'paper',
      defaultColumns: 2,
      headerLeft: '정건희',
      headerCenter: 'Archive Gallery',
      boards: [],
    };
  }
  return JSON.parse(fs.readFileSync(filePath, 'utf-8')) as GalleryConfig;
}

export function formatPeriod(date: string, endDate?: string): string {
  if (!date) return '시기 미입력';
  if (endDate && endDate !== date) return `${date} ~ ${endDate}`;
  return date;
}
