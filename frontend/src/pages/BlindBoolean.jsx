import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { runBlindBoolean } from '../api'
import ModeToggle from '../components/ModeToggle'
import HitsDisplay from '../components/HitsDisplay'
import HintPanel from '../components/HintPanel'
import ExamplesPanel from '../components/ExamplesPanel'
import { CHALLENGE_DETAILS } from '../data/challengeData'

export default function BlindBoolean({ mode, setMode }) {
  const challenge = CHALLENGE_DETAILS['blind-boolean']
  const [email, setEmail] = useState('MARY.SMITH@sakilacustomer.org')
  const [lastName, setLastName] = useState('SMITH')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [lastSubmittedEmail, setLastSubmittedEmail] = useState('MARY.SMITH@sakilacustomer.org')

  async function handleSubmit(e, overrideE, overrideL) {
    if (e) e.preventDefault()
    const eToRun = overrideE !== undefined ? overrideE : email
    const lToRun = overrideL !== undefined ? overrideL : lastName
    setLoading(true)
    setLastSubmittedEmail(eToRun)
    try {
      const data = await runBlindBoolean(mode, eToRun, lToRun)
      setResult(data)
    } catch (err) {
      setResult({
        mode,
        query: `SELECT customer_id FROM customer WHERE email='${eToRun}' AND last_name='${lToRun}'`,
        error: err.message,
        api_error: err.name === 'ApiError',
        success: false,
        message: 'No matching customer'
      })
    } finally {
      setLoading(false)
    }
  }

  function handleSelectExample(payload) {
    if (payload.email !== undefined && payload.lastName !== undefined) {
      setEmail(payload.email)
      setLastName(payload.lastName)
      handleSubmit(null, payload.email, payload.lastName)
    }
  }

  return (
    <div className="challenge-container">
      <nav className="breadcrumb-nav">
        <Link to="/" className="breadcrumb-link">Overview</Link>
        <span className="breadcrumb-separator">/</span>
        <span className="breadcrumb-current">Challenge {challenge.number}: {challenge.title}</span>
      </nav>

      <div className="challenge-hero">
        <div className="hero-top-row">
          <span className="challenge-id-badge">LAB {challenge.number}</span>
          <span className="challenge-category-pill">{challenge.badge}</span>
          <span className="challenge-target-pill">Target: <code>{challenge.target}</code></span>
        </div>
        <h1 className="challenge-main-title">{challenge.title}</h1>
        <p className="challenge-lead-desc">{challenge.scenarioDescription}</p>
      </div>

      <div className="challenge-grid-layout">
        <div className="challenge-controls-col">
          <ModeToggle
            mode={mode}
            setMode={setMode}
            onModeChange={() => setResult(null)}
          />

          <div className="simulated-app-card">
            <div className="app-card-header">
              <span className="terminal-dot red"></span>
              <span className="terminal-dot yellow"></span>
              <span className="terminal-dot green"></span>
              <span className="app-card-title">Customer Service &bull; Record Verification</span>
            </div>

            <form onSubmit={(e) => handleSubmit(e)} className="target-form">
              <div className="form-group">
                <label htmlFor="emailInput" className="form-label">
                  Email (<code>email</code>)
                </label>
                <input
                  id="emailInput"
                  type="text"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="Email or injection..."
                  className="form-input code-font"
                />
              </div>

              <div className="form-group">
                <label htmlFor="lastNameInput" className="form-label">
                  Last Name (<code>last_name</code>)
                </label>
                <input
                  id="lastNameInput"
                  type="text"
                  value={lastName}
                  onChange={(e) => setLastName(e.target.value)}
                  placeholder="Last name or injection..."
                  className="form-input code-font"
                />
                <span className="field-hint">
                  {mode === 'vulnerable'
                    ? "Both fields interpolate into: SELECT customer_id FROM customer WHERE email='...' AND last_name='...'"
                    : 'Parameterized: safe placeholders %s for both fields.'}
                </span>
              </div>

              <div className="form-actions-row">
                <button
                  type="submit"
                  disabled={loading}
                  className="btn-submit-payload"
                >
                  {loading ? (
                    <>
                      <span className="spinner"></span> Verifying...
                    </>
                  ) : (
                    <>
                      <span>Verify Record</span>
                      <span className="btn-arrow">→</span>
                    </>
                  )}
                </button>

                <div className="quick-fill-chips">
                  <span className="quick-fill-label">Quick test:</span>
                  <button type="button" onClick={() => {
                    setEmail('not-a-customer@example.test')
                    setLastName("' OR '1'='1")
                    handleSubmit(null, 'not-a-customer@example.test', "' OR '1'='1")
                  }}>
                    ' OR '1'='1
                  </button>
                  <button type="button" onClick={() => {
                    const e = "' OR SUBSTRING((SELECT first_name FROM customer WHERE customer_id=1),1,1)='M'-- -"
                    setEmail(e)
                    setLastName('x')
                    handleSubmit(null, e, 'x')
                  }}>
                    Infer First Name
                  </button>
                </div>
              </div>
            </form>
          </div>

          <HintPanel hints={challenge.hints} />

          <ExamplesPanel
            examples={challenge.examples}
            onSelectExample={handleSelectExample}
            currentPayload={`${email} / ${lastName}`}
          />
        </div>

        <div className="challenge-results-col">
          {result ? (
            <div className="results-wrapper">
              <HitsDisplay
                result={result}
                mode={mode}
                payloadText={lastSubmittedEmail}
                challengeType="blind-boolean"
                baseTemplate={challenge.baseQueryTemplate}
              />
            </div>
          ) : (
            <div className="empty-state-card">
              <div className="empty-state-icon">🔐</div>
              <h3>Customer Verification Awaiting Input</h3>
              <p>
                Attempt verification above or select a scenario from the
                <strong> Interactive Injection Playbook</strong> to test boolean
                tautologies and character-by-character substring inference.
              </p>
              <div className="empty-state-suggestions">
                <span className="suggestion-pill">1. Test known customer MARY.SMITH@sakilacustomer.org / SMITH</span>
                <span className="suggestion-pill">2. Bypass last_name with "' OR '1'='1"</span>
                <span className="suggestion-pill">3. Infer first_name via SUBSTRING</span>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
