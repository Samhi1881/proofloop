'use client';

import { BookOpenCheck } from 'lucide-react';

type ClassroomEvidence = {
  passage_id: string;
  title: string;
  source_url: string;
  text: string;
  nli_signal?: { label: string; explanation: string };
};

type ClassroomClaim = {
  claim_id: string;
  claim_text: string;
  verification_id: string;
  verdict: string;
  rationale: string;
  confidence: number | null;
  review_status?: string;
  evidence?: ClassroomEvidence[];
};

type MeenaWorkspaceProps = {
  claims: ClassroomClaim[];
  teacherSearch: string;
  teacherFilter: string;
  onSearchChange: (value: string) => void;
  onFilterChange: (value: string) => void;
  onNotice: (message: string) => void;
};

export default function MeenaWorkspace({
  claims,
  teacherSearch,
  teacherFilter,
  onSearchChange,
  onFilterChange,
  onNotice,
}: MeenaWorkspaceProps) {
  const reviewedClaims = claims
    .filter(claim => ['CONFIRMED', 'OVERTURNED'].includes(claim.review_status ?? ''))
    .filter(claim => teacherFilter === 'ALL' || claim.review_status === teacherFilter)
    .filter(claim => (
      claim.claim_text + ' ' + (claim.rationale ?? ' ') + ' ' +
      (claim.evidence ?? []).map(item => item.title + ' ' + item.text).join(' ')
    ).toLowerCase().includes(teacherSearch.toLowerCase()));

  return (
      <div id="persona-top" className="space-y-6">
                <section className="rounded-3xl border border-amber-200/15 bg-gradient-to-br from-[#30271b] to-[#101e30] p-8">
                  <span className="text-[10px] font-semibold uppercase tracking-[.24em] text-amber-200">Meena's teaching studio</span>
                  <h2 className="mt-4 text-3xl font-semibold">Teach from evidence, <span className="text-amber-200">not assumptions.</span></h2>
                  <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-300">Build classroom discussions from claims that a human reviewer has actually adjudicated. Every case keeps the machine assessment, human decision and retrieved source material visible.</p>
                  <div className="mt-6 grid gap-3 sm:grid-cols-3">
                    <div className="rounded-xl border border-white/10 bg-black/10 p-4"><p className="text-xs text-slate-400">Adjudicated cases</p><p className="mt-2 text-2xl font-semibold">{claims.filter(c=>['CONFIRMED','OVERTURNED'].includes(c.review_status??'')).length}</p></div>
                    <div className="rounded-xl border border-white/10 bg-black/10 p-4"><p className="text-xs text-slate-400">Human-confirmed failures</p><p className="mt-2 text-2xl font-semibold">{claims.filter(c=>c.review_status==='CONFIRMED').length}</p></div>
                    <div className="rounded-xl border border-white/10 bg-black/10 p-4"><p className="text-xs text-slate-400">Human-overturned flags</p><p className="mt-2 text-2xl font-semibold">{claims.filter(c=>c.review_status==='OVERTURNED').length}</p></div>
                  </div>
                </section>
                <section id="persona-secondary" className="scroll-mt-24 rounded-2xl border border-white/[.08] bg-[#101e30] p-6">
                  <div className="flex flex-wrap items-end justify-between gap-3"><div><h3 className="font-semibold">Classroom case library</h3><p className="mt-1 text-xs text-slate-400">Only CONFIRMED and OVERTURNED human decisions appear here. Pending and unclear cases are excluded.</p></div><span className="text-[10px] text-amber-200">Human-adjudicated only</span></div>
                  <div className="mt-5 grid gap-3 sm:grid-cols-[1fr_220px]">
                    <input value={teacherSearch} onChange={e=>setTeacherSearch(e.target.value)} placeholder="Search claim or evidence…" className="rounded-xl border border-white/10 bg-[#0b1828] px-3 py-3 text-xs text-slate-200 outline-none focus:border-amber-200/40"/>
                    <select value={teacherFilter} onChange={e=>setTeacherFilter(e.target.value)} className="rounded-xl border border-white/10 bg-[#0b1828] px-3 py-3 text-xs text-slate-200"><option value="ALL">All adjudicated cases</option><option value="CONFIRMED">Confirmed failures</option><option value="OVERTURNED">Overturned model flags</option></select>
                  </div>
                  {claims.filter(c=>['CONFIRMED','OVERTURNED'].includes(c.review_status??'')).filter(c=>teacherFilter==='ALL'||c.review_status===teacherFilter).filter(c=>(c.claim_text+' '+(c.rationale??' ')+' '+(c.evidence??[]).map(e=>e.title+' '+e.text).join(' ')).toLowerCase().includes(teacherSearch.toLowerCase())).length===0 ? <div className="mt-6 rounded-xl border border-dashed border-white/10 p-8 text-center"><BookOpenCheck className="mx-auto text-slate-500" size={24}/><p className="mt-3 text-sm">No matching reviewed cases</p><p className="mt-1 text-xs text-slate-500">Cases appear after a reviewer records CONFIRMED or OVERTURNED. Try another filter or review claims in Ananya's workspace.</p></div> : claims.filter(c=>['CONFIRMED','OVERTURNED'].includes(c.review_status??'')).filter(c=>teacherFilter==='ALL'||c.review_status===teacherFilter).filter(c=>(c.claim_text+' '+(c.rationale??' ')+' '+(c.evidence??[]).map(e=>e.title+' '+e.text).join(' ')).toLowerCase().includes(teacherSearch.toLowerCase())).map((claim,index)=><article key={claim.verification_id} className="mt-4 rounded-xl border border-white/[.07] bg-[#0b1828] p-5">
                    <div className="flex flex-wrap items-center justify-between gap-2"><span className="text-[10px] uppercase tracking-wider text-slate-500">Case {index+1} · {claim.claim_id}</span><span className={claim.review_status==='CONFIRMED'?'rounded-md bg-rose-400/10 px-2 py-1 text-[10px] text-rose-200':'rounded-md bg-teal-400/10 px-2 py-1 text-[10px] text-teal-200'}>Human decision: {claim.review_status}</span></div>
                    <h4 className="mt-3 text-sm font-semibold leading-6 text-slate-100">{claim.claim_text}</h4>
                    <div className="mt-3 grid gap-3 md:grid-cols-2"><div className="rounded-lg border border-white/[.06] p-3"><p className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">Machine assessment</p><p className="mt-2 text-xs text-slate-300">{claim.verdict.replaceAll('_',' ')}{claim.confidence!==null?` · confidence ${(claim.confidence*100).toFixed(0)}%`:''}</p><p className="mt-2 text-xs leading-5 text-slate-400">{claim.rationale||'No machine rationale was recorded.'}</p></div>
                      <div className="rounded-lg border border-amber-200/10 bg-amber-200/[.03] p-3"><p className="text-[10px] font-semibold uppercase tracking-wider text-amber-200">Teaching takeaway</p><p className="mt-2 text-xs leading-5 text-slate-300">{claim.review_status==='CONFIRMED'?'A human reviewer confirmed this claim as a failure. Ask learners to identify the unsupported or incorrect part, then compare it with the cited evidence.':'A human reviewer overturned the machine flag. Use this case to discuss why automated verification can misclassify a claim and why evidence must be read in context.'}</p></div></div>
                    <div className="mt-4"><p className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">Evidence attached to this review</p>{claim.evidence?.length ? claim.evidence.map(source=><div key={source.passage_id} className="mt-2 rounded-lg border border-white/[.06] p-3"><p className="text-[11px] font-semibold text-teal-200">{source.title}</p><p className="mt-1 text-xs leading-5 text-slate-300">{source.text}</p>{source.nli_signal && <div className="mt-2 rounded-md border border-violet-300/15 bg-violet-300/[.04] px-2 py-1.5"><p className="text-[9px] font-semibold uppercase tracking-wider text-violet-200">Auxiliary NLI signal · {source.nli_signal.label.replaceAll('_',' ')}</p><p className="mt-1 text-[10px] leading-4 text-slate-400">{source.nli_signal.explanation}</p></div>}{source.source_url&&<a href={source.source_url} target="_blank" rel="noreferrer" className="mt-2 inline-block text-[10px] text-teal-300 underline">Open source</a>}</div>) : <p className="mt-2 rounded-lg border border-amber-200/10 p-3 text-xs text-amber-100">No retrieved evidence was attached. Use this case to discuss evidence gaps, not as a fact established by a source.</p>}</div>
                    <button onClick={()=>navigator.clipboard.writeText(['ProofLoop classroom case','Claim: '+claim.claim_text,'Human decision: '+claim.review_status,'Machine assessment: '+claim.verdict,'Rationale: '+claim.rationale,'Teaching takeaway: '+(claim.review_status==='CONFIRMED'?'Human reviewer confirmed a failure; compare the claim with the evidence.':'Human reviewer overturned the machine flag; discuss contextual misclassification.'),'Evidence: '+(claim.evidence??[]).map(e=>e.title+' — '+e.source_url+' — '+e.text).join(' | ')].join(String.fromCharCode(10))).then(()=>setNotice('Classroom case copied.')).catch(()=>setNotice('Could not copy this case in the current browser.'))} className="mt-4 rounded-lg border border-amber-200/20 px-3 py-2 text-[10px] font-medium text-amber-100 hover:bg-amber-200/5">Copy classroom case</button>
                  </article>)}
                </section>
                <p className="text-[10px] leading-5 text-slate-500">Teaching takeaways are rule-based prompts derived from the recorded human decision. They are not independently verified lesson content. Inspect the cited evidence before using a case in class.</p>
              </div>}
  );
}
