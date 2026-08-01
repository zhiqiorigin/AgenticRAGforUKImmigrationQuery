import { useEffect, useRef, useState, type RefObject } from 'react'
import { Link, NavLink, Outlet } from 'react-router-dom'
import { ukvisacompassLogoMark } from '../assets'
import './public-layout.css'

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
          <Link className="public-workspace" to="/workspace/application">免费检查签证路线</Link>
        </div>
      </nav>
    </header>
  )
}

export function PublicLayout() {
  const scrollRef = useRef<HTMLElement | null>(null)
  const isScrolled = usePublicNavScroll(scrollRef)

  return (
    <div className="public-layout">
      <PublicNav isScrolled={isScrolled} />
      <main ref={scrollRef} className="public-main">
        <Outlet />
      </main>
    </div>
  )
}
