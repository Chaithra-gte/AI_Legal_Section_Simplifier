import { useState } from 'react'

function App() {
  const [text, setText] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const handleSimplify = async () => {
    if (!text.trim()) return

    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const response = await fetch('http://localhost:8000/simplify', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ text }),
      })

      if (!response.ok) {
        throw new Error('Failed to connect to the legal expert. Please try again.')
      }

      const data = await response.json()
      setResult(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container">
      <header>
        <h1>Legal Simplifier</h1>
        <p className="subtitle">Understanding the law made easy for everyone.</p>
      </header>

      <main>
        <div className="input-section">
          <textarea
            placeholder="Describe a situation or paste a legal section (e.g., 'Someone hit me with a stick' or 'IPC Section 302')..."
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
          <button
            className="btn-primary"
            onClick={handleSimplify}
            disabled={loading || !text.trim()}
          >
            {loading ? <div className="loader"></div> : 'Simplify Law'}
          </button>
          {error && <p style={{ color: 'var(--danger)', marginTop: '1rem', textAlign: 'center' }}>{error}</p>}
        </div>

        {result && (
          <div className="results-section">
            <div className="card">
              <h2>⚖️ {result.section_name || 'Legal Analysis'}</h2>
              <p>{result.simplified_explanation}</p>
            </div>

            <div className="card example-card">
              <h2>💡 Real-Life Example</h2>
              <p>{result.real_life_example}</p>
            </div>

            <div className="card">
              <h2>⚖️ Punishment</h2>
              <p>{result.punishment}</p>
            </div>

            <div className="card">
              <h2>🔓 Bail Status</h2>
              <p>{result.bail_status}</p>
            </div>

            <div className="card">
              <h2>💰 Fine Amount</h2>
              <p>{result.fine_amount}</p>
            </div>

            <div className="card consequence-card">
              <h2>⚠️ Consequences</h2>
              <p>{result.consequences}</p>
            </div>

            <div className="card advice-card">
              <h2>ℹ️ Legal Guidance</h2>
              <p>{result.advice}</p>
            </div>
          </div>
        )}

      </main>
    </div>
  )
}

export default App
