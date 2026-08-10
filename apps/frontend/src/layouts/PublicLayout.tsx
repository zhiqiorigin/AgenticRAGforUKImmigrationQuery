import { useEffect, useRef, useState, type RefObject } from 'react'
import { Link, NavLink, Outlet, useNavigation, useLocation } from 'react-router-dom'
import { ukvisacompassLogoMark } from '../assets'
import { usePortalStore } from '../views/public/portal/portal.store'
import './public-layout.css'
import { ContentSkeleton } from '../components/feedback/ContentSkeleton'

function usePublicNavScroll(scrollRef: RefObject<HTMLElement | null>) {
  const [isScrolled, setIsScrolled] = useState(false)

  useEffect(() => {
    const scrollContainer = scrollRef.current
    let frame = 0

    const updateScrolled = () => {
      frame = 0
      setIsScrolled((scrollContainer?.scrollTop ?? window.scrollY) > 20)
    }

    const requestUpdate = () => {
      if (!frame) {
        frame = requestAnimationFrame(updateScrolled)
      }
    }

    updateScrolled()
    scrollContainer?.addEventListener('scroll', requestUpdate, { passive: true })
    window.addEventListener('scroll', requestUpdate, { passive: true })

    return () => {
      scrollContainer?.removeEventListener('scroll', requestUpdate)
      window.removeEventListener('scroll', requestUpdate)
      if (frame) {
        cancelAnimationFrame(frame)
      }
    }
  }, [scrollRef])

  return isScrolled
}

function PublicNav({ isScrolled }: { isScrolled: boolean }) {
  return (
    <header className={`public-header ${isScrolled ? 'is-scrolled' : ''}`}>
      <nav className="public-nav" aria-label="Public navigation">
        <Link className="public-brand" to="/">
          <img className="public-brand-mark" src={ukvisacompassLogoMark} alt="" aria-hidden="true" />
          <span>UKVisaCompass</span>
        </Link>

        <div className="public-nav-links" aria-label="Primary navigation">
          <NavLink to="/services">签证路线</NavLink>
          <NavLink to="/evaluation">如何使用</NavLink>
          <NavLink to="/cases">政策与来源</NavLink>
          <NavLink to="/about">关于与资质</NavLink>
        </div>

        <div className="public-nav-actions">
          <Link className="public-login" to="/login">登录</Link>
          <Link className="public-workspace" to="/workspace/overview">免费检查签证路线</Link>
        </div>
      </nav>
    </header>
  )
}

export function PublicLayout() {
  const scrollRef = useRef<HTMLElement | null>(null)
  const isScrolled = usePublicNavScroll(scrollRef)
  const navigation = useNavigation()
  const location = useLocation()
  const isPortalHome = location.pathname === '/'

  // On portal home, nav shrinks with scroll progress
  const portalProgress = usePortalStore((s) => (isPortalHome ? s.progress : -1))

  return (
    <div className="public-layout">
      {isPortalHome ? (
        <PortalNav progress={portalProgress} />
      ) : (
        <PublicNav isScrolled={isScrolled} />
      )}
      <main ref={scrollRef} className="public-main" style={isPortalHome ? { height: 'auto', overflow: 'visible' } : undefined}>
        <Outlet />
        {navigation.state === 'loading' ? <div className="route-loading-overlay"><ContentSkeleton variant="route" label="Loading page" /></div> : null}
      </main>
    </div>
  )
}

/** Nav on the portal page — shrinks and fades as user scrolls */
function PortalNav({ progress }: { progress: number }) {
  // Nav shrinks 0.02→0.08, hidden until Arrival (0.91), then fades back in
  if (progress > 0.08 && progress < 0.92) return null

  const fadeIn = progress >= 0.92 ? Math.min(1, (progress - 0.92) / 0.04) : 0
  const t = progress < 0.02 ? 0 : progress > 0.08 ? 1 : (progress - 0.02) / 0.06
  const shrinkScale = 1 - t * 0.12
  const shrinkOpacity = 1 - t

  const scale = progress >= 0.92 ? 0.88 + fadeIn * 0.12 : shrinkScale
  const opacity = progress >= 0.92 ? fadeIn : shrinkOpacity
  const translateY = progress >= 0.92 ? (1 - fadeIn) * -6 : t * -6

  return (
    <header
      className="public-header"
      style={{
        opacity,
        transform: `translateX(-50%) translateY(${translateY}px) scale(${scale})`,
        pointerEvents: opacity > 0.5 ? 'auto' : 'none',
        transition: 'none',
      }}
    >
      <nav className="public-nav" aria-label="Public navigation">
        <Link className="public-brand" to="/">
          <img className="public-brand-mark" src={ukvisacompassLogoMark} alt="" aria-hidden="true" />
          <span>UKVisaCompass</span>
        </Link>

        <div className="public-nav-links" aria-label="Primary navigation">
          <NavLink to="/services">签证路线</NavLink>
          <NavLink to="/evaluation">如何使用</NavLink>
          <NavLink to="/cases">政策与来源</NavLink>
          <NavLink to="/about">关于与资质</NavLink>
        </div>

        <div className="public-nav-actions">
          <Link className="public-login" to="/login">登录</Link>
          <Link className="public-workspace" to="/workspace/overview">免费检查签证路线</Link>
        </div>
      </nav>
    </header>
  )
}
