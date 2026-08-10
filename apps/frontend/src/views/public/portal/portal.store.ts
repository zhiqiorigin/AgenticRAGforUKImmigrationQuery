import { create } from 'zustand'
import type { ScrollProgress, NarrativeAct, QualityTier, FormFieldData, DocumentItemData } from './portal.types'
import { getAct } from './portal.types'

// ─── State Shape ───────────────────────────────────────────────────────

export interface PortalState {
  // Scroll
  progress: ScrollProgress
  act: NarrativeAct
  setProgress: (p: ScrollProgress) => void

  // Mouse
  mouseNormalized: { x: number; y: number }
  setMouse: (x: number, y: number) => void

  // Quality
  qualityTier: QualityTier
  setQualityTier: (tier: QualityTier) => void

  // Dialogue (Act 2)
  dialogueIndex: number
  setDialogueIndex: (i: number) => void

  // Form (Act 3)
  formFields: FormFieldData[]
  setFormFields: (fields: FormFieldData[]) => void
  updateFormField: (id: string, value: string) => void

  // Documents (Act 4)
  documents: DocumentItemData[]
  setDocuments: (docs: DocumentItemData[]) => void
  updateDocument: (id: string, status: DocumentItemData['status']) => void

  // Submit (Act 5)
  isSubmitted: boolean
  triggerSubmit: () => void

  // Hover bridge
  hoveredElementId: string | null
  setHoveredElementId: (id: string | null) => void
}

// ─── Store ─────────────────────────────────────────────────────────────

export const usePortalStore = create<PortalState>((set) => ({
  progress: 0,
  act: 'origin',
  setProgress: (p) => set({ progress: p, act: getAct(p) }),

  mouseNormalized: { x: 0, y: 0 },
  setMouse: (x, y) => set({ mouseNormalized: { x, y } }),

  qualityTier: 'high',
  setQualityTier: (tier) => set({ qualityTier: tier }),

  dialogueIndex: 0,
  setDialogueIndex: (i) => set({ dialogueIndex: i }),

  formFields: [],
  setFormFields: (fields) => set({ formFields: fields }),
  updateFormField: (id, value) =>
    set((s) => ({
      formFields: s.formFields.map((f) =>
        f.id === id ? { ...f, value, status: 'filled' as const } : f,
      ),
    })),

  documents: [],
  setDocuments: (docs) => set({ documents: docs }),
  updateDocument: (id, status) =>
    set((s) => ({
      documents: s.documents.map((d) => (d.id === id ? { ...d, status } : d)),
    })),

  isSubmitted: false,
  triggerSubmit: () => set({ isSubmitted: true }),

  hoveredElementId: null,
  setHoveredElementId: (id) => set({ hoveredElementId: id }),
}))
