import { usePortalStore } from './portal.store'
import { useScrollProgress } from './hooks/useScrollProgress'
import { useMouseParallax } from './hooks/useMouseParallax'
import { HeroOverlay } from './overlay/HeroOverlay'
import { DialogueOverlay } from './overlay/DialogueOverlay'
import { FormOverlay } from './overlay/FormOverlay'
import { DocumentsOverlay } from './overlay/DocumentsOverlay'
import { SubmitOverlay } from './overlay/SubmitOverlay'
import { ArrivalOverlay } from './overlay/ArrivalOverlay'
import './portal.css'

/**
 * PortalView — 2.5D immersive public portal.
 *
 * Uses pure CSS background with gradient + subtle animated elements.
 * The 6-act narrative overlay sits on top with glass-morphism cards.
 * 3D Canvas is reserved for future enhancement; currently uses
 * clean CSS-based parallax for guaranteed light background.
 */
export function PortalView() {
  const progress = usePortalStore((s) => s.progress)
  const mouse = usePortalStore((s) => s.mouseNormalized)

  useScrollProgress()
  useMouseParallax()

  return (
    <div className="portal-view">
      {/* ─── CSS Background with parallax layers ─── */}
      <div className="portal-bg">
        {/* Gradient sky — shifts with scroll */}
        <div
          className="portal-bg-sky"
          style={{
            transform: `translateY(${progress * -40}px)`,
            background: 'linear-gradient(180deg, #d4e6f8 0%, #e8f0f8 35%, #f2f5f9 65%, #f8f7f4 100%)',
          }}
        />

        {/* Soft floating shapes — move with scroll + mouse */}
        <div
          className="portal-bg-shape portal-bg-shape--1"
          style={{
            transform: `translate(${mouse.x * 15 + progress * 30}px, ${mouse.y * 10 - progress * 50}px)`,
          }}
        />
        <div
          className="portal-bg-shape portal-bg-shape--2"
          style={{
            transform: `translate(${mouse.x * -10 + progress * -20}px, ${mouse.y * -8 - progress * 35}px)`,
          }}
        />
        <div
          className="portal-bg-shape portal-bg-shape--3"
          style={{
            transform: `translate(${mouse.x * 20 - progress * 15}px, ${mouse.y * -12 - progress * 60}px)`,
          }}
        />

        {/* Floating dots layer */}
        <div
          className="portal-bg-dots"
          style={{
            transform: `translate(${mouse.x * 8 + progress * 15}px, ${mouse.y * 6 - progress * 45}px)`,
          }}
        />

        {/* UK landmark icons — Big Ben, London Eye, phone box, crown, bus */}
        <div
          className="portal-uk-icons"
          style={{
            transform: `translate(${mouse.x * 4}px, ${mouse.y * 2 - progress * 20}px)`,
          }}
        >
          {/* Big Ben */}
          <div className="portal-uk-icon portal-uk-icon--bigben">
            <svg viewBox="0 0 80 160" fill="none" xmlns="http://www.w3.org/2000/svg">
              <rect x="30" y="20" width="20" height="120" fill="#8a9bb4" rx="2" />
              <rect x="26" y="0" width="28" height="24" fill="#7a8ba4" rx="2" />
              <polygon points="40,0 26,8 26,16 40,8" fill="#7a8ba4" />
              <polygon points="40,0 54,8 54,16 40,8" fill="#6a7b94" />
              <rect x="34" y="10" width="12" height="12" fill="#c8d0dc" rx="6" />
              <rect x="38" y="0" width="4" height="8" fill="#9aaabc" />
              <rect x="20" y="30" width="10" height="8" fill="#7a8ba4" rx="1" />
              <rect x="50" y="30" width="10" height="8" fill="#6a7b94" rx="1" />
            </svg>
          </div>
          {/* London Eye */}
          <div className="portal-uk-icon portal-uk-icon--eye">
            <svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
              <circle cx="50" cy="50" r="40" stroke="#8a9bb4" strokeWidth="2" />
              <circle cx="50" cy="50" r="4" fill="#8a9bb4" />
              {[0, 45, 90, 135].map((a) => (
                <line key={a} x1="50" y1="50"
                  x2={50 + Math.cos(a * Math.PI / 180) * 38}
                  y2={50 + Math.sin(a * Math.PI / 180) * 38}
                  stroke="#8a9bb4" strokeWidth="0.8" />
              ))}
              <rect x="48" y="88" width="4" height="12" fill="#8a9bb4" rx="1" />
            </svg>
          </div>
          {/* Red Telephone Box */}
          <div className="portal-uk-icon portal-uk-icon--phonebox">
            <svg viewBox="0 0 40 80" fill="none" xmlns="http://www.w3.org/2000/svg">
              <rect x="8" y="10" width="24" height="60" fill="#9a8ba4" rx="3" />
              <rect x="12" y="14" width="16" height="20" fill="#c8d0dc" rx="1" />
              <rect x="8" y="6" width="24" height="6" fill="#8a7b94" rx="2" />
              <rect x="8" y="65" width="24" height="4" fill="#8a7b94" rx="1" />
            </svg>
          </div>
          {/* Crown */}
          <div className="portal-uk-icon portal-uk-icon--crown">
            <svg viewBox="0 0 60 45" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M5,40 L5,30 L15,10 L25,22 L30,2 L35,22 L45,10 L55,30 L55,40 Z"
                fill="#8a9bb4" />
              <rect x="8" y="36" width="44" height="6" fill="#7a8ba4" rx="1" />
              {[15, 25, 35, 45].map((cx) => (
                <circle key={cx} cx={cx} cy={14} r="3" fill="#c8d0dc" />
              ))}
            </svg>
          </div>
          {/* Double-decker Bus */}
          <div className="portal-uk-icon portal-uk-icon--bus">
            <svg viewBox="0 0 100 50" fill="none" xmlns="http://www.w3.org/2000/svg">
              <rect x="5" y="5" width="90" height="35" fill="#8a9bb4" rx="4" />
              <rect x="8" y="28" width="84" height="10" fill="#7a8ba4" rx="1" />
              <rect x="12" y="10" width="18" height="14" fill="#c8d0dc" rx="2" />
              <rect x="34" y="10" width="18" height="14" fill="#c8d0dc" rx="2" />
              <rect x="56" y="10" width="18" height="14" fill="#c8d0dc" rx="2" />
              <circle cx="22" cy="42" r="5" fill="#d0d4dc" />
              <circle cx="22" cy="42" r="2.5" fill="#9aaabc" />
              <circle cx="78" cy="42" r="5" fill="#d0d4dc" />
              <circle cx="78" cy="42" r="2.5" fill="#9aaabc" />
            </svg>
          </div>
        </div>

        {/* Subtle UK outline silhouette */}
        <div
          className="portal-bg-uk"
          style={{
            transform: `translate(${mouse.x * 5}px, ${mouse.y * 3 - progress * 25}px)`,
          }}
        />
      </div>

      {/* ─── HTML Overlay ─── */}
      <div className="portal-overlay">
        <HeroOverlay />
        <DialogueOverlay />
        <FormOverlay />
        <DocumentsOverlay />
        <SubmitOverlay />
        <ArrivalOverlay />
      </div>
    </div>
  )
}
