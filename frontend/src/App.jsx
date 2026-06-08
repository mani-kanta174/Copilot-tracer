import { useEffect, useState } from 'react'
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from 'recharts'
import {
  Coins, Cpu, Layers, Zap, RefreshCw,
} from 'lucide-react'
import { api } from './api'

const COLORS = ['#f5a623', '#2dd4a7', '#8b7cf6', '#4ea3ff', '#f2607d', '#e8e8e8']
const fmt = (n) => (n ?? 0).toLocaleString('en-US', { maximumFractionDigits: 0 })
const short = (n) => {
  n = n ?? 0
  if (n >= 1e6) return (n / 1e6).toFixed(1) + 'M'
  if (n >= 1e3) return (n / 1e3).toFixed(1) + 'k'
  return String(Math.round(n))
}
const clock = (iso) => (iso ? iso.slice(11, 19) : '--:--:--')

function StatCard({ icon, label, value, unit, foot }) {
  return (
    <div className="card stat">
      <div className="label"><span className="icon">{icon}</span>{label}</div>
      <div className="value">{value}{unit && <small>{unit}</small>}</div>
      {foot && <div className="foot">{foot}</div>}
    </div>
  )
}

function CreditsGauge({ used, budget, remaining }) {
  const pct = budget ? Math.min(used / budget, 1) : 0
  const r = 64, c = 2 * Math.PI * r
  const danger = pct > 0.85
  return (
    <div className="card">
      <h3>Your credits</h3>
      <div className="sub">scoped to your account this cycle</div>
      <div className="gauge-wrap">
        <svg width="168" height="168" viewBox="0 0 168 168">
          <circle cx="84" cy="84" r={r} fill="none" stroke="var(--line)" strokeWidth="14" />
          <circle cx="84" cy="84" r={r} fill="none"
            stroke={danger ? 'var(--rose)' : 'var(--amber)'} strokeWidth="14" strokeLinecap="round"
            strokeDasharray={c} strokeDashoffset={c * (1 - pct)} transform="rotate(-90 84 84)"
            style={{ transition: 'stroke-dashoffset .7s ease' }} />
          <text x="84" y="80" textAnchor="middle" fill="#e6eaf0" style={{ font: "700 26px 'JetBrains Mono', monospace" }}>{budget ? Math.round(pct * 100) + '%' : '—'}</text>
          <text x="84" y="100" textAnchor="middle" fill="#8b96a7" style={{ font: "500 11px 'JetBrains Mono', monospace" }}>used</text>
        </svg>
        <div className="legend">
          <span><i className="swatch" style={{ background: 'var(--amber)' }} />{short(used)} used</span>
          {remaining != null
            ? <span><i className="swatch" style={{ background: 'var(--line)' }} />{short(remaining)} left</span>
            : <span className="muted">set BUDGET_CREDITS for "left"</span>}
        </div>
      </div>
    </div>
  )
}

function ModelBreakdown({ rows }) {
  const max = Math.max(1, ...rows.map((r) => r.credits))
  return (
    <div className="card">
      <h3>Usage by model</h3>
      <div className="sub">credits consumed per model</div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 14, marginTop: 4 }}>
        {rows.length === 0 && <div className="muted tag">No requests logged yet.</div>}
        {rows.map((r, i) => (
          <div key={r.model}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12.5, marginBottom: 6 }}>
              <span className="sid">{r.model}</span>
              <span className="tag">{short(r.credits)} cr · {r.requests} req</span>
            </div>
            <div style={{ height: 8, background: 'var(--line-soft)', borderRadius: 6, overflow: 'hidden' }}>
              <div style={{ width: `${(r.credits / max) * 100}%`, height: '100%', background: COLORS[i % COLORS.length], borderRadius: 6, transition: 'width .6s ease' }} />
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function Trend({ data }) {
  return (
    <div className="card">
      <h3>Token usage trend</h3>
      <div className="sub">total tokens per day</div>
      <ResponsiveContainer width="100%" height={210}>
        <AreaChart data={data} margin={{ top: 8, right: 6, left: -18, bottom: 0 }}>
          <defs>
            <linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#f5a623" stopOpacity={0.45} />
              <stop offset="100%" stopColor="#f5a623" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="var(--line-soft)" vertical={false} />
          <XAxis dataKey="day" tickFormatter={(d) => d?.slice(5)} stroke="var(--text-faint)" tick={{ fontSize: 11, fontFamily: 'var(--mono)' }} />
          <YAxis tickFormatter={short} stroke="var(--text-faint)" tick={{ fontSize: 11, fontFamily: 'var(--mono)' }} />
          <Tooltip contentStyle={{ background: '#11141a', border: '1px solid var(--line)', borderRadius: 10, fontFamily: 'var(--mono)', fontSize: 12 }} labelStyle={{ color: 'var(--text-dim)' }} />
          <Area type="monotone" dataKey="tokens" stroke="#f5a623" strokeWidth={2} fill="url(#g)" />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

function Sessions({ rows }) {
  return (
    <div className="card">
      <h3>Your sessions</h3>
      <div className="sub">{rows.length} tracked sessions</div>
      <table>
        <thead><tr><th>Session</th><th className="num">Requests</th><th className="num">Tokens</th><th className="num">Credits</th><th>Last active</th></tr></thead>
        <tbody>
          {rows.slice(0, 8).map((s) => (
            <tr key={s.session_id}>
              <td className="sid">{s.session_id}</td>
              <td className="num">{s.requests}</td>
              <td className="num">{short(s.tokens)}</td>
              <td className="num" style={{ color: 'var(--amber)' }}>{short(s.credits)}</td>
              <td className="muted">{clock(s.last_active)}</td>
            </tr>
          ))}
          {rows.length === 0 && <tr><td colSpan="5" className="muted tag">No sessions yet.</td></tr>}
        </tbody>
      </table>
    </div>
  )
}

function Feed({ rows }) {
  return (
    <div className="card">
      <h3>Live activity</h3>
      <div className="sub">your most recent model calls</div>
      <div className="feed">
        {rows.map((r) => (
          <div className="feed-row" key={r.id}>
            <span className={r.status === 'error' ? 'dot-err' : 'dot-ok'} />
            <span className="t">{clock(r.ts)}</span>
            <span className="m">{r.model} <span className="muted">· {r.session_id}</span></span>
            <span className="c">{r.status === 'error' ? 'ERR' : short(r.credits) + ' cr'}</span>
          </div>
        ))}
        {rows.length === 0 && <div className="muted tag" style={{ padding: 8 }}>Waiting for activity…</div>}
      </div>
    </div>
  )
}

export default function App() {
  const [data, setData] = useState(null)
  const [err, setErr] = useState(null)
  const [refreshing, setRefreshing] = useState(false)

  async function load() {
    try {
      setRefreshing(true)
      const [summary, credits, models, daily, sessions, activity] = await Promise.all([
        api.summary(), api.credits(), api.byModel(), api.daily(), api.sessions(), api.activity(),
      ])
      setData({ summary, credits, models, daily, sessions, activity })
      setErr(null)
    } catch (e) {
      setErr(e.message)
    } finally {
      setRefreshing(false)
    }
  }

  useEffect(() => {
    load()
    const id = setInterval(load, 15000)
    return () => clearInterval(id)
  }, [])

  return (
    <div className="wrap">
      <div className="topbar">
        <div className="brand">
          <span className="dot" />
          <div><h1>Copilot Usage</h1><span>models · sessions · credits — one view</span></div>
        </div>
        <div className="meta">
          <div className="pill"><span className="live" /> live · 15s</div>
          <div className="pill" style={{ cursor: 'pointer' }} onClick={load}>
            <RefreshCw size={13} style={{ animation: refreshing ? 'spin .8s linear' : 'none' }} /> refresh
          </div>
        </div>
      </div>

      {err && <div className="card err">Can’t reach backend: {err}. Is uvicorn running on :8000?</div>}

      {data && (
        <>
          <div className="grid row-stats" style={{ marginBottom: 16 }}>
            <StatCard icon={<Coins size={15} />} label="Credits used" value={short(data.credits.used)}
              foot={data.credits.remaining != null ? `${short(data.credits.remaining)} remaining` : 'no budget set'} />
            <StatCard icon={<Zap size={15} />} label="Total tokens" value={short(data.summary.tokens)}
              foot={`${short(data.summary.input_tokens)} in · ${short(data.summary.output_tokens)} out`} />
            <StatCard icon={<Layers size={15} />} label="Sessions" value={fmt(data.summary.sessions)} foot={`${fmt(data.summary.requests)} total requests`} />
            <StatCard icon={<Cpu size={15} />} label="Models used" value={fmt(data.summary.models)} foot="distinct models" />
          </div>
          <div className="grid row-main" style={{ marginBottom: 16 }}>
            <Trend data={data.daily} />
            <CreditsGauge {...data.credits} />
          </div>
          <div className="grid row-low" style={{ marginBottom: 16 }}>
            <ModelBreakdown rows={data.models} />
            <Feed rows={data.activity} />
          </div>
          <Sessions rows={data.sessions} />
        </>
      )}

      {!data && !err && <div className="card muted">Loading your metrics…</div>}
      <style>{`@keyframes spin{to{transform:rotate(360deg)}}`}</style>
    </div>
  )
}
