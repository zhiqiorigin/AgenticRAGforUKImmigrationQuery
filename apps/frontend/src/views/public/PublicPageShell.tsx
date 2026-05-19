import type { ReactNode } from 'react'
import './public-pages.css'

type PublicPageShellProps = {
  eyebrow: string
  title: string
  description: string
  children?: ReactNode
}

export function PublicPageShell({ eyebrow, title, description, children }: PublicPageShellProps) {
  return (
    <section className="public-page-shell">
      <div className="public-page-container">
        <p className="public-page-eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p className="public-page-description">{description}</p>
        {children}
      </div>
    </section>
  )
}
