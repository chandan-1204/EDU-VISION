/**
 * frontend/src/security.test.ts
 * -----------------------------
 * Static and unit regression tests covering P0/P1 frontend security fixes:
 *   - AnswerRenderer has zero dangerouslySetInnerHTML sinks & allow-lists link schemes
 *   - DiagramCard supports signed/authenticated backend URLs
 *   - notificationWs never embeds JWTs in query strings
 *   - api.ts contains no hardcoded developer LAN IPs or wrong token key
 *   - RegisterPage excludes admin self-registration and fake fallback UUIDs
 *   - LoginPage excludes hardcoded developer LAN IPs
 *   - TestResultsPage removes fabricated DEMO_ATTEMPTS fallback
 *   - ProfilePage binds backend fields (total_attempts, topic_performance)
 */

import { describe, it } from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

const SRC_DIR = path.resolve(import.meta.dirname)

function readSrc(relPath: string): string {
  return fs.readFileSync(path.join(SRC_DIR, relPath), 'utf8')
}

describe('Frontend Security & Audit Regression Checks', () => {
  it('AnswerRenderer eliminates all dangerouslySetInnerHTML sinks and blocks unsafe link schemes', () => {
    const code = readSrc('components/rag/AnswerRenderer.tsx')
    assert.ok(!code.includes('dangerouslySetInnerHTML'), 'Found unsafe dangerouslySetInnerHTML')
    assert.ok(!code.includes('innerHTML'), 'Found unsafe innerHTML reference')
    assert.ok(code.includes('SAFE_LINK_RE'), 'Missing safe link scheme allow-list')
    assert.ok(code.includes('(?<!\\w)_'), 'Italic underscore regex must respect word boundaries')
  })

  it('DiagramCard allows signed and authenticated backend document URLs', () => {
    const code = readSrc('components/rag/DiagramCard.tsx')
    assert.ok(code.includes('/api/v1/documents/content'))
    assert.ok(code.includes('/api/v1/documents/'))
  })

  it('notificationWs uses single-use WS tickets and derives URL from apiBaseUrl', () => {
    const code = readSrc('services/notificationWs.ts')
    assert.ok(!code.includes('?token='), 'Must never embed JWT in WebSocket query string')
    assert.ok(code.includes('?ticket='), 'Must authenticate WS with opaque single-use ticket')
    assert.ok(code.includes('getApiBaseUrl()'), 'Must derive WS host from getApiBaseUrl()')
    assert.ok(code.includes('MAX_RETRIES'), 'Must bound reconnection retries')
  })

  it('api.ts removes hardcoded developer IP and reads edu_vision_token everywhere', () => {
    const code = readSrc('services/api.ts')
    assert.ok(!code.includes('10.232.138.244'), 'Hardcoded developer LAN IP found in api.ts')
    assert.ok(!code.includes("'access_token'"), 'Wrong token key access_token found in api.ts')
    assert.ok(code.includes('validateApiBaseUrl'), 'Missing custom API URL validator')
    assert.ok(code.includes('parseContentDispositionFilename'), 'Missing RFC 5987 Content-Disposition parser')
    assert.ok(code.includes('export const forgotPassword') || code.includes('async function forgotPassword'))
    assert.ok(code.includes('async function resetPassword'))
    assert.ok(code.includes('async function requestAccountDeactivation'))
    assert.ok(code.includes('async function getWsTicket'))
  })

  it('RegisterPage blocks admin self-registration and hardcoded fallback institution IDs', () => {
    const code = readSrc('pages/RegisterPage.tsx')
    assert.ok(!code.includes('61ffdc5b-3ba8-4b42-9d9a-396c2b30c30d'), 'Hardcoded institution UUID found')
    assert.ok(!code.includes('eduvision2027@gmail.com'), 'Hardcoded Gmail address found')
    assert.ok(!code.includes("role === 'admin'"), 'Admin self-registration branch found')
    assert.ok(code.includes('getApiBaseUrl()'), 'Must use getApiBaseUrl()')
  })

  it('LoginPage removes hardcoded LAN IP presets and links to forgot password', () => {
    const code = readSrc('pages/LoginPage.tsx')
    assert.ok(!code.includes('10.232.138.244'), 'Hardcoded developer LAN IP found in LoginPage')
    assert.ok(code.includes('ROUTES.FORGOT_PASSWORD'), 'Missing Forgot Password link')
    assert.ok(code.includes('edu_vision_sso_provider'), 'Missing dynamic SSO provider callback tracking')
  })

  it('TestResultsPage has no fabricated DEMO_ATTEMPTS fallback', () => {
    const code = readSrc('pages/TestResultsPage.tsx')
    assert.ok(!code.includes('DEMO_ATTEMPTS'), 'Fabricated DEMO_ATTEMPTS fallback still present')
  })

  it('ProfilePage uses real backend performance fields and keeps academic cohort read-only for students', () => {
    const code = readSrc('pages/ProfilePage.tsx')
    assert.ok(code.includes('profile?.total_attempts'), 'Missing total_attempts binding')
    assert.ok(code.includes('profile?.topic_performance'), 'Missing topic_performance binding')
    assert.ok(code.includes('user?.phone_number'), 'Must initialize phone number from user profile')
    assert.ok(!code.includes('Sampoorna Institute of Technology and Research'), 'Hardcoded college fallback found')
  })

  it('SettingsPage wires account deletion to backend API instead of fake alert()', () => {
    const code = readSrc('pages/SettingsPage.tsx')
    assert.ok(!code.includes('alert('), 'Fake alert() found in SettingsPage')
    assert.ok(code.includes('requestAccountDeactivation()'), 'Must call real deactivation API')
    assert.ok(!code.includes('eduvision2027@gmail.com'), 'Hardcoded Gmail address found')
  })

  it('index.html allows user zooming (WCAG 1.4.4) and capacitor disables cleartext by default', () => {
    const html = fs.readFileSync(path.resolve(SRC_DIR, '../index.html'), 'utf8')
    const cap = fs.readFileSync(path.resolve(SRC_DIR, '../capacitor.config.ts'), 'utf8')
    assert.ok(!html.includes('user-scalable=no'), 'WCAG 1.4.4 violation: user-scalable=no')
    assert.ok(!html.includes('maximum-scale=1.0'), 'WCAG 1.4.4 violation: maximum-scale=1.0')
    assert.ok(cap.includes('cleartext: false'), 'Production Capacitor config must set cleartext: false')
  })
})
