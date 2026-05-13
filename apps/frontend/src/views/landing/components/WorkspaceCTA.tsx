import { Link } from 'react-router-dom'

export function WorkspaceCTA() {
  return (
    <>
      <section className="lp-workspace-cta" aria-labelledby="workspace-title">
        <div className="lp-workspace-copy">
          <p className="lp-eyebrow">After sign in</p>
          <h2 id="workspace-title">Enter the workbench, not another generic chat page.</h2>
          <p>Overview, Assistant, Materials, Policy Library, and Review stay organized around the same visa case.</p>
        </div>
        <Link className="lp-button primary lp-workspace-action" to="/workspace/overview">Enter workspace</Link>
      </section>

      <footer className="lp-footer">
        <span>Veridex is an AI assistance workspace and is not a Home Office or GOV.UK service.</span>
        <Link to="/workspace/assistant">Ask a visa question</Link>
      </footer>
    </>
  )
}
