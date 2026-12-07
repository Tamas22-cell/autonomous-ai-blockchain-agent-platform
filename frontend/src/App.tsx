import { useCallback, useEffect, useState } from "react";
import {
  Activity, ArrowDownRight, ArrowRight, ArrowUpRight, Blocks, BookOpen,
  ChevronDown, CircleAlert, CircleDot, Clock3, Cloud,
  Code2, Cpu, Database, ExternalLink, Fingerprint, GitBranch, Github,
  LayoutDashboard, LockKeyhole, Menu, Play, Radio, RefreshCw, Search,
  Server, Settings2, Shield, ShieldCheck, TerminalSquare, Wallet, X, Zap
} from "lucide-react";
import { API_BASE, ApiError, fetchJson, runResearch, type ChainStatus, type Readiness } from "./api";

type Page = "Overview" | "AI Agents" | "Blockchain" | "Security" | "Audit Logs";
type AuditRecord = { event_id: string; timestamp: string; action: string; allowed: boolean; reason: string; entry_hash: string };
type ChainAuthorization = { authorized: boolean; contract_address: string };
const testAgentAddress = "0x0000000000000000000000000000000000001234";
type AuditPage = { total: number; limit: number; offset: number; events: AuditRecord[] };
type LoadState<T> = { data: T | null; error: string | null; loading: boolean };
const empty = <T,>(): LoadState<T> => ({ data: null, error: null, loading: true });
const codeRepo = "https://github.com/Tamas22-cell/autonomous-ai-blockchain-agent-platform";
const pages: { name: Page; icon: typeof Activity }[] = [
  { name: "Overview", icon: LayoutDashboard },
  { name: "AI Agents", icon: Cpu },
  { name: "Blockchain", icon: Blocks },
  { name: "Security", icon: ShieldCheck },
  { name: "Audit Logs", icon: TerminalSquare },
];

function Indicator({ ok, label }: { ok: boolean | null; label: string }) {
  return <span className={"indicator " + (ok === true ? "good" : ok === false ? "bad" : "neutral")}>
    <span className="indicator-dot" />{label}
  </span>;
}
function SectionHeading({ title, description, right }: { title: string; description?: string; right?: React.ReactNode }) {
  return <div className="section-heading"><div><h2>{title}</h2>{description && <p>{description}</p>}</div>{right}</div>;
}
function InfoTile({ title, value, note, icon: Icon, tone = "blue" }: {
  title: string; value: string; note: string; icon: typeof Activity; tone?: "blue" | "green" | "purple" | "orange"
}) {
  return <div className="info-tile">
    <div className="tile-head"><span>{title}</span><div className={"tile-icon " + tone}><Icon size={18}/></div></div>
    <div className="tile-value">{value}</div><div className="tile-note">{note}</div>
  </div>;
}
function RowItem({ icon: Icon, title, detail, state }: { icon: typeof Activity; title: string; detail: string; state: boolean | null }) {
  return <div className="service-row"><div className="row-icon"><Icon size={18}/></div><div className="row-main"><strong>{title}</strong><span>{detail}</span></div>
    <Indicator ok={state} label={state === true ? "Operational" : state === false ? "Unavailable" : "Checking"} />
  </div>;
}

export default function App() {
  const [page, setPage] = useState<Page>("Overview");
  const [menuOpen, setMenuOpen] = useState(false);
  const [ready, setReady] = useState<LoadState<Readiness>>(empty);
  const [chain, setChain] = useState<LoadState<ChainStatus>>(empty);
  const [authorization, setAuthorization] = useState<LoadState<ChainAuthorization>>(empty);
  const [refreshed, setRefreshed] = useState<Date | null>(null);
  const [query, setQuery] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [multi, setMulti] = useState(false);
  const [busy, setBusy] = useState(false);
  const [agentResult, setAgentResult] = useState<string | null>(null);
  const [agentError, setAgentError] = useState<string | null>(null);
  const [showKey, setShowKey] = useState(false);
  const [auditKey, setAuditKey] = useState("");
  const [auditPage, setAuditPage] = useState<AuditPage | null>(null);
  const [auditOffset, setAuditOffset] = useState(0);
  const [auditBusy, setAuditBusy] = useState(false);
  const [auditError, setAuditError] = useState<string | null>(null);
  const [showAuditKey, setShowAuditKey] = useState(false);

  async function fetchAudit(offset = 0) {
    if (!auditKey) return;
    setAuditBusy(true);
    setAuditError(null);
    try {
      const result = await fetchJson<AuditPage>("/api/v1/audit/events?limit=20&offset=" + offset, {
        headers: { "X-Agent-API-Key": auditKey },
      });
      setAuditPage(result);
      setAuditOffset(offset);
    } catch (error) {
      setAuditPage(null);
      setAuditError(error instanceof ApiError
        ? "HTTP " + error.status + " — check your audit credentials."
        : "Unable to load audit events. Check connectivity and CORS.");
    } finally { setAuditBusy(false); }
  }

  const refresh = useCallback(async () => {
    try {
      const status = await fetchJson<ChainStatus>("/api/v1/blockchain/status");
      setChain({ data: status, error: null, loading: false });
      setReady({ data: status.infrastructure, error: null, loading: false });
    } catch {
      setChain({ data: null, error: "Network status unavailable", loading: false });
      setReady({ data: null, error: "Backend status unavailable", loading: false });
    }
    try {
      const status = await fetchJson<ChainAuthorization>(
        "/api/v1/blockchain/authorization/" + testAgentAddress,
      );
      setAuthorization({ data: status, error: null, loading: false });
    } catch {
      setAuthorization({ data: null, error: "Could not verify on-chain authorization.", loading: false });
    }
    setRefreshed(new Date());
  }, []);

  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => { void refresh(); }, 60000);
    return () => window.clearInterval(timer);
  }, [refresh]);

  const db = ready.data?.services.database ?? null;
  const redis = ready.data?.services.redis ?? null;
  const backend = ready.data ? ready.data.status === "ready" : ready.loading ? null : false;
  const network = chain.data?.connected === true ? true : chain.loading ? null : false;
  const localApi = API_BASE.includes("127.0.0.1") || API_BASE.includes("localhost");
  const isLocalAnvil = chain.data?.chain_id === 31337;
  const authorized = authorization.data?.authorized ?? null;
  const authorizationNote = authorization.loading
    ? "Checking on-chain authorization…"
    : authorization.error ?? (authorized
      ? "Test agent authorized on-chain."
      : "Test agent is not authorized on-chain.");
  const backendLocation = localApi ? "Local · 127.0.0.1:8004" : "Render · Frankfurt";

  async function submitAgent(event: React.FormEvent) {
    event.preventDefault();
    if (!apiKey || query.trim().length < 3) return;
    setBusy(true); setAgentError(null); setAgentResult(null);
    try {
      const result = await runResearch(query.trim(), apiKey, multi);
      setAgentResult(JSON.stringify(result, null, 2));
    } catch (error) {
      setAgentError(error instanceof ApiError
        ? "HTTP " + error.status + (error.status === 403 ? " — action blocked by security policy or on-chain authorization." : "")
        : "Request failed — verify network / CORS and credentials.");
    } finally { setBusy(false); }
  }

  return <div className="app-shell">
    <aside className={"sidebar " + (menuOpen ? "open" : "")}>
      <div className="brand"><div className="brand-mark"><Zap size={23} strokeWidth={2.6}/></div>
        <div><strong>AXIOM<span className="brand-point">.</span></strong><small>AGENT PLATFORM</small></div>
        <button className="mobile-close" onClick={() => setMenuOpen(false)} aria-label="Close menu"><X size={20}/></button>
      </div>
      <div className="workspace-picker"><div className="workspace-symbol">A</div><div><strong>Autonomous AI</strong><small>Production Workspace</small></div><ChevronDown size={16}/></div>
      <div className="side-label">WORKSPACE</div>
      <nav className="nav-links">{pages.map(({name,icon:Icon}) =>
        <button key={name} onClick={() => {setPage(name);setMenuOpen(false);}} className={"nav-item " + (page===name?"active":"")}>
          <Icon size={18}/><span>{name}</span>{name === "AI Agents" && <span className="nav-mini">2</span>}
        </button>
      )}</nav>
      <div className="side-label side-label-second">RESOURCES</div>
      <div className="nav-links">
        <a className="nav-item" href={API_BASE + "/docs"} target="_blank" rel="noopener noreferrer"><BookOpen size={18}/> API Reference <ExternalLink size={14} className="right"/></a>
        <a className="nav-item" href={codeRepo} target="_blank" rel="noopener noreferrer"><Github size={18}/> GitHub Repository <ExternalLink size={14} className="right"/></a>
      </div>
      <div className="sidebar-bottom">
        <div className="bottom-card"><div className="bottom-card-title"><Radio size={16}/> SYSTEM HEALTH</div>
          <div className="bottom-health"><span className={"pulse "+(backend?"":"dim")}/><strong>{backend ? "All core systems online" : "Attention required"}</strong></div>
          <div className="bottom-line">Frankfurt • EU Central</div>
        </div>
        <div className="account"><div className="avatar">AI</div><div><strong>Platform Console</strong><span>Read-only by default</span></div><Settings2 size={17}/></div>
      </div>
    </aside>
    {menuOpen && <button className="overlay" onClick={()=>setMenuOpen(false)} aria-label="Close navigation" />}
    <main className="main-panel">
      <header className="topbar"><div className="breadcrumb"><button className="menu-toggle" onClick={()=>setMenuOpen(true)} aria-label="Open menu"><Menu size={21}/></button>
        <span>Workspace</span><span className="slash">/</span><strong>{page}</strong></div>
        <div className="top-actions"><Indicator ok={backend} label={backend ? "System operational" : ready.loading ? "Connecting" : "Service degraded"}/>
          <button className="icon-btn" onClick={()=>void refresh()} title="Refresh live data"><RefreshCw size={17}/></button>
          <a className="top-docs" href={API_BASE+"/docs"} target="_blank" rel="noopener noreferrer">API Docs <ExternalLink size={14}/></a>
        </div></header>
      <div className="page-body">
        {page === "Overview" && <>
          <div className="welcome-strip"><div className="eyebrow"><span className="eyebrow-line"/> CONTROL CENTER <span className="version-pill">V1.0</span></div>
            <h1>Mission Control<span className="blue-period">.</span></h1>
            <p>Monitor your autonomous AI infrastructure, agents, and on-chain security from one place.</p>
            <div className="welcome-actions"><button className="primary-btn" onClick={()=>setPage("AI Agents")}><Play size={16} fill="currentColor"/> Launch agent <ArrowRight size={16}/></button>
              <a className="secondary-btn" href={API_BASE+"/docs"} target="_blank" rel="noopener noreferrer">Explore API <ExternalLink size={15}/></a></div>
            <div className="hero-graphic" aria-hidden="true"><div className="orb"/><div className="hero-orbit one"/><div className="hero-orbit two"/><div className="small-star s1"/><div className="small-star s2"/></div>
          </div>
          <SectionHeading title="Infrastructure overview" description={`Live telemetry from your ${localApi ? "local" : "cloud"} backend`} right={<span className="sync-label"><CircleDot size={13}/> Updated {refreshed?refreshed.toLocaleTimeString():"—"}</span>} />
          <div className="tile-grid">
            <InfoTile title="Backend API" value={backend?"ONLINE":ready.loading?"CHECKING":"UNAVAILABLE"} note={backend ? backendLocation : "Health endpoint"} icon={Cloud} tone="green"/>
            <InfoTile title="PostgreSQL" value={db===true?"CONNECTED":db===false?"OFFLINE":"CHECKING"} note="Managed PostgreSQL" icon={Database}/>
            <InfoTile title="Redis / Key Value" value={redis===true?"CONNECTED":redis===false?"OFFLINE":"CHECKING"} note="Session & rate limit" icon={Activity} tone="purple"/>
            <InfoTile title="Blockchain RPC" value={network?"CONNECTED":chain.loading?"CHECKING":"UNAVAILABLE"} note={chain.data?.network??"Sepolia · status unverified"} icon={Blocks} tone="orange"/>
          </div>
          <div className="two-col">
            <section className="panel services-panel"><div className="panel-title"><div><h3>Service health</h3><span>Current infrastructure status</span></div><button className="mini-action" onClick={()=>void refresh()}><RefreshCw size={15}/></button></div>
              <RowItem icon={Server} title="FastAPI Backend" detail={localApi ? "Local API · 127.0.0.1:8004" : "Cloud API · Render"} state={backend}/>
              <RowItem icon={Database} title="PostgreSQL Database" detail="Persistent data layer" state={db}/>
              <RowItem icon={Activity} title="Redis Cache" detail="Rate limiting & authentication sessions" state={redis}/>
              <RowItem icon={GitBranch} title={chain.data?.network ?? "Blockchain RPC"} detail={chain.data ? "Chain ID " + chain.data.chain_id : "RPC connection unavailable"} state={network}/>
            </section>
            <section className="panel agent-panel"><div className="panel-title"><div><h3>Agent operations</h3><span>Multi-agent orchestration</span></div><span className="soft-chip">2 AGENTS</span></div>
              <div className="agent-entry"><div className="agent-logo purple"><Search size={20}/></div><div><strong>Research Agent</strong><span>AI-powered analysis and insights</span></div><ArrowUpRight size={17}/></div>
              <div className="agent-entry"><div className="agent-logo cyan"><Cpu size={20}/></div><div><strong>Multi-Agent Supervisor</strong><span>Research → Risk → Supervisor</span></div><ArrowUpRight size={17}/></div>
              {!authorization.loading && authorized !== true && <div className="warning-note"><CircleAlert size={18}/><span>{authorizationNote}</span></div>}
              <button className="panel-bottom-btn" onClick={()=>setPage("AI Agents")}>Open agent console <ArrowRight size={15}/></button>
            </section>
          </div>
          <div className="bottom-metadata"><span><Shield size={15}/> Fail-closed security enforced</span><span><LockKeyhole size={15}/> No autonomous fund transfers</span><span><Cloud size={15}/> {localApi ? "Running locally" : "Hosted on Render"}</span></div>
        </>}
        {page === "AI Agents" && <>
          <div className="page-heading"><div className="eyebrow">AI ORCHESTRATION</div><h1>Agent Console<span className="blue-period">.</span></h1><p>Execute research workflows through your secured API.</p></div>
          <div className="two-col agents-layout"><section className="panel roomy"><div className="panel-title"><div><h3>Run a workflow</h3><span>Requests are validated by the security gateway</span></div><Cpu size={21}/></div>
            <div className="segmented"><button className={!multi?"selected":""} onClick={()=>setMulti(false)}>Research Agent</button><button className={multi?"selected":""} onClick={()=>setMulti(true)}>Multi-Agent</button></div>
            <form onSubmit={submitAgent} className="agent-form"><label>Analysis prompt</label><textarea value={query} onChange={e=>setQuery(e.target.value)} minLength={3} maxLength={4000} placeholder="Research the impact of Ethereum L2 adoption on blockchain security..." rows={6}/>
              <label>Agent API key <span className="muted">(memory only, not saved)</span></label>
              <div className="password-wrap"><input type={showKey?"text":"password"} value={apiKey} onChange={e=>setApiKey(e.target.value)} placeholder="Enter X-Agent-API-Key" autoComplete="off"/><button type="button" onClick={()=>setShowKey(!showKey)}>{showKey?"Hide":"Show"}</button></div>
              {!authorization.loading && authorized !== true && <div className="warning-note"><LockKeyhole size={18}/><span>{authorizationNote}</span></div>}
              <button className="primary-btn full" type="submit" disabled={busy||!apiKey||query.trim().length<3}>{busy?"Running...":multi?"Execute multi-agent":"Run research"}<ArrowRight size={16}/></button>
            </form></section>
            <section className="panel roomy"><div className="panel-title"><div><h3>Execution output</h3><span>Live response from API</span></div><TerminalSquare size={20}/></div>
              {agentError?<div className="result-error"><CircleAlert size={19}/>{agentError}</div>:agentResult?<pre className="result-code">{agentResult}</pre>:<div className="empty-output"><TerminalSquare size={32}/><strong>No execution yet</strong><span>Agent response will appear here after a request.</span></div>}
            </section>
          </div></>}
        {page === "Blockchain" && <>
          <div className="page-heading"><div className="eyebrow">ON-CHAIN INFRASTRUCTURE</div><h1>Blockchain<span className="blue-period">.</span></h1><p>Network health, RPC telemetry and smart contract deployment state.</p></div>
          <div className="tile-grid three"><InfoTile title="Network" value={chain.data?.network??"UNAVAILABLE"} note={chain.data ? "Chain ID " + chain.data.chain_id : "Network status unavailable"} icon={Blocks}/><InfoTile title="Chain ID" value={chain.data?String(chain.data.chain_id):"—"} note={isLocalAnvil ? "Local development chain" : "Expected 11155111"} icon={GitBranch} tone="purple"/><InfoTile title="Latest block" value={chain.data?(chain.data.block_number?.toLocaleString() ?? "—"):"—"} note="RPC-provided block height" icon={ArrowUpRight} tone="green"/></div>
          <div className="panel roomy"><SectionHeading title="Network details" description="Direct response from the blockchain status endpoint" right={<Indicator ok={network} label={network?"Connected":"Unavailable"}/>}/><div className="detail-grid">
            <div><span>Gas price</span><strong>{chain.data?(chain.data.gas_price_gwei?.toFixed(3) ?? "—")+" Gwei":"—"}</strong></div>
            <div><span>Authorization contract</span><strong>{authorization.data?.contract_address ?? authorizationNote}</strong></div>
            <div><span>Expected network</span><strong>{isLocalAnvil ? "Anvil · 31337" : "Ethereum Sepolia"}</strong></div><div><span>Policy mode</span><strong>Fail closed</strong></div></div>
            {chain.error && <div className="warning-note"><CircleAlert size={18}/>{chain.error}</div>}
          </div></>}
        {page === "Security" && <>
          <div className="page-heading"><div className="eyebrow">ZERO TRUST</div><h1>Security Center<span className="blue-period">.</span></h1><p>Authentication, authorization and enforceable safety controls.</p></div>
          <div className="tile-grid three"><InfoTile title="Auth methods" value="2" note="API key · Wallet signature" icon={Fingerprint}/><InfoTile title="Replay protection" value="ENABLED" note="Single-use nonce in Redis" icon={ShieldCheck} tone="green"/><InfoTile title="Financial execution" value="BLOCKED" note="Enforced through policies" icon={LockKeyhole} tone="orange"/></div>
          <section className="panel roomy"><SectionHeading title="Security controls" description="Configured safeguards — not an on-chain authorization confirmation"/>
            <div className="security-list"><RowItem icon={Fingerprint} title="Ethereum wallet signature" detail="Nonce-based authentication · 5-minute challenge" state={true}/>
              <RowItem icon={Clock3} title="Session tokens" detail="Short-lived bearer session · 15 minutes" state={redis}/>
              <RowItem icon={Shield} title="Policy gateway" detail="Rate limit · execution audit · fail closed" state={true}/>
              <RowItem icon={Wallet} title={isLocalAnvil ? "Local contract authorization" : "Sepolia contract authorization"} detail={authorizationNote} state={authorized}/></div>
            <div className="warning-note"><CircleAlert size={18}/>Wallets must be registered as active agents before login. No keys are stored in the browser.</div>
          </section></>}
        {page === "Audit Logs" && <>
          <div className="page-heading"><div className="eyebrow">TRACEABILITY</div><h1>Audit Logs<span className="blue-period">.</span></h1><p>Execution trail and immutable hash-chain verification.</p></div>
          <section className="panel roomy"><SectionHeading title="Audit trail" description="Authenticated, paginated records from PostgreSQL"/>
            <form className="audit-toolbar" onSubmit={(event) => {event.preventDefault();void fetchAudit(0);}}>
              <div><label htmlFor="audit-key">Agent API key</label><div className="password-wrap">
                <input id="audit-key" type={showAuditKey?"text":"password"} value={auditKey} onChange={(event)=>setAuditKey(event.target.value)} placeholder="Enter X-Agent-API-Key" autoComplete="off"/>
                <button type="button" onClick={()=>setShowAuditKey(!showAuditKey)}>{showAuditKey?"Hide":"Show"}</button>
              </div></div>
              <button type="submit" className="primary-btn" disabled={!auditKey||auditBusy}>{auditBusy?"Loading...":"Load audit events"}<RefreshCw size={15}/></button>
            </form>
            {auditError && <div className="result-error"><CircleAlert size={18}/>{auditError}</div>}
            {auditPage ? <><div className="audit-meta">{auditPage.total} records · Showing {auditPage.events.length} at offset {auditOffset}</div>
              {auditPage.events.length===0 ? <div className="empty-output"><TerminalSquare size={30}/><strong>No audit events yet</strong><span>Events will appear after security-gateway evaluations.</span></div> :
                <div className="audit-list">{auditPage.events.map(event => <div className="audit-entry" key={event.event_id}>
                  <span className={"audit-status " + (event.allowed?"allowed":"blocked")}>{event.allowed?"Allowed":"Blocked"}</span>
                  <div className="audit-content"><strong>{event.action}</strong><span>{event.reason}</span><small>{new Date(event.timestamp).toLocaleString()} · Hash {event.entry_hash.slice(0,12)}…</small></div>
                </div>)}</div>}
              <div className="audit-pagination"><button type="button" className="secondary-btn" disabled={auditBusy||auditOffset===0} onClick={()=>void fetchAudit(Math.max(0,auditOffset-20))}>Previous</button>
              <button type="button" className="secondary-btn" disabled={auditBusy||auditOffset+20>=auditPage.total} onClick={()=>void fetchAudit(auditOffset+20)}>Next page <ArrowRight size={14}/></button></div>
            </> : !auditError && <div className="empty-output"><LockKeyhole size={34}/><strong>Protected audit records</strong><span>Enter your agent key to load real audit events. Credentials remain in this browser session's memory.</span></div>}
          </section>
        </>}
        <footer className="footer"><span>© 2026 AXIOM Agent Platform</span><span>{localApi ? "Local development" : "Cloud infrastructure: Render"} <ArrowDownRight size={13}/> API v1.0</span><a href={codeRepo} target="_blank" rel="noopener noreferrer"><Code2 size={15}/> Source code</a></footer>
      </div>
    </main>
  </div>;
}
