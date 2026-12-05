import { useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Activity, ArrowDownRight, ArrowRight, ArrowUpRight, Bot, BookOpen, CheckCircle2,
  ChevronRight, CircleAlert, Clock3, FileText, GitBranch, MessageSquareText,
  MoreHorizontal, Search, Send, ShieldCheck, Sparkles, Workflow,
} from "lucide-react";
import { Link } from "react-router-dom";
import { api, type ChatResponse } from "../lib/api";

function PageHeading({ eyebrow, title, description, action }: { eyebrow: string; title: string; description: string; action?: ReactNode }) {
  return <div className="page-heading"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>{action}</div>;
}

function StatusPill({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "green" | "amber" }) {
  return <span className={`status-pill ${tone}`}><i />{children}</span>;
}

export function DashboardPage() {
  const health = useQuery({ queryKey: ["api-health"], queryFn: api.health, retry: false });
  const connected = health.isSuccess;
  return <div className="page-stack">
    <PageHeading eyebrow="SATURDAY, 05 DECEMBER 2026" title="Good morning, team." description="Your evidence-led banking assistant workspace at a glance." action={<Link className="button button-primary" to="/assistant"><Sparkles size={16} /> Open assistant <ArrowRight size={15} /></Link>} />
    <section className="welcome-banner">
      <div className="banner-orb orb-one" /><div className="banner-orb orb-two" />
      <div className="banner-copy"><div className="banner-kicker"><span className="banner-kicker-dot" /> YOUR WORKSPACE</div><h2>Clarity for every<br /><em>customer conversation.</em></h2><p>Find verified banking information, trace every source, and keep important actions under human control.</p><Link to="/assistant" className="banner-link">Start a conversation <ArrowUpRight size={15} /></Link></div>
      <div className="banner-illustration" aria-hidden="true"><div className="orbit orbit-a" /><div className="orbit orbit-b" /><div className="orbit-core"><ShieldCheck size={38} /></div><div className="orbit-node node-a"><BookOpen size={18} /></div><div className="orbit-node node-b"><GitBranch size={18} /></div><div className="orbit-node node-c"><Bot size={18} /></div><div className="orbit-node node-d"><CheckCircle2 size={18} /></div></div>
    </section>
    <div className="section-heading"><div><h2>System overview</h2><p>Live status from the local development environment</p></div><span className="updated-label"><Clock3 size={13} /> Live connection check</span></div>
    <div className="metrics-grid">
      <article className="metric-card"><div className="metric-top"><span className="metric-icon violet"><Bot size={18} /></span><span className="metric-label">API SERVICE</span><MoreHorizontal size={17} className="muted-icon" /></div><div className="metric-value metric-status">{health.isLoading ? "Checking…" : connected ? "Connected" : "Offline"}</div><div className="metric-foot">{connected ? <StatusPill tone="green">Health check passed</StatusPill> : <StatusPill tone="amber">Backend not connected</StatusPill>}</div></article>
      <article className="metric-card"><div className="metric-top"><span className="metric-icon blue"><FileText size={18} /></span><span className="metric-label">DOCUMENT LIBRARY</span><MoreHorizontal size={17} className="muted-icon" /></div><div className="metric-value metric-placeholder">—</div><div className="metric-foot"><span className="metric-note">Awaiting ingestion pipeline</span></div></article>
      <article className="metric-card"><div className="metric-top"><span className="metric-icon teal"><GitBranch size={18} /></span><span className="metric-label">KNOWLEDGE GRAPH</span><MoreHorizontal size={17} className="muted-icon" /></div><div className="metric-value metric-placeholder">—</div><div className="metric-foot"><span className="metric-note">Graph population not connected</span></div></article>
      <article className="metric-card"><div className="metric-top"><span className="metric-icon amber"><Workflow size={18} /></span><span className="metric-label">AGENT WORKFLOW</span><MoreHorizontal size={17} className="muted-icon" /></div><div className="metric-value metric-placeholder">—</div><div className="metric-foot"><span className="metric-note">LangGraph integration pending</span></div></article>
    </div>
    <div className="dashboard-columns">
      <section className="surface-card quick-card"><div className="card-heading"><div><h3>Quick access</h3><p>Jump back into your workflow</p></div><span className="heading-icon"><ArrowUpRight size={17} /></span></div><div className="quick-links"><Link to="/assistant" className="quick-link"><span className="quick-icon lavender"><MessageSquareText size={18} /></span><span><strong>Ask the assistant</strong><small>Get a cited answer from your sources</small></span><ChevronRight size={16} /></Link><Link to="/documents" className="quick-link"><span className="quick-icon sky"><BookOpen size={18} /></span><span><strong>Explore documents</strong><small>Review your knowledge collection</small></span><ChevronRight size={16} /></Link><Link to="/knowledge-graph" className="quick-link"><span className="quick-icon mint"><GitBranch size={18} /></span><span><strong>View knowledge graph</strong><small>Explore connected banking facts</small></span><ChevronRight size={16} /></Link></div></section>
      <section className="surface-card readiness-card"><div className="card-heading"><div><h3>Project readiness</h3><p>Integration checkpoints</p></div><span className="readiness-mark"><ShieldCheck size={18} /></span></div><div className="readiness-list"><div><span className="readiness-dot done" /><span>React frontend foundation</span><StatusPill tone="green">In progress</StatusPill></div><div><span className="readiness-dot pending" /><span>FastAPI connection</span><StatusPill>Pending</StatusPill></div><div><span className="readiness-dot pending" /><span>Document ingestion</span><StatusPill>Pending</StatusPill></div><div><span className="readiness-dot pending" /><span>Agent and graph integration</span><StatusPill>Pending</StatusPill></div></div><div className="readiness-foot"><CircleAlert size={14} /> Status labels describe development readiness, not completed project requirements.</div></section>
    </div>
  </div>;
}

export function AssistantPage() {
  const [message, setMessage] = useState("");
  const [answer, setAnswer] = useState<ChatResponse | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const value = message.trim();
    if (!value || busy) return;
    setBusy(true); setError(""); setAnswer(null);
    try { setAnswer(await api.sendMessage({ message: value })); setMessage(""); }
    catch (err) { setError(err instanceof Error ? err.message : "Something went wrong."); }
    finally { setBusy(false); }
  }
  return <div className="page-stack assistant-page">
    <PageHeading eyebrow="YOUR AI WORKSPACE" title="AI Assistant" description="Ask questions about banking products, fees, and procedures. Answers will be grounded in your document collection." action={<StatusPill tone="amber">API integration pending</StatusPill>} />
    <div className="assistant-layout">
      <section className="assistant-main surface-card">
        <div className="assistant-conversation">
          <div className="assistant-intro"><div className="assistant-emblem"><Sparkles size={23} /></div><div className="assistant-tag">SERENDIB ASSISTANT</div><h2>What would you like<br />to <em>understand today?</em></h2><p>Ask a banking question. Once connected, the assistant will search approved documents and show you exactly where each answer comes from.</p></div>
          {answer && <div className="answer-panel"><div className="answer-title"><Sparkles size={15} /> Assistant response</div><p>{answer.answer}</p>{answer.sources?.length > 0 && <div className="source-list"><strong>Sources</strong>{answer.sources.map((source, i) => <div key={i} className="source-item"><FileText size={15} /><span>{source.title}{source.page ? ` · p. ${source.page}` : ""}</span></div>)}</div>}</div>}
          {error && <div className="inline-error"><CircleAlert size={16} />{error}</div>}
          <div className="suggestion-label">TRY ASKING</div>
          <div className="suggestion-grid">{["What documents are available?","How are fees and charges verified?","What happens when a source is missing?"].map(q => <button key={q} className="suggestion-chip" onClick={() => setMessage(q)}>{q}<ArrowUpRight size={13} /></button>)}</div>
        </div>
        <form className="chat-composer" onSubmit={submit}><textarea value={message} onChange={e => setMessage(e.target.value)} placeholder="Ask about a banking product, fee, or procedure…" rows={2} /><div className="composer-bottom"><span><ShieldCheck size={13} /> Evidence-backed answers only</span><button className="send-button" type="submit" disabled={!message.trim() || busy} aria-label="Send message">{busy ? <span className="spinner" /> : <Send size={17} />}</button></div></form>
        <div className="assistant-disclaimer">The assistant is a prototype for public reference documents, not a source of personal financial advice.</div>
      </section>
      <aside className="assistant-side">
        <section className="surface-card side-info-card"><div className="side-card-icon"><ShieldCheck size={18} /></div><h3>Grounded by design</h3><p>Responses should be supported by retrieved passages and knowledge-graph facts. Unsupported questions must be refused clearly.</p><div className="side-divider" /><div className="side-mini-row"><span>Source citations</span><StatusPill>Not connected</StatusPill></div><div className="side-mini-row"><span>Conversation memory</span><StatusPill>Not connected</StatusPill></div></section>
        <section className="surface-card side-info-card"><div className="side-card-icon peach"><Workflow size={18} /></div><h3>Agent transparency</h3><p>When the agent uses tools, its activity and proposed actions will be visible here.</p><Link to="/activity" className="text-link">View agent activity <ArrowRight size={14} /></Link></section>
      </aside>
    </div>
  </div>;
}

const pageMeta = {
  documents: { icon: BookOpen, eyebrow: "KNOWLEDGE LIBRARY", title: "Documents", description: "Browse the public banking and regulatory sources used by the assistant.", note: "The document ingestion pipeline has not been connected yet.", detail: "Collected files, processing status, page counts and provenance will appear here when the backend is ready." },
  graph: { icon: GitBranch, eyebrow: "CONNECTED KNOWLEDGE", title: "Knowledge Graph", description: "Explore institutions, products, fees, conditions and their source provenance.", note: "The RDF knowledge graph is not connected yet.", detail: "Interactive graph exploration will be enabled after ontology population and the SPARQL API are implemented." },
  activity: { icon: Activity, eyebrow: "AGENT OBSERVABILITY", title: "Agent Activity", description: "Understand which tools the agent selected and what happened at each step.", note: "No agent runs are available yet.", detail: "LangGraph execution traces, tool inputs and outputs, and confirmation events will appear here after integration." },
  evaluation: { icon: ShieldCheck, eyebrow: "QUALITY & RELIABILITY", title: "Evaluation", description: "Track retrieval quality, answer faithfulness, task success and response time.", note: "Evaluation results have not been generated yet.", detail: "Metrics will be populated from the reproducible evaluation pipeline. No sample or fabricated scores are shown." },
  settings: { icon: CircleAlert, eyebrow: "PREFERENCES", title: "Settings", description: "Local application configuration and service connection details.", note: "Settings are managed through local environment configuration.", detail: "Set VITE_API_BASE_URL in frontend/.env. Never place API keys or secrets in frontend environment variables." },
} as const;

function PlaceholderPage({ kind }: { kind: keyof typeof pageMeta }) {
  const meta = pageMeta[kind];
  const Icon = meta.icon;
  return <div className="page-stack"><PageHeading eyebrow={meta.eyebrow} title={meta.title} description={meta.description} /><section className="empty-state surface-card"><div className="empty-icon"><Icon size={26} /></div><StatusPill tone="amber">Integration pending</StatusPill><h2>{meta.note}</h2><p>{meta.detail}</p>{kind === "documents" && <div className="empty-meta"><span><FileText size={14} /> PDF + web sources planned</span><span><ShieldCheck size={14} /> Provenance required</span></div>}{kind === "graph" && <div className="empty-meta"><span><GitBranch size={14} /> RDFLib + SPARQL</span><span><Search size={14} /> Query exploration</span></div>}{kind === "activity" && <div className="empty-meta"><span><Workflow size={14} /> LangGraph traces</span><span><CheckCircle2 size={14} /> Human confirmation</span></div>}{kind === "evaluation" && <div className="empty-meta"><span><ArrowDownRight size={14} /> Recall@5 · MRR</span><span><ShieldCheck size={14} /> Faithfulness checks</span></div>}</section></div>;
}

export const DocumentsPage = () => <PlaceholderPage kind="documents" />;
export const KnowledgeGraphPage = () => <PlaceholderPage kind="graph" />;
export const ActivityPage = () => <PlaceholderPage kind="activity" />;
export const EvaluationPage = () => <PlaceholderPage kind="evaluation" />;
export const SettingsPage = () => <PlaceholderPage kind="settings" />;
