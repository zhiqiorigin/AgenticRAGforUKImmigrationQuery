import './content-skeleton.css'

export type ContentSkeletonVariant = 'route' | 'card-grid' | 'list' | 'document' | 'graph'

export function ContentSkeleton({
  variant,
  label = 'Loading content',
}: {
  variant: ContentSkeletonVariant
  label?: string
}) {
  const blocks = variant === 'card-grid' ? 6 : variant === 'list' ? 7 : variant === 'document' ? 9 : 1

  return (
    <section className={`content-skeleton content-skeleton--${variant}`} aria-busy="true" aria-live="polite" aria-label={label}>
      <span className="sr-only">{label}</span>
      <div className="content-skeleton__canvas" aria-hidden="true">
        {variant === 'route' ? <><i /><i /><i /></> : null}
        {variant === 'graph' ? <><i /><b /><b /><b /><b /><b /></> : null}
        {variant === 'card-grid' || variant === 'list' || variant === 'document'
          ? Array.from({ length: blocks }, (_, index) => <i key={index} />)
          : null}
      </div>
    </section>
  )
}
