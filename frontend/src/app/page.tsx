'use client';

import { useEffect, useState } from 'react';
import { Activity, ArrowUpRight, BadgeCheck, BookOpenCheck, ChevronDown, CircleHelp, FlaskConical, Gauge, Globe2, LayoutDashboard, ListChecks, Plus, Search, ShieldAlert, ShieldCheck, SlidersHorizontal, Sparkles, Workflow } from 'lucide-react';

const personas = [
  { id: 'ananya', name: 'Ananya', role: 'Student', tagline: 'Can I trust this answer?', description: 'Understand an AI answer, inspect its evidence, and learn when it may be wrong.', focus: 'Plain-language verification', icon: BookOpenCheck },
  { id: 'ravi', name: 'Ravi', role: 'Language Reviewer', tagline: 'Is the meaning correct?', description: 'Compare native-script, Romanized and code-mixed inputs before confirming meaning.', focus: 'Language and semantic review', icon: Globe2 },
  { id: 'farah', name: 'Farah', role: 'Developer', tagline: 'Where does my model fail?', description: 'Inspect failure patterns, reproduce issues and compare model behaviour.', focus: 'Debugging and model insights', icon: Workflow },
  { id: 'meena', name: 'Meena', role: 'Teacher', tagline: 'What should students learn?', description: 'Explore reviewed examples and turn trustworthy findings into learning moments.', focus: 'Classroom-ready explanations', icon: BookOpenCheck },
];

const navigation = [
  { label: 'Overview', icon: LayoutDashboard },
  { label: 'New experiment', icon: Plus },
  { label: 'Adversarial lab', icon: FlaskConical },
  { label: 'Claim verification', icon: BadgeCheck },
  { label: 'Evidence explorer', icon: BookOpenCheck },
  { label: 'Human review', icon: ListChecks },
  { label: 'Failure cards', icon: ShieldAlert },
  { label: 'Benchmarks', icon: Gauge },
  { label: 'Language coverage', icon: Globe2 },
];



export default function Home() {
  const [active, setActive] = useState('Overview');
  const [persona, setPersona] = useState('');
  const [showPersonaPicker, setShowPersonaPicker] = useState(false);
  const [showCreate, setShowCreate] = useState(false);
  const [experimentName, setExperimentName] = useState('');
  const [language, setLanguage] = useState('English');
  const [writingFormat, setWritingFormat] = useState('native');
  const [matrixVariants, setMatrixVariants] = useState<Array<{id:string;language_name:string;writing_format:string;question_text:string;semantic_equivalence_status:string}>>([]);
  const [languageRegistry, setLanguageRegistry] = useState<Array<{name:string;code:string;script:string;sarvam_translate:boolean;sarvam_105b:boolean;proofloop_status:string}>>([]);
  const [notice, setNotice] = useState('');
  const [experiments, setExperiments] = useState<Array<{id:string;name:string;status:string;created_at:string;run_count?:number}>>([]);
  const [apiOnline, setApiOnline] = useState(false);
  const [providerConfigured, setProviderConfigured] = useState(false);
  const [createdExperimentId, setCreatedExperimentId] = useState('');
  const [questions, setQuestions] = useState<Array<{id:string;question_text:string;challenge_type:string;difficulty:string;status:string}>>([]);
  const [busy, setBusy] = useState(false);
  const [runSummary, setRunSummary] = useState('');
  const [claims, setClaims] = useState<Array<{claim_id:string;claim_text:string;verification_id:string;verdict:string;rationale:string;confidence:number|null;evidence?:Array<{passage_id:string;title:string;source_url:string;text:string;score:number}>}>>([]);
  const [failureCards, setFailureCards] = useState<Array<{id:string;claim_text:string;status:string;original_response:string}>>([]);
  const [evidenceTitle, setEvidenceTitle] = useState('');
  const [evidenceText, setEvidenceText] = useState('');
  const [evidenceUrl, setEvidenceUrl] = useState('');
  const [correctionDraft, setCorrectionDraft] = useState<{id:string;response:string}|null>(null);
  const [retestResult, setRetestResult] = useState('');

  useEffect(() => {
    const savedPersona = window.localStorage.getItem('proofloop-persona');
    if (savedPersona && personas.some(item => item.id === savedPersona)) setPersona(savedPersona);
    else setShowPersonaPicker(true);
    fetch('http://localhost:8000/api/v1/languages').then(r => r.ok ? r.json() : {items:[]}).then(data => setLanguageRegistry(data.items ?? [])).catch(() => setLanguageRegistry([]));
    fetch('http://localhost:8000/api/v1/experiments')
      .then(response => { if (!response.ok) throw new Error('API unavailable'); return response.json(); })
      .then(async data => {
        const items = data.items ?? [];
        setExperiments(items); setApiOnline(true);
        const claimGroups = await Promise.all(items.map((item: {id:string}) => fetch(`http://localhost:8000/api/v1/experiments/${item.id}/claims`).then(r => r.ok ? r.json() : {items:[]}).catch(() => ({items:[]}))));
        setClaims(claimGroups.flatMap(group => group.items ?? []).map((item: any) => ({
          claim_id: item.id, claim_text: item.claim_text, verification_id: item.verification_id,
          verdict: item.verdict ?? 'PENDING', rationale: item.rationale ?? '', confidence: item.confidence ?? null, evidence: item.evidence ?? []
        })).filter((item: any) => item.verification_id));
      })
      .catch(() => setApiOnline(false));
    fetch('http://localhost:8000/api/v1/failure-cards').then(r => r.json()).then(d => setFailureCards(d.items ?? [])).catch(() => {});
    fetch('http://localhost:8000/api/v1/providers/status')
      .then(response => response.json())
      .then(data => setProviderConfigured(Boolean(data.configured)))
      .catch(() => setProviderConfigured(false));
  }, []);

  function choosePersona(id: string) {\n    setPersona(id);\n    window.localStorage.setItem('proofloop-persona', id);\n    setShowPersonaPicker(false);\n    const selected = personas.find(item => item.id === id);\n    setActive(selected?.id === 'ravi' ? 'Human review' : selected?.id === 'farah' ? 'Benchmarks' : 'Overview');\n  }\n\n  async function generateQuestions() {
    if (!createdExperimentId) return;
    setBusy(true); setNotice('Generating questions with the configured provider…');
    try {
      const response = await fetch(`http://localhost:8000/api/v1/experiments/${createdExperimentId}/questions/generate`, { method: 'POST' });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Question generation failed');
      setQuestions(data.items ?? []);
      setNotice(`Generated ${data.count} questions using ${data.model}. Review each question before approving it.`);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Question generation failed.');
    } finally { setBusy(false); }
  }


  async function createLanguageMatrix(question: typeof questions[number]) {
    setBusy(true);
    try {
      const response = await fetch("http://localhost:8000/api/v1/experiments/" + createdExperimentId + "/matrix", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question_id: question.id, language_codes: ["hi-IN", "kn-IN"], formats: ["native", "romanized", "code_mixed"] })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Matrix generation failed");
      setMatrixVariants(current => current.concat(data.items || []));
      setNotice("Generated " + data.count + " draft variants. Fluent-speaker review is required before comparison.");
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Matrix generation failed.");
    } finally { setBusy(false); }
  }

  async function approveQuestion(question: typeof questions[number]) {
    try {
      const response = await fetch(`http://localhost:8000/api/v1/experiments/${createdExperimentId}/questions/${question.id}`, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question_text: question.question_text, approved: question.status !== 'APPROVED' }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Could not update question');
      setQuestions(current => current.map(item => item.id === question.id ? { ...item, status: data.status } : item));
    } catch (error) { setNotice(error instanceof Error ? error.message : 'Could not update question.'); }
  }

  async function runApprovedQuestions() {
    if (!createdExperimentId) return;
    setBusy(true); setNotice('Running approved questions against the target model…');
    try {
      const response = await fetch(`http://localhost:8000/api/v1/experiments/${createdExperimentId}/run`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({}) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Model run failed');
      setRunSummary(`${data.succeeded} successful · ${data.failed} failed · ${data.count} total runs`);
      for (const run of data.items ?? []) { if (run.status === 'SUCCEEDED') { try { await verifyRun(run.id); } catch (error) { setNotice(error instanceof Error ? error.message : 'Claim extraction failed.'); } } }
      const refreshed = await fetch('http://localhost:8000/api/v1/experiments');
      if (refreshed.ok) { const latest = await refreshed.json(); setExperiments(latest.items ?? []); }
      setNotice('Model responses processed. Claims without matching evidence are explicitly marked insufficient and need human review.');
    } catch (error) { setNotice(error instanceof Error ? error.message : 'Model run failed.'); }
    finally { setBusy(false); }
  }

  async function addEvidence() {
    if (!evidenceTitle.trim() || evidenceText.trim().length < 30) { setNotice('Add a title and at least 30 characters of source text.'); return; }
    setBusy(true);
    try {
      const response = await fetch('http://localhost:8000/api/v1/evidence', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ title: evidenceTitle, text: evidenceText, source_url: evidenceUrl, language: 'unknown', source_type: 'user_provided' }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Evidence import failed');
      setNotice(`Evidence source saved (${data.passage_count} passages).`);
      setEvidenceTitle(''); setEvidenceText(''); setEvidenceUrl('');
    } catch (error) { setNotice(error instanceof Error ? error.message : 'Evidence import failed.'); }
    finally { setBusy(false); }
  }

  async function verifyRun(runId: string) {
    const response = await fetch(`http://localhost:8000/api/v1/model-runs/${runId}/verify`, { method: 'POST' });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || 'Claim verification failed');
    setClaims(current => [...current, ...(data.claims ?? [])]);
  }

  async function reviewClaim(claim: typeof claims[number], decision: string) {
    try {
      const response = await fetch(`http://localhost:8000/api/v1/verifications/${claim.verification_id}/review`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ decision, reviewer_label: 'workspace-reviewer' }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Review failed');
      setNotice(data.failure_card_id ? `Human-confirmed failure created: ${data.failure_card_id}` : `Review recorded: ${decision}`);
      const cards = await fetch('http://localhost:8000/api/v1/failure-cards');
      if (cards.ok) { const latest = await cards.json(); setFailureCards(latest.items ?? []); }
    } catch (error) { setNotice(error instanceof Error ? error.message : 'Review failed.'); }
  }

  async function correctCard(cardId: string) {
    try {
      const response = await fetch(`http://localhost:8000/api/v1/failure-cards/${cardId}/correct`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({}) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Correction failed');
      setCorrectionDraft({ id: data.correction_id, response: data.corrected_response });
      setNotice(`Correction drafted: ${data.correction_id}. Review it before independent retesting.`);
    } catch (error) { setNotice(error instanceof Error ? error.message : 'Correction failed.'); }
  }

  async function retestCorrection() {
    if (!correctionDraft) return;
    setBusy(true);
    try {
      const response = await fetch(`http://localhost:8000/api/v1/corrections/${correctionDraft.id}/retest`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({}) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Retest failed');
      setRetestResult(`Independent retest: ${data.verdict}. ${data.rationale}`);
      const cards = await fetch('http://localhost:8000/api/v1/failure-cards');
      if (cards.ok) { const latest = await cards.json(); setFailureCards(latest.items ?? []); }
    } catch (error) { setNotice(error instanceof Error ? error.message : 'Retest failed.'); }
    finally { setBusy(false); }
  }

  const metrics = [
    { label: 'Experiments', value: String(experiments.length), note: 'Persisted configurations', icon: FlaskConical },
    { label: 'Responses tested', value: String(experiments.reduce((total, item) => total + (item.run_count ?? 0), 0)), note: 'Persisted model runs', icon: Activity },
    { label: 'Claims verified', value: String(claims.length), note: 'Persisted claim verifications', icon: BadgeCheck },
    { label: 'Confirmed failures', value: String(failureCards.length), note: 'Human-confirmed only', icon: ShieldAlert },
  ];

  async function startExperiment() {
    if (!experimentName.trim()) { setNotice('Enter an experiment name to continue.'); return; }
    setNotice('Saving experiment…');
    try {
      const response = await fetch('http://localhost:8000/api/v1/experiments', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: experimentName.trim(), language_profile: `${language} · ${writingFormat}`, question_count: 5, repetitions: 3 }),
      });
      if (!response.ok) throw new Error(await response.text() || 'API request failed');
      const record = await response.json();
      setExperiments(current => [record, ...current]);
      setCreatedExperimentId(record.id);
      setNotice(`Saved ${record.id}. Generate questions for review below.`);
    } catch (error) {
      setNotice(error instanceof Error ? `Could not save: ${error.message}. Start the backend at localhost:8000.` : 'Could not save experiment.');
    }
  }

  return <main className="min-h-screen bg-[#081321] text-slate-100">
    <aside className="fixed inset-y-0 left-0 hidden w-[250px] border-r border-white/[0.07] bg-[#0b1828] px-5 py-6 lg:flex lg:flex-col">
      <div className="mb-10 flex items-center gap-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-700 to-teal-400 text-white"><ShieldCheck size={25}/></div>
        <div><div className="text-[21px] font-bold tracking-tight">Proof<span className="text-teal-400">Loop</span></div><div className="text-[10px] tracking-[.24em] text-slate-500">CATCH. VERIFY. CORRECT.</div></div>
      </div>
      <div className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[.2em] text-slate-500">Workspace</div>
      <nav className="space-y-1">{navigation.map(({label, icon: Icon}) => <button key={label} disabled={label !== 'Overview' && label !== 'New experiment' && label !== 'Language coverage'} onClick={() => { setActive(label); setShowCreate(label === 'New experiment'); }} className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-[13px] transition ${active === label ? 'bg-teal-400/10 text-teal-300 ring-1 ring-teal-400/20' : 'text-slate-400 hover:bg-white/[.04] hover:text-slate-100'} disabled:cursor-not-allowed disabled:opacity-40`}><Icon size={17}/>{label}{label !== 'Overview' && label !== 'New experiment' && <span className="ml-auto text-[9px] uppercase tracking-wider">Planned</span>}</button>)}</nav>
      <div className="mt-auto rounded-2xl border border-teal-400/15 bg-teal-400/[.06] p-4"><div className="mb-2 flex items-center gap-2 text-sm font-semibold text-teal-200"><Sparkles size={15}/> Research mode</div><p className="text-xs leading-5 text-slate-400">Metrics remain blank until real experiment records exist. Demo data will never be mixed with measured results.</p></div>
      <div className="mt-5 flex items-center gap-2 border-t border-white/[.07] pt-4 text-xs text-slate-500"><div className="h-2 w-2 rounded-full bg-amber-400"/> {apiOnline ? 'API connected · SQLite registry' : 'API offline · start backend'}</div>
    </aside>

    <section className="lg:pl-[250px]">
      <header className="sticky top-0 z-10 flex h-[76px] items-center justify-between border-b border-white/[.07] bg-[#081321]/90 px-5 backdrop-blur-xl md:px-9">
        <div><div className="text-xs text-slate-500">Workspace / {active}</div><h1 className="mt-1 text-lg font-semibold">{active}</h1></div>
        <div className="flex items-center gap-3"><button onClick={() => setShowPersonaPicker(true)} className="hidden items-center gap-2 rounded-xl border border-white/10 px-3 py-2 text-xs text-slate-300 sm:flex">{personas.find(item => item.id === persona)?.name ?? 'Choose persona'} · Switch view</button><button className="hidden items-center gap-2 rounded-xl border border-white/10 px-3 py-2 text-xs text-slate-400 sm:flex"><Search size={14}/> Search workspace</button><button onClick={() => {setActive('New experiment');setShowCreate(true);}} className="flex items-center gap-2 rounded-xl bg-teal-400 px-4 py-2.5 text-xs font-bold text-[#05201f] hover:bg-teal-300"><Plus size={15}/> New experiment</button><button aria-label="Workspace options" className="rounded-xl border border-white/10 p-2 text-slate-400"><SlidersHorizontal size={16}/></button></div>
      </header>

      <div className="mx-auto max-w-[1440px] px-5 py-8 md:px-9">
        <div className="mb-8 flex flex-col justify-between gap-4 xl:flex-row xl:items-end"><div><div className="mb-3 inline-flex items-center gap-2 rounded-full border border-teal-400/20 bg-teal-400/[.07] px-3 py-1.5 text-[11px] font-medium text-teal-300"><span className="h-1.5 w-1.5 rounded-full bg-teal-300"/> Reliability workspace</div><h2 className="text-3xl font-semibold tracking-tight md:text-[34px]">{persona ? `Welcome, ${personas.find(item => item.id === persona)?.name}.` : 'Make every answer'} <span className="text-teal-300">{persona ? personas.find(item => item.id === persona)?.role : 'prove itself.'}</span></h2><p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">{persona ? personas.find(item => item.id === persona)?.description : 'Stress-test AI responses, inspect atomic claims, and verify them against independent evidence — across the languages people actually use.'}</p></div><div className="flex items-center gap-2 text-xs text-slate-500"><span className="rounded-lg border border-white/10 px-3 py-2">Data status: <b className={`font-medium ${experiments.length ? 'text-teal-300' : 'text-amber-300'}`}>{experiments.length ? `${experiments.length} experiment${experiments.length===1?'':'s'} recorded` : 'No experiments yet'}</b></span><button className="rounded-lg border border-white/10 p-2"><ChevronDown size={15}/></button></div></div>

        <div className="grid gap-4 sm:grid-cols-2 2xl:grid-cols-4">{metrics.map(({label,value,note,icon:Icon}) => <div key={label} className="rounded-2xl border border-white/[.08] bg-[#101e30] p-5"><div className="flex items-center justify-between"><span className="text-xs text-slate-400">{label}</span><span className="rounded-xl bg-white/[.05] p-2 text-teal-300"><Icon size={17}/></span></div><div className="mt-5 text-3xl font-semibold tracking-tight">{value}</div><div className="mt-1 text-[11px] text-slate-500">{note}</div></div>)}</div>

        <div className="mt-6 grid gap-5 xl:grid-cols-[1.55fr_1fr]">
          <div className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6"><div className="flex items-center justify-between"><div><h3 className="font-semibold">Your first reliability experiment</h3><p className="mt-1 text-xs text-slate-400">Start with five adversarial questions and review them before execution.</p></div><span className="rounded-lg border border-white/10 p-2 text-slate-400"><Workflow size={17}/></span></div>
            <div className="mt-7 grid gap-3 md:grid-cols-5">{['BREAK','VERIFY','CONFIRM','FIX','RE-MEASURE'].map((step,i)=><div key={step} className="relative rounded-xl border border-white/[.07] bg-[#0b1828] p-3"><div className="mb-3 text-[10px] text-slate-500">0{i+1}</div><div className="text-xs font-semibold tracking-wide text-slate-200">{step}</div>{i<4&&<div className="absolute -right-2 top-1/2 z-[1] hidden h-3 w-3 -translate-y-1/2 rotate-45 border-r border-t border-white/20 bg-[#101e30] md:block"/>}</div>)}</div>
            <button onClick={() => {setActive('New experiment');setShowCreate(true);}} className="mt-6 flex w-full items-center justify-center gap-2 rounded-xl bg-teal-400 py-3 text-sm font-bold text-[#05201f] hover:bg-teal-300"><Plus size={16}/> Configure first experiment</button>
          </div>
          <div className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6"><div className="flex items-center justify-between"><h3 className="font-semibold">Language support registry</h3><Globe2 size={18} className="text-teal-300"/></div><p className="mt-2 text-xs leading-5 text-slate-400">Language combinations are tracked by capability and evaluation status — not broad unsupported claims.</p><div className="mt-4 flex items-center justify-between"><span className="text-2xl font-semibold text-slate-100">{languageRegistry.length || 23}</span><span className="text-[10px] text-amber-300">All entries not yet evaluated</span></div><div className="mt-3 grid grid-cols-2 gap-2">{languageRegistry.slice(0,8).map(item=><div key={item.code} className="rounded-lg border border-white/[.06] bg-[#0b1828] px-2.5 py-2"><div className="text-[11px] text-slate-200">{item.name}</div><div className="mt-1 text-[9px] text-slate-500">{item.code} · Not tested</div></div>)}</div><div className="mt-3 text-[10px] leading-4 text-slate-500">Includes English and 22 Indian languages. Provider coverage and ProofLoop validation are tracked separately.</div><button onClick={() => setNotice('Full language registry: GET /api/v1/languages. All 23 entries are currently marked NOT_TESTED until real reviewed experiments exist.')} className="mt-4 flex items-center gap-1 text-xs text-teal-300 hover:text-teal-200">Registry status <ArrowUpRight size={13}/></button></div>
        </div>

        <div className="mt-5 grid gap-5 xl:grid-cols-2"><div className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6"><div className="flex items-center justify-between"><h3 className="font-semibold">Recent experiments</h3><span className="text-[10px] text-slate-500">LIVE RECORDS</span></div>{experiments.length === 0 ? <div className="mt-8 flex flex-col items-center py-5 text-center"><div className="rounded-2xl border border-white/10 bg-[#0b1828] p-4 text-slate-500"><FlaskConical size={23}/></div><p className="mt-4 text-sm font-medium">No experiments recorded</p><p className="mt-1 max-w-xs text-xs leading-5 text-slate-500">Saved experiment configurations will appear here. Model runs are a separate stage.</p></div> : <div className="mt-5 space-y-3">{experiments.slice(0,5).map(item=><div key={item.id} className="flex items-center justify-between rounded-xl border border-white/[.06] bg-[#0b1828] p-3"><div><p className="text-xs font-medium">{item.name}</p><p className="mt-1 text-[10px] text-slate-500">{item.id} · {new Date(item.created_at).toLocaleString()}</p></div><span className="rounded-md bg-amber-400/10 px-2 py-1 text-[10px] text-amber-300">{item.status}</span></div>)}</div>}</div><div className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6"><div className="flex items-center justify-between"><h3 className="font-semibold">Failure cards</h3><ShieldAlert size={17} className="text-slate-500"/></div><div className="mt-8 flex flex-col items-center py-5 text-center"><div className="rounded-2xl border border-white/10 bg-[#0b1828] p-4 text-slate-500"><ShieldCheck size={23}/></div><p className="mt-4 text-sm font-medium">No confirmed failures yet</p><p className="mt-1 max-w-xs text-xs leading-5 text-slate-500">Only human-confirmed failures become confirmed Failure Cards. Machine flags remain provisional.</p></div></div></div>
        <div className="mt-5 grid gap-5 xl:grid-cols-2">
          <section className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6">
            <h3 className="font-semibold">Evidence library</h3><p className="mt-1 text-xs leading-5 text-slate-400">Add source text that your team is authorised to use. ProofLoop stores passages and retrieves them with transparent BM25 ranking.</p>
            <input value={evidenceTitle} onChange={e=>setEvidenceTitle(e.target.value)} placeholder="Source title" className="mt-4 w-full rounded-lg border border-white/10 bg-[#0b1828] px-3 py-2.5 text-xs"/>
            <input value={evidenceUrl} onChange={e=>setEvidenceUrl(e.target.value)} placeholder="Source URL (optional)" className="mt-2 w-full rounded-lg border border-white/10 bg-[#0b1828] px-3 py-2.5 text-xs"/>
            <textarea value={evidenceText} onChange={e=>setEvidenceText(e.target.value)} placeholder="Paste the source text (minimum 30 characters)" rows={5} className="mt-2 w-full rounded-lg border border-white/10 bg-[#0b1828] px-3 py-2.5 text-xs"/>
            <button disabled={busy} onClick={addEvidence} className="mt-3 rounded-lg bg-teal-400 px-4 py-2.5 text-xs font-bold text-[#05201f] disabled:opacity-40">Add evidence source</button>
          </section>
          <section className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6">
            <h3 className="font-semibold">Claim review queue</h3><p className="mt-1 text-xs text-slate-400">Model verdicts are provisional. Human decisions are recorded separately.</p>
            {claims.length===0 ? <p className="mt-6 text-xs text-slate-500">No extracted claims yet. Run an experiment after adding relevant evidence.</p> : claims.map(claim=><div key={claim.verification_id} className="mt-3 rounded-xl border border-white/10 bg-[#0b1828] p-3"><div className="text-xs leading-5">{claim.claim_text}</div><div className="mt-2 text-[10px] text-amber-300">{claim.verdict} · {claim.confidence===null?'confidence unavailable':`${Math.round(claim.confidence*100)}% model confidence`}</div><p className="mt-1 text-[11px] leading-5 text-slate-400">{claim.rationale}</p>{claim.evidence?.map(source=><div key={source.passage_id} className="mt-2 rounded-lg border border-white/[.07] bg-white/[.03] p-2"><div className="text-[10px] font-semibold text-teal-200">{source.title} · BM25 {source.score.toFixed(3)}</div>{source.source_url&&<div className="mt-1 break-all text-[10px] text-slate-500">{source.source_url}</div>}<p className="mt-1 text-[10px] leading-5 text-slate-300">{source.text}</p></div>)}<div className="mt-3 flex flex-wrap gap-2"><button onClick={()=>reviewClaim(claim,'CONFIRMED')} className="rounded-md bg-rose-500/15 px-2.5 py-1.5 text-[10px] text-rose-200">Confirm failure</button><button onClick={()=>reviewClaim(claim,'OVERTURNED')} className="rounded-md border border-white/10 px-2.5 py-1.5 text-[10px] text-slate-300">Overturn</button><button onClick={()=>reviewClaim(claim,'UNCLEAR')} className="rounded-md border border-white/10 px-2.5 py-1.5 text-[10px] text-slate-300">Unclear</button></div></div>)}
          </section>
        </div>
        {correctionDraft && <section className="mt-5 rounded-2xl border border-teal-400/20 bg-[#101e30] p-6"><h3 className="font-semibold">Correction review · {correctionDraft.id}</h3><p className="mt-3 whitespace-pre-wrap text-xs leading-6 text-slate-300">{correctionDraft.response}</p><button disabled={busy} onClick={retestCorrection} className="mt-4 rounded-lg bg-teal-400 px-4 py-2.5 text-xs font-bold text-[#05201f] disabled:opacity-40">Independently retest this correction</button>{retestResult&&<p className="mt-3 text-xs text-teal-200">{retestResult}</p>}</section>}
        <section className="mt-5 rounded-2xl border border-white/[.08] bg-[#101e30] p-6">
          <h3 className="font-semibold">Confirmed Failure Cards</h3>
          {failureCards.length===0 ? <p className="mt-4 text-xs text-slate-500">Failure Cards appear only after a human reviewer confirms a contradicted claim.</p> : failureCards.map(card=><div key={card.id} className="mt-3 flex flex-col justify-between gap-3 rounded-xl border border-white/10 bg-[#0b1828] p-4 md:flex-row md:items-center"><div><div className="text-xs font-semibold text-rose-200">{card.id} · {card.status}</div><p className="mt-1 text-xs text-slate-300">{card.claim_text}</p></div><button onClick={()=>correctCard(card.id)} className="rounded-lg bg-teal-400 px-3 py-2 text-xs font-bold text-[#05201f]">Draft evidence-based correction</button></div>)}
        </section>

        {active === 'Language coverage' && <section className="mt-6 rounded-2xl border border-white/[.08] bg-[#101e30] p-6"><div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end"><div><h2 className="text-xl font-semibold">Language and writing-format registry</h2><p className="mt-2 max-w-3xl text-xs leading-5 text-slate-400">All 23 entries are available for experiment configuration. Provider capability is not ProofLoop validation; every language remains NOT TESTED until human-reviewed records exist.</p></div><span className="rounded-lg border border-amber-400/20 bg-amber-400/[.06] px-3 py-2 text-[10px] text-amber-200">0 / 23 verified</span></div><div className="mt-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">{languageRegistry.map(item=><article key={item.code} className="rounded-xl border border-white/[.07] bg-[#0b1828] p-4"><div className="flex items-start justify-between gap-2"><div><h3 className="text-sm font-semibold">{item.name}</h3><p className="mt-1 text-[10px] text-slate-500">{item.code} · {item.script}</p></div><span className="rounded-md bg-amber-400/10 px-2 py-1 text-[9px] text-amber-200">NOT TESTED</span></div><div className="mt-3 space-y-1 text-[10px] text-slate-400"><p>Sarvam Translate: <b className="text-teal-200">{item.sarvam_translate ? 'Documented' : 'Not listed'}</b></p><p>Sarvam-105B: <b className="text-teal-200">{item.sarvam_105b ? 'Documented' : 'Not listed'}</b></p><p>Input formats: Native · Romanized · Code-mixed</p></div></article>)}</div><p className="mt-4 text-[10px] leading-5 text-slate-500">Sarvam-105B documented language coverage is 10 Indian languages plus English. Translation API coverage is broader. Neither is a substitute for ProofLoop's own human-reviewed factuality evaluation.</p></section>}

        {matrixVariants.length > 0 && <section className="mt-5 rounded-2xl border border-white/[.08] bg-[#101e30] p-6"><h3 className="font-semibold">Generated language variants</h3><p className="mt-2 text-xs text-slate-400">These are machine-generated drafts, not confirmed semantic equivalents. Fluent-speaker review is still required.</p>{matrixVariants.map(item=><div key={item.id} className="mt-3 rounded-xl border border-white/10 bg-[#0b1828] p-3"><div className="flex justify-between text-xs"><b>{item.language_name} · {item.writing_format}</b><span className="text-amber-300">{item.semantic_equivalence_status}</span></div><p className="mt-2 text-xs leading-5 text-slate-300">{item.question_text}</p></div>)}</section>}
        <footer className="mt-8 flex flex-col justify-between gap-2 border-t border-white/[.07] pt-5 text-[11px] text-slate-600 sm:flex-row"><span>ProofLoop · Research build · 0.1.0</span><span>Scientific integrity over impressive-looking numbers.</span></footer>
      </div>
    </section>

    {showPersonaPicker && <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-[#050b14]/90 p-4 backdrop-blur-xl"><div role="dialog" aria-modal="true" aria-labelledby="persona-title" className="my-auto w-full max-w-5xl rounded-3xl border border-white/10 bg-[#0d1b2d] p-6 shadow-2xl md:p-9"><div className="mx-auto max-w-2xl text-center"><div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-teal-400/10 text-teal-300"><Sparkles size={23}/></div><p className="text-[10px] font-semibold uppercase tracking-[.28em] text-teal-300">A workspace shaped around you</p><h2 id="persona-title" className="mt-3 text-3xl font-semibold tracking-tight md:text-4xl">How will you use <span className="text-teal-300">ProofLoop?</span></h2><p className="mt-3 text-sm leading-6 text-slate-400">Choose the perspective that best describes you. You can switch personas anytime; all roles use the same reliability engine.</p></div><div className="mt-8 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{personas.map(item => { const Icon=item.icon; return <button key={item.id} onClick={() => choosePersona(item.id)} className="group relative overflow-hidden rounded-2xl border border-white/10 bg-[#101f32] p-5 text-left transition duration-300 hover:-translate-y-1 hover:border-teal-300/40 hover:bg-[#14263b] hover:shadow-2xl focus-visible:outline-teal-300"><div className="absolute inset-x-0 top-0 h-24 bg-gradient-to-br from-teal-400/10 to-blue-400/5"/><div className="relative"><div className="flex items-center justify-between"><span className="flex h-11 w-11 items-center justify-center rounded-xl border border-white/10 bg-[#0b1828] text-teal-200"><Icon size={20}/></span><ArrowUpRight size={16} className="text-slate-600 transition group-hover:-translate-y-1 group-hover:translate-x-1 group-hover:text-teal-300"/></div><p className="mt-5 text-xl font-semibold">{item.name}</p><p className="mt-0.5 text-xs font-medium text-teal-300">{item.role}</p><p className="mt-4 text-sm font-medium text-slate-200">“{item.tagline}”</p><p className="mt-2 min-h-[76px] text-xs leading-5 text-slate-400">{item.description}</p><div className="mt-4 border-t border-white/[.07] pt-3 text-[10px] font-medium uppercase tracking-wider text-slate-500">{item.focus}</div></div></button>; })}</div><p className="mt-6 text-center text-[11px] text-slate-500">Personas are representative journeys, not real user profiles. Change your choice anytime from the top bar.</p></div></div>}
    {showCreate && <div className="fixed inset-0 z-30 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm" onMouseDown={e=>{if(e.target===e.currentTarget)setShowCreate(false);}}><div role="dialog" aria-modal="true" aria-labelledby="experiment-dialog-title" className="w-full max-w-lg rounded-2xl border border-white/10 bg-[#101e30] p-6 shadow-2xl"><div className="flex items-start justify-between"><div><h3 id="experiment-dialog-title" className="text-lg font-semibold">Configure an experiment</h3><p className="mt-1 text-xs text-slate-400">The first milestone begins with five reviewable questions.</p></div><button onClick={() => setShowCreate(false)} className="text-slate-400 hover:text-white">✕</button></div><label className="mt-6 block text-xs font-medium text-slate-300">Experiment name<input value={experimentName} onChange={e=>setExperimentName(e.target.value)} placeholder="e.g. Indic code-mix factuality pilot" className="mt-2 w-full rounded-xl border border-white/10 bg-[#0b1828] px-3 py-3 text-sm outline-none focus:border-teal-400"/></label><label className="mt-4 block text-xs font-medium text-slate-300">Input language<select value={language} onChange={e=>setLanguage(e.target.value)} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0b1828] px-3 py-3 text-sm outline-none focus:border-teal-400">{(languageRegistry.length ? languageRegistry : [{name:'English',code:'en-IN'}]).map(item=><option key={item.code} value={item.name}>{item.name} ({item.code})</option>)}</select></label><label className="mt-4 block text-xs font-medium text-slate-300">Writing format<select value={writingFormat} onChange={e=>setWritingFormat(e.target.value)} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0b1828] px-3 py-3 text-sm outline-none focus:border-teal-400"><option value="native">Native script</option><option value="romanized">Romanized</option><option value="code_mixed">Code-mixed</option></select></label><p className="mt-2 text-[10px] leading-4 text-slate-500">All languages and formats can be selected. Provider support and actual evaluation status are displayed separately; selecting a language does not imply validated accuracy.</p><div className="mt-4 rounded-xl border border-white/10 bg-[#0b1828] p-3 text-xs leading-5 text-slate-300">Provider status: <b className={providerConfigured ? 'text-teal-300' : 'text-amber-300'}>{providerConfigured ? 'Sarvam connected' : 'Not configured'}</b>. Provider credentials stay on the server; never place API keys in the browser.</div>{notice&&<p className="mt-3 text-xs text-slate-300">{notice}</p>}{createdExperimentId && <div className="mt-4 rounded-xl border border-teal-400/15 p-3"><div className="text-xs font-semibold text-teal-200">Experiment {createdExperimentId}</div><button disabled={busy || !providerConfigured} onClick={generateQuestions} className="mt-3 rounded-lg bg-teal-400 px-3 py-2 text-xs font-bold text-[#05201f] disabled:opacity-40">{busy ? 'Working…' : 'Generate five questions'}</button>{questions.map(question=><div key={question.id} className="mt-3 rounded-lg border border-white/10 bg-[#0b1828] p-3"><div className="text-xs leading-5">{question.question_text}</div><div className="mt-2 flex items-center justify-between"><span className="text-[10px] text-slate-500">{question.challenge_type} · {question.difficulty}</span><button onClick={()=>approveQuestion(question)} className="rounded-md border border-teal-400/20 px-2 py-1 text-[10px] text-teal-300">{question.status === 'APPROVED' ? 'Approved ✓' : 'Approve question'}</button>{question.status === 'APPROVED' && <button disabled={busy} onClick={()=>createLanguageMatrix(question)} className="rounded-md border border-blue-400/20 px-2 py-1 text-[10px] text-blue-200">Generate 6 language variants</button>}</div></div>)}{questions.length>0 && <button disabled={busy || !questions.some(q=>q.status==='APPROVED')} onClick={runApprovedQuestions} className="mt-3 w-full rounded-lg bg-blue-500 px-3 py-2.5 text-xs font-bold text-white disabled:opacity-40">Run approved questions × 3</button>}{runSummary&&<p className="mt-2 text-xs text-teal-300">{runSummary}</p>}</div>}<div className="mt-6 flex justify-end gap-2"><button onClick={()=>setShowCreate(false)} className="rounded-xl border border-white/10 px-4 py-2.5 text-xs text-slate-300">Close</button><button onClick={startExperiment} className="rounded-xl bg-teal-400 px-4 py-2.5 text-xs font-bold text-[#05201f]">Save configuration</button></div></div></div>}
  </main>;
}
