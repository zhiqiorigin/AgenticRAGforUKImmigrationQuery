// ─── Scroll & Narrative ───────────────────────────────────────────────

/** Scroll progress 0 → 1 mapped from the 600vh spacer */
export type ScrollProgress = number

/** The 6-act narrative structure */
export type NarrativeAct =
  | 'origin'    // 0.00–0.18  Act 1 — uncertainty, arrival
  | 'ai-guide'  // 0.18–0.38  Act 2 — AI dialogue
  | 'form-fill' // 0.38–0.60  Act 3 — form filling
  | 'documents' // 0.60–0.75  Act 4 — document upload
  | 'submit'    // 0.75–0.88  Act 5 — submission
  | 'arrival'   // 0.88–1.00  Act 6 — approval

export function getAct(progress: ScrollProgress): NarrativeAct {
  if (progress < 0.18) return 'origin'
  if (progress < 0.38) return 'ai-guide'
  if (progress < 0.60) return 'form-fill'
  if (progress < 0.75) return 'documents'
  if (progress < 0.88) return 'submit'
  return 'arrival'
}

// ─── Camera Path ───────────────────────────────────────────────────────

export interface CameraKeyframe {
  progress: number
  position: [number, number, number]
  lookAt: [number, number, number]
}

export const CAMERA_PATH: CameraKeyframe[] = [
  { progress: 0.00, position: [0, 22, 55],   lookAt: [0, 0, 0]   },
  { progress: 0.18, position: [4, 10, 32],   lookAt: [0, 0.5, 0]  },
  { progress: 0.38, position: [14, 5, 18],   lookAt: [0, 1.5, -2] },
  { progress: 0.60, position: [8, 4, 16],    lookAt: [0, 1, -3]   },
  { progress: 0.75, position: [0, 2, 10],    lookAt: [0, 0, -5]   },
  { progress: 0.88, position: [0, 16, 48],   lookAt: [0, 0, 0]    },
]

// ─── Atmosphere ────────────────────────────────────────────────────────

export interface AtmosphereColors {
  skyTop: string       // hex
  skyBottom: string    // hex
  ambientColor: string // hex
  ambientIntensity: number
  sunColor: string     // hex
  sunIntensity: number
  particleColor: string // hex
  fogColor: string     // hex
}

export const ATMOSPHERE_STAGES: { progress: number; colors: AtmosphereColors }[] = [
  {
    progress: 0.00,
    colors: {
      skyTop: '#c8ddf8', skyBottom: '#eef4fb',
      ambientColor: '#e8ecf4', ambientIntensity: 0.7,
      sunColor: '#fffdf8', sunIntensity: 0.8,
      particleColor: '#90b8e0', fogColor: '#e0e8f4',
    },
  },
  {
    progress: 0.18,
    colors: {
      skyTop: '#b8d4f0', skyBottom: '#e8f0f8',
      ambientColor: '#dce4f0', ambientIntensity: 0.75,
      sunColor: '#fffdf6', sunIntensity: 1.0,
      particleColor: '#88b0d8', fogColor: '#d8e4f0',
    },
  },
  {
    progress: 0.38,
    colors: {
      skyTop: '#a8ccf0', skyBottom: '#f0f4fa',
      ambientColor: '#e0e8f4', ambientIntensity: 0.8,
      sunColor: '#fffef8', sunIntensity: 1.2,
      particleColor: '#80a8d0', fogColor: '#dce6f4',
    },
  },
  {
    progress: 0.60,
    colors: {
      skyTop: '#b0d0f4', skyBottom: '#f4f6fc',
      ambientColor: '#e4ecf8', ambientIntensity: 0.85,
      sunColor: '#fffef8', sunIntensity: 1.3,
      particleColor: '#88b0d8', fogColor: '#e0e8f6',
    },
  },
  {
    progress: 0.75,
    colors: {
      skyTop: '#c0d4f0', skyBottom: '#f8f4ee',
      ambientColor: '#ece8e0', ambientIntensity: 0.8,
      sunColor: '#fff8e8', sunIntensity: 1.4,
      particleColor: '#c8b898', fogColor: '#ece4d8',
    },
  },
  {
    progress: 0.88,
    colors: {
      skyTop: '#d0d8e8', skyBottom: '#faf6f0',
      ambientColor: '#f0ece4', ambientIntensity: 0.7,
      sunColor: '#fff4e0', sunIntensity: 1.1,
      particleColor: '#d8c8a0', fogColor: '#f0e8d8',
    },
  },
  {
    progress: 1.00,
    colors: {
      skyTop: '#d8e0ec', skyBottom: '#faf8f4',
      ambientColor: '#f4f0e8', ambientIntensity: 0.65,
      sunColor: '#fff8ec', sunIntensity: 0.9,
      particleColor: '#e0d0b0', fogColor: '#f4ece0',
    },
  },
]

// ─── Quality Tiers ─────────────────────────────────────────────────────

export type QualityTier = 'high' | 'medium' | 'low'

export interface QualityConfig {
  particles: number
  postProcessing: boolean
  terrainSegments: number
  bloomIntensity: number
  arcSegments: number
}

export const QUALITY_CONFIGS: Record<QualityTier, QualityConfig> = {
  high: {
    particles: 1200,
    postProcessing: true,
    terrainSegments: 64,
    bloomIntensity: 1.0,
    arcSegments: 64,
  },
  medium: {
    particles: 400,
    postProcessing: false,
    terrainSegments: 32,
    bloomIntensity: 0,
    arcSegments: 32,
  },
  low: {
    particles: 0,
    postProcessing: false,
    terrainSegments: 0,
    bloomIntensity: 0,
    arcSegments: 0,
  },
}

// ─── Visa Route ────────────────────────────────────────────────────────

export interface VisaRoute {
  id: string
  name: string
  nameZh: string
  color: string
  fromCountry: string
  arcHeight: number
}

export const VISA_ROUTES: VisaRoute[] = [
  { id: 'student', name: 'Student Visa', nameZh: '学生签证', color: '#4dabf7', fromCountry: 'CN', arcHeight: 6 },
  { id: 'skilled-worker', name: 'Skilled Worker', nameZh: '技术工人签证', color: '#51cf66', fromCountry: 'IN', arcHeight: 5 },
  { id: 'family', name: 'Family Visa', nameZh: '家庭签证', color: '#f08c00', fromCountry: 'PK', arcHeight: 7 },
  { id: 'visitor', name: 'Visitor Visa', nameZh: '访问签证', color: '#cc5de8', fromCountry: 'US', arcHeight: 4 },
  { id: 'health', name: 'Health & Care', nameZh: '医疗护理签证', color: '#20c997', fromCountry: 'NG', arcHeight: 5 },
]

// ─── Dialogue ──────────────────────────────────────────────────────────

export interface DialogueTurn {
  speaker: 'ai' | 'user'
  text: string
  options?: string[]
}

// ─── Form Fields ───────────────────────────────────────────────────────

export interface FormFieldData {
  id: string
  label: string
  value: string
  status: 'filled' | 'pending' | 'needs-review'
  section: 'personal' | 'visa' | 'documents'
}

// ─── Documents ─────────────────────────────────────────────────────────

export interface DocumentItemData {
  id: string
  name: string
  nameZh: string
  status: 'verified' | 'warning' | 'missing' | 'uploading'
  icon: string
}
