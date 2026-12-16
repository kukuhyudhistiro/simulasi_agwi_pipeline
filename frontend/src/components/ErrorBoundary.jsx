import { Component } from 'react'
import { useI18n } from '../i18n/I18nContext.jsx'

// Catches a render error in one part of the page, so the rest stays usable
// instead of React unmounting the whole tree (a blank screen). The boundary
// resets itself when `resetKey` changes (e.g. another frame or parameter set),
// or when the user presses "try again".
export default class ErrorBoundary extends Component {
  state = { error: null }

  static getDerivedStateFromError(error) {
    return { error }
  }

  componentDidCatch(error, info) {
    console.error('[ErrorBoundary]', this.props.name ?? '', error, info?.componentStack)
  }

  componentDidUpdate(prev) {
    if (this.state.error && prev.resetKey !== this.props.resetKey) this.setState({ error: null })
  }

  render() {
    if (!this.state.error) return this.props.children
    return <ErrorNote error={this.state.error} name={this.props.name} onRetry={() => this.setState({ error: null })} />
  }
}

function ErrorNote({ error, name, onRetry }) {
  const { t } = useI18n()
  return (
    <div className="error-note" role="alert">
      <strong>{t('error.title')}</strong>
      {name && <span className="muted"> · {name}</span>}
      <code>{String(error?.message ?? error)}</code>
      <p className="muted small">{t('error.hint')}</p>
      <button onClick={onRetry}>{t('error.retry')}</button>
    </div>
  )
}
