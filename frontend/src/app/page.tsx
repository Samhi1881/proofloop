'use client';

import { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import { Activity, ArrowUpRight, BadgeCheck, BookOpenCheck, ChevronDown, CircleHelp, FlaskConical, Gauge, Globe2, LayoutDashboard, ListChecks, Plus, Search, ShieldAlert, ShieldCheck, SlidersHorizontal, Sparkles, Workflow } from 'lucide-react';

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL || 'http://127.0.0.1:8001').replace(/\/$/, '');

const personas = [
  { id: 'ananya', name: 'Ananya', role: 'Student', tagline: 'Can I trust this answer?', description: 'Understand an AI answer, inspect its evidence, and learn when it may be wrong.', focus: 'Plain-language verification', icon: BookOpenCheck },
  { id: 'ravi', name: 'Ravi', role: 'Language Reviewer', tagline: 'Is the meaning correct?', description: 'Compare native-script, Romanized and code-mixed inputs before confirming meaning.', focus: 'Language and semantic review', icon: Globe2 },
  { id: 'farah', name: 'Farah', role: 'Developer', tagline: 'Where does my model fail?', description: 'Inspect failure patterns, reproduce issues and compare model behaviour.', focus: 'Debugging and model insights', icon: Workflow },
  { id: 'meena', name: 'Meena', role: 'Teacher', tagline: 'What should students learn?', description: 'Explore reviewed examples and turn trustworthy findings into learning moments.', focus: 'Classroom-ready explanations', icon: BookOpenCheck },
];


const personaNavigation: Record<string, Array<{label:string;target:string;hint:string}>> = {
  ananya: [{label:'Check an answer',target:'persona-primary',hint:'Run a guided reliability check'},{label:'Latest result',target:'persona-secondary',hint:'Inspect claims and verification status'}],
  ravi: [{label:'Create language batch',target:'persona-primary',hint:'Generate script and code-mixed variants'},{label:'Review equivalence',target:'persona-secondary',hint:'Approve or correct generated variants'}],
  farah: [{label:'Failure overview',target:'persona-primary',hint:'Inspect persisted model failures'},{label:'Correction and retest',target:'persona-secondary',hint:'Test whether a correction resolves a failure'},{label:'Evaluation',target:'persona-tertiary',hint:'Review retrieval and adjudicated metrics'}],
  meena: [{label:'Classroom library',target:'persona-secondary',hint:'Explore human-adjudicated examples'}]
};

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
  const [checkQuestion, setCheckQuestion] = useState('');
  const [checkResult, setCheckResult] = useState<{question:string;answer:string;latency_ms:number;verifier_model:string;verifier_independence:string;verification_status:string;verifier_invoked:boolean;verifier_call_count:number;evidence_backed_claim_count:number}|null>(null);
  const [showPersonaPicker, setShowPersonaPicker] = useState(false);
  const [portalReady, setPortalReady] = useState(false);
  const [showCreate, setShowCreate] = useState(false);
  const [experimentName, setExperimentName] = useState('');
  const [language, setLanguage] = useState('English');
  const [writingFormat, setWritingFormat] = useState('native');
  const [matrixVariants, setMatrixVariants] = useState<Array<{id:string;experiment_id:string;language_name:string;language_code:string;writing_format:string;question_text:string;semantic_equivalence_status:string;source_question_id?:string}>>([]);
  const [approvedQuestions, setApprovedQuestions] = useState<Array<{id:string;experiment_id:string;question_text:string;language_profile:string}>>([]);
  const [matrixQuestionId, setMatrixQuestionId] = useState('');
  const [matrixLanguageCodes, setMatrixLanguageCodes] = useState<string[]>([]);
  const [matrixFormats, setMatrixFormats] = useState<string[]>(['native','romanized','code_mixed']);
  const [languageRegistry, setLanguageRegistry] = useState<Array<{name:string;code:string;script:string;sarvam_translate:boolean;sarvam_105b:boolean;proofloop_status:string}>>([]);
  const [notice, setNotice] = useState('');
  const [experiments, setExperiments] = useState<Array<{id:string;name:string;status:string;created_at:string;run_count?:number}>>([]);
  const [evaluations, setEvaluations] = useState<Array<{experiment_id:string;sample_size:number;status:string;metrics:{precision:number|null;recall:number|null;f1:number|null;accuracy:number|null};denominators:{tp:number;fp:number;tn:number;fn:number}}>>([]);
  const [annotationAgreement, setAnnotationAgreement] = useState<{double_annotated_case_count:number;observed_agreement:number|null;cohen_kappa:number|null;excluded:{not_double_reviewed:number;unsupported_decision:number;duplicate_reviewer:number};limitations:string[]}|null>(null);
  const [retrievalEvaluation, setRetrievalEvaluation] = useState<{benchmark_type:string;warning:string;k:number;summary:Record<string,number>;queries:Array<{query:string;ranked_titles:string[]}>}|null>(null);
  const [calibrationCases, setCalibrationCases] = useState<Array<{confidence:number|null;gold_verdict:string;predicted_verdict:string;language?:string|null;evidence_type?:string|null;source_id?:string|null}>>([]);
  const [apiOnline, setApiOnline] = useState(false);
  const [providerConfigured, setProviderConfigured] = useState(false);
  const [createdExperimentId, setCreatedExperimentId] = useState('');
  const [questions, setQuestions] = useState<Array<{id:string;question_text:string;challenge_type:string;difficulty:string;status:string}>>([]);
  const [busy, setBusy] = useState(false);
  const [runSummary, setRunSummary] = useState('');
  const [claims, setClaims] = useState<Array<{claim_id:string;claim_text:string;source_quote?:string|null;verification_id:string;verdict:string;rationale:string;confidence:number|null;review_status?:string;review_count?:number;evidence?:Array<{passage_id:string;title:string;source_url:string;text:string;score:number;nli_signal?:{label:string;explanation:string}}>}>>([]);
  const [failureCards, setFailureCards] = useState<Array<{id:string;claim_text:string;status:string;original_response:string;verdict?:string;experiment_name?:string;correction_id?:string|null}>>([]);
  const [evidenceTitle, setEvidenceTitle] = useState('');
  const [evidenceText, setEvidenceText] = useState('');
  const [evidenceUrl, setEvidenceUrl] = useState('');
  const [evidenceSources, setEvidenceSources] = useState<Array<{id:string;title:string;source_url:string;publisher:string;language:string;source_type:string;licence:string;passage_count:number;created_at:string}>>([]);
  const [evidenceQuery, setEvidenceQuery] = useState('');
  const [evidenceMatches, setEvidenceMatches] = useState<Array<{passage_id:string;title:string;source_url:string;publisher:string;language:string;text:string;score:number}>>([]);
  const [correctionDraft, setCorrectionDraft] = useState<{id:string;response:string}|null>(null);
  const [retestResult, setRetestResult] = useState('');
  const [teacherFilter, setTeacherFilter] = useState('ALL');
  const [teacherSearch, setTeacherSearch] = useState('');
  const [reviewerLabel, setReviewerLabel] = useState('');
  const [reviewNotes, setReviewNotes] = useState('');
  const [languageReviewerLabel, setLanguageReviewerLabel] = useState('');
  const [languageReviewerNotes, setLanguageReviewerNotes] = useState('');
  const [languageCorrectedText, setLanguageCorrectedText] = useState('');

  useEffect(() => {
    setPortalReady(true);
    const savedPersona = window.localStorage.getItem('proofloop-persona');
    if (savedPersona && personas.some(item => item.id === savedPersona)) { setPersona(savedPersona); setActive(savedPersona === 'ravi' ? 'Review' : savedPersona === 'farah' ? 'Results' : savedPersona === 'meena' ? 'Teacher View' : 'Check'); }
    else setShowPersonaPicker(true);
    fetch(`${API_BASE_URL}/api/v1/languages`).then(r => r.ok ? r.json() : {items:[]}).then(data => setLanguageRegistry(data.items ?? [])).catch(() => setLanguageRegistry([]));
    fetch(`${API_BASE_URL}/api/v1/evidence`).then(r => r.ok ? r.json() : {items:[]}).then(data => setEvidenceSources(data.items ?? [])).catch(() => setEvidenceSources([]));
    fetch(`${API_BASE_URL}/api/v1/experiments`)
      .then(response => { if (!response.ok) throw new Error('API unavailable'); return response.json(); })
      .then(async data => {
        const items = data.items ?? [];
        setExperiments(items); setApiOnline(true);
        const variantGroups = await Promise.all(items.map((item: {id:string}) => fetch(`${API_BASE_URL}/api/v1/experiments/${item.id}/matrix`).then(r => r.ok ? r.json() : {items:[]}).catch(() => ({items:[]}))));
        setMatrixVariants(variantGroups.flatMap(group => group.items ?? []));
        const questionGroups = await Promise.all(items.map((item: {id:string}) => fetch(`${API_BASE_URL}/api/v1/experiments/${item.id}/questions`).then(r => r.ok ? r.json() : {items:[]}).catch(() => ({items:[]}))));
        const approved = questionGroups.flatMap((group, index) => (group.items ?? []).filter((q: any) => q.status === 'APPROVED').map((q: any) => ({ id: q.id, experiment_id: items[index].id, question_text: q.question_text, language_profile: q.language_profile })));
        setApprovedQuestions(approved);
        const claimGroups = await Promise.all(items.map((item: {id:string}) => fetch(`${API_BASE_URL}/api/v1/experiments/${item.id}/claims`).then(r => r.ok ? r.json() : {items:[]}).catch(() => ({items:[]}))));
        setClaims(claimGroups.flatMap(group => group.items ?? []).map((item: any) => ({
          claim_id: item.id, claim_text: item.claim_text, source_quote: item.source_quote ?? null, verification_id: item.verification_id,
          verdict: item.verdict ?? 'PENDING', rationale: item.rationale ?? '', confidence: item.confidence ?? null, review_status: item.review_status ?? '', review_count: item.review_count ?? 0, evidence: item.evidence ?? []
        })).filter((item: any) => item.verification_id));
        const evaluationGroups = await Promise.all(items.map((item: {id:string}) => fetch(`${API_BASE_URL}/api/v1/experiments/${item.id}/evaluation`).then(r => r.ok ? r.json() : null).catch(() => null)));
        setEvaluations(evaluationGroups.filter(Boolean));
        try {
          const agreementResponse = await fetch(`${API_BASE_URL}/api/v1/evaluations/annotation-agreement`);
          if (agreementResponse.ok) setAnnotationAgreement(await agreementResponse.json());
          else setAnnotationAgreement(null);
        } catch {
          setAnnotationAgreement(null);
        }
        try {
          const retrievalResponse = await fetch(`${API_BASE_URL}/api/v1/evaluations/retrieval-regression?k=5`);
          if (retrievalResponse.ok) setRetrievalEvaluation(await retrievalResponse.json());
          else setRetrievalEvaluation(null);
          const calibrationResponse = await fetch(`${API_BASE_URL}/api/v1/evaluations/verification-dataset`);
          if (calibrationResponse.ok) { const calibrationData = await calibrationResponse.json(); setCalibrationCases(Array.isArray(calibrationData.cases) ? calibrationData.cases : []); }
          else setCalibrationCases([]);
        } catch {
          setRetrievalEvaluation(null);
        }
      })
      .catch(() => setApiOnline(false));
    fetch(`${API_BASE_URL}/api/v1/failure-cards`).then(r => r.json()).then(d => setFailureCards(d.items ?? [])).catch(() => {});
    fetch(`${API_BASE_URL}/api/v1/providers/status`, { cache: 'no-store' })
      .then(response => {
        if (!response.ok) throw new Error(`Provider status request failed (HTTP ${response.status}).`);
        return response.json();
      })
      .then(data => setProviderConfigured(data.configured === true && data.model_configured !== false))
      .catch(() => setProviderConfigured(false));
  }, []);

  function choosePersona(id: string) {
    setPersona(id);
    window.localStorage.setItem('proofloop-persona', id);
    setShowPersonaPicker(false);
    const selected = personas.find(item => item.id === id);
    setActive(selected?.id === 'ravi' ? 'Review' : selected?.id === 'farah' ? 'Results' : selected?.id === 'meena' ? 'Teacher View' : 'Check');
  }



  async function runQuickCheck() {
    if (checkQuestion.trim().length < 8) { setNotice('Enter a question with at least 8 characters.'); return; }
    setBusy(true); setNotice('Checking the answer and tracing supporting evidence…'); setCheckResult(null);
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/checks`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: checkQuestion.trim(), language }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Check could not be completed.');
      setCheckResult({ question: data.question, answer: data.answer, latency_ms: data.latency_ms, verifier_model: data.verifier_model, verifier_independence: data.verifier_independence, verification_status: data.verification_status ?? 'UNKNOWN', verifier_invoked: data.verifier_invoked === true, verifier_call_count: data.verifier_call_count ?? 0, evidence_backed_claim_count: data.evidence_backed_claim_count ?? 0 });
      const newClaims = (data.claims ?? []).map((item: any) => ({
        claim_id: item.claim_id, claim_text: item.claim_text, source_quote: item.source_quote ?? null, verification_id: item.verification_id,
        verdict: item.verdict ?? 'INSUFFICIENT_EVIDENCE', rationale: item.rationale ?? '',
        confidence: item.confidence ?? null, review_status: data.verification_status === 'PENDING_HUMAN_REVIEW' ? 'PENDING_HUMAN_REVIEW' : 'NOT_READY', review_count: 0, evidence: item.evidence ?? [],
      }));
      setClaims(current => [...newClaims, ...current]);
      setExperiments(current => [{ id: data.experiment_id, name: 'Quick check', status: 'MODEL_RUNS_COMPLETE', created_at: new Date().toISOString(), run_count: 1 }, ...current]);
      setCheckQuestion('');
      setNotice(data.verification_status === 'PENDING_HUMAN_REVIEW' ? `Check complete. ${data.claim_count} evidence-backed claims were sent for verification; machine verdicts remain provisional.` : data.verification_status === 'NO_EVIDENCE' ? `Check complete. ${data.claim_count} claims were extracted, but no matching evidence was found. The independent verifier was not invoked.` : data.verification_status === 'NO_CLAIMS' ? 'Check complete. No usable factual claims were extracted, so no verifier call was made.' : `Check complete. Verification outcome: ${data.verification_status}.`);
    } catch (error) { setNotice(error instanceof Error ? error.message : 'Check failed.'); }
    finally { setBusy(false); }
  }

  async function reviewClaim(verificationId: string, decision: string) {
    setBusy(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/verifications/${verificationId}/review`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ decision, reviewer_label: reviewerLabel.trim(), notes: reviewNotes.trim() }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Review could not be saved.');
      setClaims(current => current.map(item => item.verification_id === verificationId ? { ...item, review_status: data.adjudication_status, review_count: data.review_count } : item));
      if (data.failure_card_id) {
        const cards = await fetch(`${API_BASE_URL}/api/v1/failure-cards`);
        if (cards.ok) { const latest = await cards.json(); setFailureCards(latest.items ?? []); }
      }
      setNotice(`Your review was saved: ${decision.replaceAll('_', ' ').toLowerCase()}.`);
    } catch (error) { setNotice(error instanceof Error ? error.message : 'Review could not be saved.'); }
    finally { setBusy(false); }
  }

  async function reviewVariant(variant: typeof matrixVariants[number], decision: string, correctedText = '') {
    if (languageReviewerLabel.trim().length < 2 || languageReviewerNotes.trim().length < 12) {
      setNotice('Enter a distinct reviewer label and a rationale of at least 12 characters before reviewing a language variant.');
      return;
    }
    if (decision === 'WRONG_TRANSLATION' && correctedText.trim().length < 2) {
      setNotice('Provide corrected wording before marking a variant as a wrong translation.');
      return;
    }
    setBusy(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/experiments/${variant.experiment_id}/matrix/${variant.id}/review`, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ decision, reviewer_id: languageReviewerLabel.trim(), reviewer_notes: languageReviewerNotes.trim(), ...(decision === 'WRONG_TRANSLATION' ? { corrected_text: correctedText.trim() } : {}) }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Variant review failed');
      setMatrixVariants(current => current.map(item => item.id === variant.id ? { ...item, semantic_equivalence_status: data.semantic_equivalence_status, question_text: data.corrected_text || item.question_text } : item));
      if (decision === 'WRONG_TRANSLATION') setLanguageCorrectedText('');
      setNotice(`Variant review saved: ${decision.replaceAll('_', ' ').toLowerCase()}.`);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Variant review failed.');
    } finally { setBusy(false); }
  }

  async function generateQuestions() {
    if (!createdExperimentId) return;
    setBusy(true); setNotice('Generating questions with the configured provider…');
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/experiments/${createdExperimentId}/questions/generate`, { method: 'POST' });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Question generation failed');
      setQuestions(data.items ?? []);
      setNotice(`Generated ${data.count} questions using ${data.model}. Review each question before approving it.`);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Question generation failed.');
    } finally { setBusy(false); }
  }


  async function createLanguageMatrix(question: {id:string}, experimentId = createdExperimentId) {
    if (!matrixLanguageCodes.length || !matrixFormats.length) { setNotice('Select at least one language and one writing format first.'); return; }
    setBusy(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/experiments/${experimentId}/matrix`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question_id: question.id, language_codes: matrixLanguageCodes, formats: matrixFormats })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Matrix generation failed");
      setMatrixVariants(current => current.concat(data.items || []));
      setNotice(`Generated ${data.count} draft variants. Fluent-speaker review is required before comparison.`);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Matrix generation failed.");
    } finally { setBusy(false); }
  }

  async function approveQuestion(question: typeof questions[number]) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/experiments/${createdExperimentId}/questions/${question.id}`, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question_text: question.question_text, approved: question.status !== 'APPROVED' }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Could not update question');
      setQuestions(current => current.map(item => item.id === question.id ? { ...item, status: data.status } : item));
      if (data.status === 'APPROVED') setApprovedQuestions(current => [...current.filter(item => item.id !== question.id), { id: question.id, experiment_id: createdExperimentId, question_text: question.question_text, language_profile: language }]);
      else setApprovedQuestions(current => current.filter(item => item.id !== question.id));
    } catch (error) { setNotice(error instanceof Error ? error.message : 'Could not update question.'); }
  }

  async function runApprovedQuestions() {
    if (!createdExperimentId) return;
    setBusy(true); setNotice('Running approved questions against the target model…');
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/experiments/${createdExperimentId}/run`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({}) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Model run failed');
      setRunSummary(`${data.succeeded} successful · ${data.failed} failed · ${data.count} total runs`);
      for (const run of data.items ?? []) { if (run.status === 'SUCCEEDED') { try { await verifyRun(run.id); } catch (error) { setNotice(error instanceof Error ? error.message : 'Claim extraction failed.'); } } }
      const refreshed = await fetch(`${API_BASE_URL}/api/v1/experiments`);
      if (refreshed.ok) { const latest = await refreshed.json(); setExperiments(latest.items ?? []); }
      setNotice('Model responses processed. Claims without matching evidence are explicitly marked insufficient and need human review.');
    } catch (error) { setNotice(error instanceof Error ? error.message : 'Model run failed.'); }
    finally { setBusy(false); }
  }

  async function addEvidence() {
    if (!evidenceTitle.trim() || evidenceText.trim().length < 30) { setNotice('Add a title and at least 30 characters of source text.'); return; }
    setBusy(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/evidence`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ title: evidenceTitle, text: evidenceText, source_url: evidenceUrl, language: 'unknown', source_type: 'user_provided' }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Evidence import failed');
      setNotice(`Evidence source saved (${data.passage_count} passages).`);
      setEvidenceTitle(''); setEvidenceText(''); setEvidenceUrl('');
      const refreshed = await fetch(`${API_BASE_URL}/api/v1/evidence`);
      if (refreshed.ok) { const latest = await refreshed.json(); setEvidenceSources(latest.items ?? []); }
      setEvidenceQuery(''); setEvidenceMatches([]);
    } catch (error) { setNotice(error instanceof Error ? error.message : 'Evidence import failed.'); }
    finally { setBusy(false); }
  }

  async function ingestWebsite() {
    if (!evidenceUrl.trim()) { setNotice('Enter an HTTPS website URL to ingest.'); return; }
    setBusy(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/evidence/ingest-url`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ source_url: evidenceUrl.trim(), language: 'unknown' }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Website ingestion failed.');
      setNotice(`Website ingested: ${data.passage_count} passages extracted from ${data.source?.title || evidenceUrl}.`);
      setEvidenceUrl('');
      const refreshed = await fetch(`${API_BASE_URL}/api/v1/evidence`);
      if (refreshed.ok) { const latest = await refreshed.json(); setEvidenceSources(latest.items ?? []); }
      setEvidenceQuery(''); setEvidenceMatches([]);
    } catch (error) { setNotice(error instanceof Error ? error.message : 'Website ingestion failed.'); }
    finally { setBusy(false); }
  }

  async function searchEvidence() {
    if (evidenceQuery.trim().length < 2) { setEvidenceMatches([]); return; }
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/evidence/search?q=${encodeURIComponent(evidenceQuery.trim())}&limit=10`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Evidence search failed');
      setEvidenceMatches(data.items ?? []);
    } catch (error) { setNotice(error instanceof Error ? error.message : 'Evidence search failed.'); }
  }

  async function verifyRun(runId: string) {
    const response = await fetch(`${API_BASE_URL}/api/v1/model-runs/${runId}/verify`, { method: 'POST' });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || 'Claim verification failed');
    setClaims(current => [...current, ...(data.claims ?? [])]);
  }

  async function correctCard(cardId: string) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/failure-cards/${cardId}/correct`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({}) });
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
      const response = await fetch(`${API_BASE_URL}/api/v1/corrections/${correctionDraft.id}/retest`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({}) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Retest failed');
      setRetestResult(`Retest ${data.retest_id} · ${data.model} · ${data.verdict}. ${data.rationale}`);
      const cards = await fetch(`${API_BASE_URL}/api/v1/failure-cards`);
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

  async function exportExperimentBundle(experimentId: string) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/experiments/${experimentId}/export`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Experiment export failed.');
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'proofloop-' + experimentId.toLowerCase() + '-export.json';
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      setNotice('Persisted experiment bundle exported. It contains records, not a held-out benchmark score.');
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Experiment export failed.');
    }
  }

  function exportEvaluationData(format: 'json' | 'csv') {
    const rows = evaluations.map(item => ({
      experiment_id: item.experiment_id,
      experiment_name: experiments.find(e => e.id === item.experiment_id)?.name ?? item.experiment_id,
      status: item.status,
      sample_size: item.sample_size,
      precision: item.metrics.precision,
      recall: item.metrics.recall,
      f1: item.metrics.f1,
      accuracy: item.metrics.accuracy,
      true_positive: item.denominators.tp,
      false_positive: item.denominators.fp,
      true_negative: item.denominators.tn,
      false_negative: item.denominators.fn,
      metric_scope: 'human-adjudicated in-sample descriptive; not a held-out benchmark',
    }));
    const content = format === 'json'
      ? JSON.stringify({ exported_at: new Date().toISOString(), scope: 'human-adjudicated in-sample descriptive metrics', items: rows }, null, 2)
      : [Object.keys(rows[0] ?? { experiment_id: '', experiment_name: '', status: '', sample_size: '', precision: '', recall: '', f1: '', accuracy: '', true_positive: '', false_positive: '', true_negative: '', false_negative: '', metric_scope: '' }).join(','), ...rows.map(row => Object.values(row).map(value => {
          const raw = value === null || value === undefined ? '' : String(value);
          return '"' + raw.replaceAll('"', '""') + '"';
        }).join(','))].join('\\n');
    const blob = new Blob([content], { type: format === 'json' ? 'application/json' : 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'proofloop-human-evaluation.' + format;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    setNotice('Evaluation ' + format.toUpperCase() + ' export prepared. Values are human-adjudicated in-sample metrics, not public benchmark results.');
  }

  async function startExperiment() {
    if (!experimentName.trim()) { setNotice('Enter an experiment name to continue.'); return; }
    setNotice('Saving experiment…');
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/experiments`, {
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
      setNotice(error instanceof Error ? `Could not save: ${error.message}. Start the backend at 127.0.0.1:8001.` : 'Could not save experiment.');
    }
  }

  return <main className="min-h-screen bg-[#081321] text-slate-100">
    <aside className="fixed inset-y-0 left-0 hidden w-[250px] border-r border-white/[0.07] bg-[#0b1828] px-5 py-6 lg:flex lg:flex-col">
      <div className="mb-10 flex items-center gap-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-700 to-teal-400 text-white"><ShieldCheck size={25}/></div>
        <div><div className="text-[21px] font-bold tracking-tight">Proof<span className="text-teal-400">Loop</span></div><div className="text-[10px] tracking-[.24em] text-slate-500">CATCH. VERIFY. CORRECT.</div></div>
      </div>
      <div className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[.2em] text-slate-500">Your workspace</div>
      <div className="rounded-2xl border border-white/[.07] bg-[#101e30] p-4">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">{(() => { const current = personas.find(item => item.id === persona); const Icon = current?.icon ?? ShieldCheck; return <><span className="rounded-lg bg-teal-400/10 p-2 text-teal-300"><Icon size={17}/></span><span>{current?.name ?? 'ProofLoop'} · {current?.role ?? 'Workspace'}</span></>; })()}</div>
        <p className="mt-3 text-xs leading-5 text-slate-400">{persona === 'ananya' ? 'Check answers and inspect evidence.' : persona === 'ravi' ? 'Review language meaning and equivalence.' : persona === 'farah' ? 'Trace model behaviour and failures.' : 'Explore human-reviewed learning examples.'}</p>
        <button onClick={() => setShowPersonaPicker(true)} className="mt-4 text-[11px] font-medium text-teal-300 hover:text-teal-200">Switch workspace ↗</button>
      </div>
      <nav aria-label="Workspace tasks" className="mt-5 space-y-1">
        <div className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-[.2em] text-slate-500">Workspace tasks</div>
        {(personaNavigation[persona] ?? []).map(item => <button key={item.target} onClick={() => { const section = document.getElementById(item.target); section?.scrollIntoView({ behavior: 'smooth', block: 'start' }); setActive(item.label); }} className="group w-full rounded-xl px-3 py-3 text-left transition hover:bg-white/[.05] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-300">
          <span className="block text-xs font-medium text-slate-200">{item.label}</span><span className="mt-1 block text-[10px] leading-4 text-slate-500 group-hover:text-slate-300">{item.hint}</span>
        </button>)}
      </nav>
      <div className="mt-auto rounded-2xl border border-teal-400/15 bg-teal-400/[.06] p-4"><div className="mb-2 flex items-center gap-2 text-sm font-semibold text-teal-200"><Sparkles size={15}/> Research mode</div><p className="text-xs leading-5 text-slate-400">Metrics remain blank until real experiment records exist. Demo data will never be mixed with measured results.</p></div>
      <div className="mt-5 flex items-center gap-2 border-t border-white/[.07] pt-4 text-xs text-slate-500"><div className="h-2 w-2 rounded-full bg-amber-400"/> {apiOnline ? 'API connected · SQLite registry' : 'API offline · start backend'}</div>
    </aside>

    <section className="lg:pl-[250px]">
      <header className="sticky top-0 z-10 flex h-[76px] items-center justify-between border-b border-white/[.07] bg-[#081321]/90 px-5 backdrop-blur-xl md:px-9">
        <div><div className="text-xs text-slate-500">Workspace / {active}</div><h1 className="mt-1 text-lg font-semibold">{active}</h1></div>
        <div className="flex items-center gap-3"><button onClick={() => setShowPersonaPicker(true)} className="hidden items-center gap-2 rounded-xl border border-white/10 px-3 py-2 text-xs text-slate-300 sm:flex">{personas.find(item => item.id === persona)?.name ?? 'Choose persona'} · Switch view</button><button className="hidden items-center gap-2 rounded-xl border border-white/10 px-3 py-2 text-xs text-slate-400 sm:flex"><Search size={14}/> Search workspace</button>{(persona === 'ananya' || persona === 'farah') && <button onClick={() => {setActive(persona === 'ananya' ? 'Check setup' : 'New experiment');setShowCreate(true);}} className="flex items-center gap-2 rounded-xl bg-teal-400 px-4 py-2.5 text-xs font-bold text-[#05201f] hover:bg-teal-300"><Plus size={15}/> {persona === 'ananya' ? 'Start a check' : 'New experiment'}</button>}<button aria-label="Workspace options" className="rounded-xl border border-white/10 p-2 text-slate-400"><SlidersHorizontal size={16}/></button></div>
      </header>

      <div className="mx-auto max-w-[1440px] px-5 py-8 md:px-9">
        {notice && <div role="status" className="mb-5 rounded-xl border border-teal-400/20 bg-teal-400/[.06] px-4 py-3 text-xs text-teal-100">{notice}</div>}
        {persona === 'ananya' && <div id="persona-top" className="space-y-6">
          <section id="persona-primary" className="scroll-mt-24 overflow-hidden rounded-3xl border border-teal-300/15 bg-gradient-to-br from-[#10283a] via-[#102033] to-[#101e30] p-7 md:p-10">
            <div className="max-w-3xl"><span className="text-[10px] font-semibold uppercase tracking-[.24em] text-teal-300">Ananya's Check desk</span><h2 className="mt-4 text-3xl font-semibold leading-tight md:text-4xl">Before you trust an AI answer, <span className="text-teal-300">check what supports it.</span></h2><p className="mt-4 max-w-2xl text-sm leading-6 text-slate-300">Start a guided reliability check. ProofLoop separates claims from evidence and keeps machine verdicts distinct from human review.</p><button onClick={() => { setActive('New experiment'); setShowCreate(true); }} className="mt-7 rounded-xl bg-teal-300 px-5 py-3 text-sm font-bold text-[#06201f] hover:bg-teal-200">Start a guided check <ArrowUpRight size={15} className="ml-2 inline"/></button></div>
          </section>
          <section id="persona-secondary" className="scroll-mt-24 rounded-2xl border border-teal-300/15 bg-[#101e30] p-6">
            <div className="flex flex-wrap items-center justify-between gap-3"><div><h3 className="font-semibold">Ask ProofLoop to check an answer</h3><p className="mt-1 text-xs text-slate-400">One question, one persisted model response, claim extraction and evidence retrieval.</p></div><span className={providerConfigured ? 'rounded-lg bg-teal-400/10 px-3 py-2 text-[10px] text-teal-200' : 'rounded-lg bg-amber-400/10 px-3 py-2 text-[10px] text-amber-200'}>{providerConfigured ? 'Model connected' : 'Model not configured'}</span></div>
            <textarea value={checkQuestion} onChange={e=>setCheckQuestion(e.target.value)} rows={3} placeholder="Ask a factual question you want to verify…" className="mt-5 w-full resize-y rounded-xl border border-white/10 bg-[#0b1828] px-4 py-3 text-sm leading-6 text-slate-100 outline-none placeholder:text-slate-600 focus:border-teal-300/50"/>
            <div className="mt-3 flex flex-wrap items-center justify-between gap-3"><label className="text-xs text-slate-400">Question language <select value={language} onChange={e=>setLanguage(e.target.value)} className="ml-2 rounded-lg border border-white/10 bg-[#0b1828] px-3 py-2 text-xs text-slate-200">{(languageRegistry.length ? languageRegistry : [{name:'English',code:'en-IN'}]).map(item=><option key={item.code} value={item.name}>{item.name}</option>)}</select></label><button disabled={busy || !providerConfigured || checkQuestion.trim().length<8} onClick={runQuickCheck} className="rounded-xl bg-teal-300 px-5 py-3 text-xs font-bold text-[#06201f] disabled:cursor-not-allowed disabled:opacity-40">{busy ? 'Checking…' : 'Check this question'} <ArrowUpRight size={14} className="ml-1 inline"/></button></div>
            {checkResult && <div className="mt-5 rounded-xl border border-white/[.08] bg-[#0b1828] p-4"><div className="text-[10px] font-semibold uppercase tracking-wider text-teal-300">Latest model response</div><p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-slate-200">{checkResult.answer}</p><div className="mt-4 flex flex-wrap gap-3 border-t border-white/[.07] pt-3 text-[10px] text-slate-500"><span>{checkResult.latency_ms} ms</span><span>Verifier configured: {checkResult.verifier_model}</span><span>{checkResult.verifier_independence.replaceAll('_',' ')}</span></div><div className={checkResult.verification_status === 'PENDING_HUMAN_REVIEW' ? 'mt-4 rounded-lg border border-teal-300/20 bg-teal-300/[.05] p-3' : 'mt-4 rounded-lg border border-amber-300/20 bg-amber-300/[.05] p-3'}><div className="flex flex-wrap items-center justify-between gap-2"><span className="text-[10px] font-semibold uppercase tracking-wider text-slate-300">Verification outcome</span><span className={checkResult.verification_status === 'PENDING_HUMAN_REVIEW' ? 'rounded-md bg-teal-300/10 px-2 py-1 text-[10px] font-semibold text-teal-200' : 'rounded-md bg-amber-300/10 px-2 py-1 text-[10px] font-semibold text-amber-200'}>{checkResult.verification_status.replaceAll('_',' ')}</span></div><p className="mt-2 text-xs leading-5 text-slate-300">{checkResult.verification_status === 'PENDING_HUMAN_REVIEW' ? 'Evidence-backed claims were sent to the configured verifier. Its machine assessments still require human adjudication.' : checkResult.verification_status === 'NO_EVIDENCE' ? 'Claims were extracted, but no matching evidence was retrieved. The independent verifier was not invoked; these claims are not verified.' : checkResult.verification_status === 'NO_CLAIMS' ? 'No usable factual claims were extracted. No claim-level verifier assessment was performed.' : 'The verification pipeline did not report a completed evidence-backed verifier assessment.'}</p><div className="mt-3 flex flex-wrap gap-3 text-[10px] text-slate-400"><span>{checkResult.evidence_backed_claim_count} evidence-backed claims</span><span>{checkResult.verifier_call_count} verifier calls</span><span>Verifier invoked: {checkResult.verifier_invoked ? 'Yes' : 'No'}</span></div>{checkResult.verifier_invoked && checkResult.verifier_independence === 'SEPARATE_PROVIDER' ? <p className="mt-3 text-[10px] leading-4 text-teal-200">A separately configured provider was invoked. Provider configuration is not cryptographic proof of organisational independence.</p> : <p className="mt-3 text-[10px] leading-4 text-amber-200">{checkResult.verifier_invoked ? 'The verifier was invoked, but separate-provider independence is not established.' : 'A verifier model may be configured, but no claim-level verifier call occurred.'}</p>}</div></div>}
          </section>
          <div className="grid gap-4 md:grid-cols-3">
            <article className="rounded-2xl border border-white/[.08] bg-[#101e30] p-5"><BookOpenCheck className="text-teal-300" size={20}/><h3 className="mt-4 font-semibold">1. See the claims</h3><p className="mt-2 text-xs leading-5 text-slate-400">Important factual statements are separated so each can be checked individually.</p></article>
            <article className="rounded-2xl border border-white/[.08] bg-[#101e30] p-5"><ShieldCheck className="text-teal-300" size={20}/><h3 className="mt-4 font-semibold">2. Inspect evidence</h3><p className="mt-2 text-xs leading-5 text-slate-400">Open the source passages used by the verifier. Missing evidence is not treated as proof.</p></article>
            <article className="rounded-2xl border border-white/[.08] bg-[#101e30] p-5"><ListChecks className="text-teal-300" size={20}/><h3 className="mt-4 font-semibold">3. See human review</h3><p className="mt-2 text-xs leading-5 text-slate-400">A model's verdict stays provisional until a reviewer adjudicates it.</p></article>
          </div>
          <section className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6"><div className="flex items-center justify-between"><div><h3 className="font-semibold">Checked-claim history</h3><p className="mt-1 text-xs text-slate-400">Includes claims loaded from saved experiments and the latest quick checks.</p></div><span className="text-xs text-slate-500">{claims.length} historical claims</span></div>
            <div className="mt-4 grid gap-3 rounded-xl border border-teal-300/10 bg-[#0b1828] p-4 md:grid-cols-2"><label className="text-[11px] text-slate-300">Reviewer label / handle<input value={reviewerLabel} onChange={e=>setReviewerLabel(e.target.value)} maxLength={80} placeholder="Enter your reviewer ID" className="mt-2 w-full rounded-lg border border-white/10 bg-[#101e30] px-3 py-2 text-xs text-slate-100 outline-none focus:border-teal-300/50"/></label><label className="text-[11px] text-slate-300">Adjudication rationale<textarea value={reviewNotes} onChange={e=>setReviewNotes(e.target.value)} maxLength={3000} rows={2} placeholder="Explain why this decision follows from the claim and evidence…" className="mt-2 w-full resize-y rounded-lg border border-white/10 bg-[#101e30] px-3 py-2 text-xs text-slate-100 outline-none focus:border-teal-300/50"/></label><p className="text-[10px] text-slate-500 md:col-span-2">Both fields are required to save a review that can be included in a human-adjudicated benchmark. Use a reviewer handle rather than sensitive personal information.</p></div>
            {claims.length === 0 ? <div className="mt-6 rounded-xl border border-dashed border-white/10 p-8 text-center"><p className="text-sm font-medium">Nothing checked yet</p><p className="mt-2 text-xs text-slate-500">Start a guided check to create your first reviewable run.</p></div> : claims.slice(0,5).map(claim => <div key={claim.verification_id} className="mt-3 rounded-xl border border-white/[.07] bg-[#0b1828] p-4"><div className="flex flex-wrap items-center justify-between gap-2"><span className="text-xs font-medium">{claim.claim_text}</span><span className="rounded-md bg-white/[.06] px-2 py-1 text-[10px] text-teal-200">{claim.verdict.replaceAll('_',' ')}</span></div><p className="mt-2 text-xs leading-5 text-slate-400">{claim.rationale || 'No rationale recorded.'}</p>{claim.source_quote && <div className="mt-2 rounded-lg border border-white/[.06] bg-white/[.02] p-2"><p className="text-[9px] font-semibold uppercase tracking-wider text-slate-500">Original response excerpt</p><p className="mt-1 text-xs leading-5 text-slate-300">“{claim.source_quote}”</p></div>}<p className="mt-2 text-[10px] text-slate-500">{claim.evidence?.length ?? 0} linked evidence passages · {claim.review_status || 'Pending human review'} · {claim.review_count ?? 0}/2 reviews</p>{claim.evidence?.slice(0,2).map(source => <div key={source.passage_id} className="mt-2 rounded-lg bg-white/[.03] p-3"><p className="text-[11px] font-semibold text-teal-200">{source.title}</p><p className="mt-1 text-xs leading-5 text-slate-300">{source.text}</p>{source.source_url && <a href={source.source_url} target="_blank" rel="noopener noreferrer" className="mt-2 inline-flex items-center gap-1 text-[10px] text-teal-200 underline">Open original source <ArrowUpRight size={11}/></a>}{source.nli_signal && <div className="mt-2 rounded-md border border-violet-300/15 bg-violet-300/[.04] px-2 py-1.5"><p className="text-[9px] font-semibold uppercase tracking-wider text-violet-200">Auxiliary NLI signal · {source.nli_signal.label.replaceAll('_',' ')}</p><p className="mt-1 text-[10px] leading-4 text-slate-400">{source.nli_signal.explanation}</p></div>}</div>)}{['PENDING_HUMAN_REVIEW','AWAITING_SECOND_REVIEW','REVIEW_DISPUTED'].includes(claim.review_status ?? '') && <div className="mt-3 flex flex-wrap gap-2"><button disabled={busy || reviewerLabel.trim().length===0 || reviewNotes.trim().length===0 || claim.verdict!=='CONTRADICTED' || !(claim.evidence?.length)} title={reviewerLabel.trim().length===0 || reviewNotes.trim().length===0 ? 'Enter a reviewer label and written rationale before adjudicating.' : claim.verdict!=='CONTRADICTED' || !(claim.evidence?.length) ? 'A failure can only be confirmed when the model flags a contradiction and source evidence is attached.' : 'Confirm this evidence-backed model failure'} onClick={()=>reviewClaim(claim.verification_id,'CONFIRMED')} className="rounded-lg border border-teal-400/20 px-3 py-2 text-[10px] text-teal-200 disabled:cursor-not-allowed disabled:opacity-30">{claim.review_status==='REVIEW_DISPUTED'?'Resolve dispute (confirm)':claim.review_status==='AWAITING_SECOND_REVIEW'?'Confirm (second review)':'Confirm failure'}</button><button disabled={busy || reviewerLabel.trim().length===0 || reviewNotes.trim().length===0 || claim.verdict!=='CONTRADICTED' || !(claim.evidence?.length)} title={reviewerLabel.trim().length===0 || reviewNotes.trim().length===0 ? 'Enter a reviewer label and written rationale before adjudicating.' : claim.verdict!=='CONTRADICTED' || !(claim.evidence?.length) ? 'Only an evidence-backed contradiction flag can be overturned.' : 'Overturn this model flag'} onClick={()=>reviewClaim(claim.verification_id,'OVERTURNED')} className="rounded-lg border border-rose-400/20 px-3 py-2 text-[10px] text-rose-200 disabled:cursor-not-allowed disabled:opacity-30">{claim.review_status==='REVIEW_DISPUTED'?'Resolve dispute (overturn)':claim.review_status==='AWAITING_SECOND_REVIEW'?'Overturn (second review)':'Overturn'}</button><button disabled={busy || reviewerLabel.trim().length===0 || reviewNotes.trim().length===0} onClick={()=>reviewClaim(claim.verification_id,'UNCLEAR')} className="rounded-lg border border-white/10 px-3 py-2 text-[10px] text-slate-300 disabled:opacity-40">{claim.review_status==='REVIEW_DISPUTED'?'Resolve dispute (unclear)':claim.review_status==='AWAITING_SECOND_REVIEW'?'Unclear (second review)':'Unclear'}</button><button disabled={busy || reviewerLabel.trim().length===0 || reviewNotes.trim().length===0} onClick={()=>reviewClaim(claim.verification_id,'INSUFFICIENT_EVIDENCE')} className="rounded-lg border border-white/10 px-3 py-2 text-[10px] text-slate-300 disabled:opacity-40">{claim.review_status==='REVIEW_DISPUTED'?'Resolve dispute (insufficient)':claim.review_status==='AWAITING_SECOND_REVIEW'?'Insufficient (second review)':'Insufficient evidence'}</button></div>}</div>)}
          </section>
        </div>}
        {persona === 'ravi' && <div id="persona-top" className="space-y-6">
          <section className="rounded-3xl border border-blue-300/15 bg-gradient-to-br from-[#12283b] to-[#101e30] p-8"><span className="text-[10px] font-semibold uppercase tracking-[.24em] text-blue-300">Ravi's language review desk</span><h2 className="mt-4 text-3xl font-semibold">Meaning must survive <span className="text-blue-300">every script.</span></h2><p className="mt-3 max-w-2xl text-sm leading-6 text-slate-300">Compare generated language variants with their source question. Approve only meaning-preserving versions; flag ambiguity or incorrect translation for correction.</p><div className="mt-6 flex flex-wrap gap-3 text-xs"><span className="rounded-lg border border-white/10 px-3 py-2">{matrixVariants.length} variants in review history</span><span className="rounded-lg border border-white/10 px-3 py-2">{matrixVariants.filter(v=>v.semantic_equivalence_status==='PENDING_HUMAN_REVIEW').length} awaiting review</span></div></section>
          <section id="persona-primary" className="scroll-mt-24 rounded-2xl border border-white/[.08] bg-[#101e30] p-6"><h3 className="font-semibold">Create a language review batch</h3><p className="mt-1 text-xs text-slate-400">Choose an approved source question and the language/script combinations you can review. No language is preselected.</p>
            <label className="mt-4 block text-xs text-slate-300">Approved source question<select value={matrixQuestionId} onChange={e=>setMatrixQuestionId(e.target.value)} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0b1828] px-3 py-3 text-xs">{<option value="">Select a source question</option>}{approvedQuestions.map(q=><option key={q.id} value={q.id}>{q.question_text.slice(0,120)} · {q.language_profile}</option>)}</select></label>
            <div className="mt-5"><p className="text-xs font-medium text-slate-300">Languages to review</p><div className="mt-2 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">{languageRegistry.map(lang=><label key={lang.code} className="flex items-center gap-2 rounded-lg border border-white/[.07] bg-[#0b1828] px-3 py-2 text-xs text-slate-300"><input type="checkbox" checked={matrixLanguageCodes.includes(lang.code)} onChange={e=>setMatrixLanguageCodes(current=>e.target.checked?[...current,lang.code]:current.filter(code=>code!==lang.code))}/><span>{lang.name}</span><span className="ml-auto text-[10px] text-slate-500">{lang.code}</span></label>)}</div></div>
            <div className="mt-5"><p className="text-xs font-medium text-slate-300">Writing formats</p><div className="mt-2 flex flex-wrap gap-3">{[{id:'native',label:'Native script'},{id:'romanized',label:'Romanized'},{id:'code_mixed',label:'Code-mixed'}].map(format=><label key={format.id} className="flex items-center gap-2 text-xs text-slate-300"><input type="checkbox" checked={matrixFormats.includes(format.id)} onChange={e=>setMatrixFormats(current=>e.target.checked?[...current,format.id]:current.filter(item=>item!==format.id))}/>{format.label}</label>)}</div></div>
            <p className="mt-3 text-[10px] text-slate-500">{matrixLanguageCodes.length * matrixFormats.length} / 30 variants selected. The backend permits at most 30 variants per batch.</p><button disabled={busy || !matrixQuestionId || !matrixLanguageCodes.length || !matrixFormats.length || matrixLanguageCodes.length * matrixFormats.length > 30} onClick={()=>{const q=approvedQuestions.find(item=>item.id===matrixQuestionId);if(q)createLanguageMatrix(q,q.experiment_id);}} className="mt-3 rounded-xl bg-blue-300 px-4 py-3 text-xs font-bold text-[#07182a] disabled:opacity-40">Generate review variants</button>
          </section>
          <section id="persona-secondary" className="scroll-mt-24 rounded-2xl border border-white/[.08] bg-[#101e30] p-6"><h3 className="font-semibold">Language equivalence queue</h3><p className="mt-1 text-xs text-slate-400">Compare each generated version with its approved source. Machine-generated variants remain drafts until human review.</p>
            <div className="mt-4 grid gap-3 md:grid-cols-2">
              <label className="text-xs text-slate-300">Reviewer label<input value={languageReviewerLabel} onChange={e=>setLanguageReviewerLabel(e.target.value)} maxLength={120} placeholder="Your distinct reviewer handle" className="mt-2 w-full rounded-lg border border-white/10 bg-[#0b1828] px-3 py-2.5 text-xs text-slate-100 outline-none focus:border-blue-300/50"/></label>
              <label className="text-xs text-slate-300">Review rationale<textarea value={languageReviewerNotes} onChange={e=>setLanguageReviewerNotes(e.target.value)} maxLength={2000} rows={2} placeholder="Explain whether entities, negation, dates and meaning are preserved…" className="mt-2 w-full resize-y rounded-lg border border-white/10 bg-[#0b1828] px-3 py-2.5 text-xs text-slate-100 outline-none focus:border-blue-300/50"/></label>
            </div>
            <label className="mt-3 block text-xs text-slate-300">Corrected wording (required only for Wrong translation)<textarea value={languageCorrectedText} onChange={e=>setLanguageCorrectedText(e.target.value)} maxLength={4000} rows={2} placeholder="Enter a meaning-preserving correction for the selected variant…" className="mt-2 w-full resize-y rounded-lg border border-white/10 bg-[#0b1828] px-3 py-2.5 text-xs text-slate-100 outline-none focus:border-blue-300/50"/></label>
            <p className="mt-2 text-[10px] text-slate-500">A distinct reviewer label and a meaningful rationale (at least 12 characters) are required for every decision. Wrong-translation decisions also require corrected wording.</p>
            {matrixVariants.length===0 ? <div className="mt-6 rounded-xl border border-dashed border-white/10 p-8 text-center"><Globe2 className="mx-auto text-slate-500" size={24}/><p className="mt-3 text-sm">No language variants available</p><p className="mt-1 text-xs text-slate-500">Generate a batch above using an approved source question.</p></div> : matrixVariants.map(variant => <article key={variant.id} className="mt-3 rounded-xl border border-white/[.07] bg-[#0b1828] p-4"><div className="flex flex-wrap items-center justify-between gap-2"><div><h4 className="text-sm font-semibold">{variant.language_name} · {variant.writing_format.replaceAll('_',' ')}</h4><p className="mt-1 text-[10px] text-slate-500">{variant.language_code} · {variant.id}</p></div><span className="rounded-md bg-amber-400/10 px-2 py-1 text-[10px] text-amber-200">{variant.semantic_equivalence_status.replaceAll('_',' ')}</span></div><div className="mt-4 grid gap-2 md:grid-cols-2"><div className="rounded-lg border border-white/[.06] p-3"><p className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">Approved source</p><p className="mt-2 text-xs leading-5 text-slate-300">{approvedQuestions.find(q=>q.id===variant.source_question_id)?.question_text ?? 'Source question not loaded'}</p></div><div className="rounded-lg border border-blue-300/10 bg-blue-300/[.03] p-3"><p className="text-[10px] font-semibold uppercase tracking-wider text-blue-200">Generated variant</p><p className="mt-2 text-xs leading-5 text-slate-200">{variant.question_text}</p></div></div>{variant.semantic_equivalence_status==='PENDING_HUMAN_REVIEW' && <div className="mt-3 flex flex-wrap gap-2"><button disabled={busy} onClick={()=>reviewVariant(variant,'APPROVED')} className="rounded-lg bg-teal-400/15 px-3 py-2 text-xs text-teal-200 disabled:opacity-40">Meaning preserved</button><button disabled={busy} onClick={()=>reviewVariant(variant,'REJECTED')} className="rounded-lg border border-rose-400/20 px-3 py-2 text-xs text-rose-200 disabled:opacity-40">Not equivalent</button><button disabled={busy} onClick={()=>reviewVariant(variant,'UNCLEAR')} className="rounded-lg border border-white/10 px-3 py-2 text-xs text-slate-300 disabled:opacity-40">Unclear</button><button disabled={busy || languageCorrectedText.trim().length<2} onClick={()=>reviewVariant(variant,'WRONG_TRANSLATION',languageCorrectedText)} className="rounded-lg border border-amber-300/20 px-3 py-2 text-xs text-amber-200 disabled:opacity-40">Wrong translation + save correction</button></div>}</article>)}
          </section>
        </div>}
        {persona === 'farah' && <div id="persona-top" className="space-y-6">
          <section className="rounded-3xl border border-violet-300/15 bg-gradient-to-br from-[#211d3b] to-[#101e30] p-8"><span className="text-[10px] font-semibold uppercase tracking-[.24em] text-violet-300">Farah's model observability lab</span><h2 className="mt-4 text-3xl font-semibold">Find where your model <span className="text-violet-300">breaks.</span></h2><p className="mt-3 max-w-2xl text-sm leading-6 text-slate-300">Trace failures across languages, inspect reproducible experiments and distinguish machine flags from human-confirmed failures.</p><button onClick={() => {setActive('New experiment');setShowCreate(true);}} className="mt-6 rounded-xl bg-violet-300 px-4 py-3 text-xs font-bold text-[#17132c]">Configure an experiment <Plus size={14} className="ml-2 inline"/></button></section>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{[{label:'Experiments',value:experiments.length},{label:'Model responses',value:experiments.reduce((n,e)=>n+(e.run_count??0),0)},{label:'Extracted claims',value:claims.length},{label:'Confirmed failures',value:failureCards.length}].map(metric=><article key={metric.label} className="rounded-2xl border border-white/[.08] bg-[#101e30] p-5"><p className="text-xs text-slate-400">{metric.label}</p><p className="mt-3 text-3xl font-semibold">{metric.value}</p></article>)}</div>
          <section id="persona-primary" className="scroll-mt-24 rounded-2xl border border-white/[.08] bg-[#101e30] p-6">
<div className="flex flex-wrap items-center justify-between gap-2"><div><h3 className="font-semibold">Failure correction & retest outcomes</h3><p className="mt-1 text-xs text-slate-400">Tracks persisted failure-card lifecycle states; outcome analytics, not inferred root-cause classification.</p></div><span className="text-[10px] text-violet-200">Persisted records</span></div>
{(() => {const labels=[["OPEN","Open"],["CORRECTION_DRAFTED","Correction drafted"],["RESOLVED_ON_RETEST","Resolved on retest"],["RETEST_NOT_RESOLVED","Not resolved on retest"]];const counts=labels.map(([status,label])=>({status,label,count:failureCards.filter(card=>card.status===status).length}));const total=failureCards.length;const resolved=counts.find(item=>item.status==="RESOLVED_ON_RETEST")?.count??0;const retested=resolved+(counts.find(item=>item.status==="RETEST_NOT_RESOLVED")?.count??0);return <><div className="mt-4 grid gap-3 sm:grid-cols-3"><div className="rounded-xl border border-white/[.06] p-4"><p className="text-[10px] text-slate-500">Tracked failure cards</p><p className="mt-2 text-2xl font-semibold tabular-nums">{total}</p></div><div className="rounded-xl border border-white/[.06] p-4"><p className="text-[10px] text-slate-500">Independently retested</p><p className="mt-2 text-2xl font-semibold tabular-nums">{retested}</p></div><div className="rounded-xl border border-white/[.06] p-4"><p className="text-[10px] text-slate-500">Resolved on retest</p><p className="mt-2 text-2xl font-semibold tabular-nums">{resolved}</p></div></div><div className="mt-4 space-y-3">{counts.map(item=><div key={item.status}><div className="mb-1 flex justify-between text-[11px] text-slate-400"><span>{item.label}</span><span className="tabular-nums">{item.count} · {total?(item.count/total*100).toFixed(1):"0.0"}%</span></div><div className="h-2 overflow-hidden rounded-full bg-white/[.06]"><div className="h-full rounded-full bg-cyan-300/70" style={{width:(total?item.count/total*100:0)+"%"}}/></div></div>)}</div><p className="mt-3 text-[10px] leading-4 text-slate-500">Resolution rate among retested cards: {retested?(resolved/retested*100).toFixed(1)+"%":"Not available (no retested cards)"} · {retested} retested cards. Drafted corrections are not counted as resolved.</p>{failureCards.length>0?<div className="mt-4 overflow-x-auto"><table className="w-full min-w-[440px] text-left text-[11px]"><thead className="text-slate-500"><tr><th className="p-2">Failure</th><th className="p-2">Experiment</th><th className="p-2">Status</th><th className="p-2">Verifier verdict</th></tr></thead><tbody>{failureCards.slice(0,8).map(card=><tr key={card.id} className="border-t border-white/[.06]"><td className="max-w-[220px] truncate p-2 text-slate-200" title={card.claim_text}>{card.claim_text}</td><td className="p-2 text-slate-400">{card.experiment_name||"—"}</td><td className="p-2 text-slate-300">{card.status.replaceAll("_"," ")}</td><td className="p-2 text-slate-400">{card.verdict||"—"}</td></tr>)}</tbody></table><p className="mt-2 text-[10px] text-slate-500">Showing latest 8 failure cards.</p></div>:<p className="mt-4 text-xs text-slate-500">No persisted failure cards yet. Run a verification and confirm a failure to populate this view.</p>}</>;})()}
</section>
<div className="grid gap-5 xl:grid-cols-2"><section className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6"><h3 className="font-semibold">Experiment trace</h3>{experiments.length===0?<p className="mt-5 text-xs text-slate-500">No persisted experiments yet.</p>:experiments.map(exp=><div key={exp.id} className="mt-3 rounded-xl border border-white/[.07] bg-[#0b1828] p-3"><div className="flex justify-between gap-3"><b className="text-xs">{exp.name}</b><span className="text-[10px] text-teal-200">{exp.status}</span></div><p className="mt-1 text-[10px] text-slate-500">{exp.id} · {exp.run_count??0} model runs</p></div>)}</section><section className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6"><h3 className="font-semibold">Human-confirmed failure signals</h3>{failureCards.length===0?<p className="mt-5 text-xs text-slate-500">No confirmed failure cards recorded. No failure rate is inferred from empty data.</p>:failureCards.map(card=><div key={card.id} className="mt-3 rounded-xl border border-rose-400/10 bg-[#0b1828] p-3"><p className="text-xs font-medium text-rose-200">{card.claim_text}</p><p className="mt-1 text-[10px] text-slate-500">{card.id} · {card.status}</p><button onClick={()=>correctCard(card.id)} className="mt-3 rounded-lg border border-teal-400/20 px-3 py-2 text-[10px] text-teal-200">Draft evidence-based correction</button></div>)}</section></div>
          {correctionDraft && <section id="persona-secondary" className="scroll-mt-24 rounded-2xl border border-teal-300/20 bg-[#101e30] p-6"><div className="flex flex-wrap items-center justify-between gap-3"><div><h3 className="font-semibold">Evidence-grounded correction</h3><p className="mt-1 text-xs text-slate-400">Persisted correction {correctionDraft.id}. Inspect the generated text before independently retesting it.</p></div><button disabled={busy} onClick={retestCorrection} className="rounded-lg bg-teal-300 px-4 py-2.5 text-xs font-bold text-[#06201f] disabled:opacity-40">{busy ? "Retesting…" : "Run independent retest"}</button></div><div className="mt-4 whitespace-pre-wrap rounded-xl border border-white/[.07] bg-[#0b1828] p-4 text-xs leading-6 text-slate-200">{correctionDraft.response}</div>{retestResult && <div role="status" className="mt-3 rounded-lg border border-teal-300/15 bg-teal-300/[.05] p-3 text-xs leading-5 text-teal-100">{retestResult}</div>}<p className="mt-3 text-[10px] leading-4 text-slate-500">A SUPPORTED retest is the independent verifier’s evidence-conditioned assessment, not a guarantee of truth. The original Failure Card remains preserved.</p></section>}
          <section id="persona-tertiary" className="scroll-mt-24 rounded-2xl border border-white/[.08] bg-[#101e30] p-6"><div className="flex flex-wrap items-center justify-between gap-2"><div><h3 className="font-semibold">Retrieval regression benchmark</h3><p className="mt-1 text-xs text-slate-400">Recall@5, mean reciprocal rank and NDCG@5 on the built-in hand-labelled fixture.</p></div><span className="text-[10px] text-amber-200">Smoke benchmark · not held-out</span></div>
            {!retrievalEvaluation ? <p className="mt-5 text-xs text-slate-500">Retrieval benchmark metrics are unavailable.</p> : <><div className="mt-4 grid gap-3 sm:grid-cols-3">{Object.entries(retrievalEvaluation.summary).filter(([key])=>key!=="query_count").map(([key,value])=><div key={key} className="rounded-xl border border-white/[.06] bg-[#0b1828] p-4"><p className="text-[10px] text-slate-500">{key.replaceAll("_"," ").toUpperCase()}</p><p className="mt-2 text-2xl font-semibold tabular-nums">{(value*100).toFixed(1)}%</p><div className="mt-3 h-2 overflow-hidden rounded-full bg-white/[.08]"><div className="h-full rounded-full bg-cyan-300" style={{width:`${Math.max(0,Math.min(100,value*100))}%`}}/></div></div>)}</div><p className="mt-3 text-[10px] text-slate-500">{retrievalEvaluation.summary.query_count} labelled queries · k={retrievalEvaluation.k}</p><p className="mt-2 text-[10px] leading-4 text-amber-200/80">{retrievalEvaluation.warning}</p></>}
          </section>
          <section className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6">
            <div className="flex flex-wrap items-center justify-between gap-2"><div><h3 className="font-semibold">Verifier confidence calibration</h3><p className="mt-1 text-xs text-slate-400">Confidence is compared with independently human-adjudicated labels.</p></div><span className="text-[10px] text-violet-200">Adjudicated samples only</span></div>
            {(() => { const samples = calibrationCases.filter(item => typeof item.confidence === "number" && Number.isFinite(item.confidence) && item.confidence >= 0 && item.confidence <= 1 && ["CONTRADICTED","INSUFFICIENT_EVIDENCE"].includes(item.gold_verdict) && ["CONTRADICTED","INSUFFICIENT_EVIDENCE"].includes(item.predicted_verdict)); const bins = Array.from({length:5},(_,index)=>({lower:index/5,upper:(index+1)/5,items:samples.filter(item => item.confidence! >= index/5 && (index===4 ? item.confidence! <= 1 : item.confidence! < (index+1)/5))})); const brier = samples.length ? samples.reduce((sum,item)=>sum+Math.pow(item.confidence!-(item.predicted_verdict===item.gold_verdict?1:0),2),0)/samples.length : null; const ece = samples.length ? bins.reduce((sum,bin)=>{if(!bin.items.length)return sum;const avg=bin.items.reduce((s,item)=>s+item.confidence!,0)/bin.items.length;const acc=bin.items.filter(item=>item.predicted_verdict===item.gold_verdict).length/bin.items.length;return sum+bin.items.length/samples.length*Math.abs(avg-acc)},0) : null; return samples.length < 10 ? <p className="mt-4 rounded-lg border border-amber-300/20 bg-amber-300/[.04] p-3 text-xs leading-5 text-amber-100/80">Calibration is withheld until at least 10 eligible human-adjudicated samples with valid confidence are available. Current eligible sample count: {samples.length}.</p> : <><div className="mt-4 grid gap-3 sm:grid-cols-3"><div className="rounded-xl border border-white/[.06] p-4"><p className="text-[10px] text-slate-500">Brier score</p><p className="mt-2 text-2xl font-semibold tabular-nums">{brier!.toFixed(3)}</p></div><div className="rounded-xl border border-white/[.06] p-4"><p className="text-[10px] text-slate-500">Expected calibration error</p><p className="mt-2 text-2xl font-semibold tabular-nums">{(ece!*100).toFixed(1)}%</p></div><div className="rounded-xl border border-white/[.06] p-4"><p className="text-[10px] text-slate-500">Eligible samples</p><p className="mt-2 text-2xl font-semibold tabular-nums">{samples.length}</p></div></div><div className="mt-4 space-y-3">{bins.map((bin,index)=>{const avg=bin.items.length?bin.items.reduce((s,item)=>s+item.confidence!,0)/bin.items.length:0;const acc=bin.items.length?bin.items.filter(item=>item.predicted_verdict===item.gold_verdict).length/bin.items.length:0;return <div key={index}><div className="mb-1 flex justify-between text-[10px] text-slate-400"><span>{Math.round(bin.lower*100)}–{Math.round(bin.upper*100)}% · n={bin.items.length}</span><span>{bin.items.length ? "confidence "+Math.round(avg*100)+"% / accuracy "+Math.round(acc*100)+"%" : "No samples"}</span></div><div className="relative h-3 overflow-hidden rounded bg-white/[.06]"><div className="absolute left-0 top-0 h-full rounded bg-cyan-300/70" style={{width:(acc*100)+"%"}}/><div className="absolute top-0 h-full w-px bg-white" style={{left:(avg*100)+"%"}}/></div></div>})}</div><p className="mt-3 text-[10px] leading-4 text-slate-500">Bars show observed accuracy; the white marker shows mean confidence. Descriptive in-sample metrics, not a held-out calibration guarantee.</p></> })()}
          </section>
          <section className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6">
            <div className="flex flex-wrap items-center justify-between gap-2"><div><h3 className="font-semibold">Language & evidence-type performance</h3><p className="mt-1 text-xs text-slate-400">Breakdowns use only consensus or third-reviewer adjudicated cases. Evidence type is used instead of attributing multi-source claims to every source.</p></div><span className="text-[10px] text-violet-200">Human-labelled · descriptive</span></div>
            {(() => { const base=calibrationCases.filter(item=>["CONTRADICTED","INSUFFICIENT_EVIDENCE"].includes(item.gold_verdict)&&["CONTRADICTED","INSUFFICIENT_EVIDENCE"].includes(item.predicted_verdict)); const groups=(field:"language"|"evidence_type")=>{const map=new Map<string,typeof base>();base.forEach(item=>{const raw=field==="language"?(item.language||"Unknown"):(item.evidence_type||"Unknown");const values=field==="evidence_type"?raw.split(",").map(v=>v.trim()).filter(Boolean):[raw.trim()||"Unknown"];values.forEach(value=>map.set(value,[...(map.get(value)||[]),item]));});return Array.from(map.entries()).map(([name,items])=>{const tp=items.filter(item=>item.predicted_verdict==="CONTRADICTED"&&item.gold_verdict==="CONTRADICTED").length;const fp=items.filter(item=>item.predicted_verdict==="CONTRADICTED"&&item.gold_verdict==="INSUFFICIENT_EVIDENCE").length;const fn=items.filter(item=>item.predicted_verdict==="INSUFFICIENT_EVIDENCE"&&item.gold_verdict==="CONTRADICTED").length;const tn=items.length-tp-fp-fn;const precision=tp+fp?tp/(tp+fp):null;const recall=tp+fn?tp/(tp+fn):null;const f1=precision!==null&&recall!==null&&precision+recall?2*precision*recall/(precision+recall):null;return {name,count:items.length,accuracy:(tp+tn)/items.length,precision,recall,f1};}).sort((a,b)=>b.count-a.count);}; const render=(heading:string,rows:ReturnType<typeof groups>)=><div className="mt-4"><h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">{heading}</h4>{rows.length===0?<p className="rounded-lg border border-white/[.06] p-3 text-xs text-slate-500">No adjudicated samples available.</p>:<div className="overflow-x-auto"><table className="w-full min-w-[520px] text-left text-[11px]"><thead className="text-slate-500"><tr><th className="p-2">Group</th><th className="p-2">Samples</th><th className="p-2">Accuracy</th><th className="p-2">Precision</th><th className="p-2">Recall</th><th className="p-2">F1</th></tr></thead><tbody>{rows.map(row=><tr key={row.name} className="border-t border-white/[.06]"><td className="p-2 text-slate-200">{row.name}</td><td className="p-2 tabular-nums">{row.count}</td><td className="p-2 tabular-nums">{row.count<5?"—":(row.accuracy*100).toFixed(1)+"%"}</td><td className="p-2 tabular-nums">{row.count<5||row.precision===null?"—":(row.precision*100).toFixed(1)+"%"}</td><td className="p-2 tabular-nums">{row.count<5||row.recall===null?"—":(row.recall*100).toFixed(1)+"%"}</td><td className="p-2 tabular-nums">{row.count<5||row.f1===null?"—":(row.f1*100).toFixed(1)+"%"}</td></tr>)}</tbody></table></div>}</div>; return <>{render("By language",groups("language"))}{render("By evidence-source type",groups("evidence_type"))}<p className="mt-3 text-[10px] leading-4 text-slate-500">Groups with fewer than 5 samples show counts but suppress performance scores. Multi-type cases contribute to each listed evidence type; therefore evidence-type sample counts can overlap. This is not a source-level causal attribution.</p></>; })()}
          </section>
          <section className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6">
            <div className="flex flex-wrap items-center justify-between gap-3"><div><h3 className="font-semibold">Experiment comparison and exports</h3><p className="mt-1 text-xs text-slate-400">Compare persisted human-adjudicated metrics across experiments. Export the same displayed records for offline analysis.</p></div><div className="flex gap-2"><button disabled={!evaluations.length} onClick={() => exportEvaluationData('csv')} className="rounded-lg border border-white/10 px-3 py-2 text-[11px] font-medium text-slate-200 disabled:opacity-40">Export CSV</button><button disabled={!evaluations.length} onClick={() => exportEvaluationData('json')} className="rounded-lg border border-white/10 px-3 py-2 text-[11px] font-medium text-slate-200 disabled:opacity-40">Export JSON</button></div></div>
            {evaluations.length < 2 ? <p className="mt-4 text-xs text-slate-500">Create and review at least two experiments to compare their measured metrics. No values are fabricated.</p> : <div className="mt-4 overflow-x-auto"><table className="w-full min-w-[680px] text-left text-xs"><thead className="text-[10px] uppercase tracking-wider text-slate-500"><tr><th className="p-2">Experiment</th><th className="p-2">N</th><th className="p-2">Precision</th><th className="p-2">Recall</th><th className="p-2">F1</th><th className="p-2">Accuracy</th><th className="p-2">Export</th></tr></thead><tbody>{evaluations.map(item=><tr key={item.experiment_id} className="border-t border-white/[.06]"><td className="p-2"><div className="font-medium text-slate-200">{experiments.find(e=>e.id===item.experiment_id)?.name ?? item.experiment_id}</div><div className="text-[9px] text-slate-500">{item.experiment_id}</div></td><td className="p-2 tabular-nums">{item.sample_size}</td>{[item.metrics.precision,item.metrics.recall,item.metrics.f1,item.metrics.accuracy].map((value,index)=><td key={index} className="p-2 tabular-nums">{value===null?'—':(value*100).toFixed(1)+'%'}</td>)}<td className="p-2"><button onClick={()=>exportExperimentBundle(item.experiment_id)} className="rounded-md border border-white/10 px-2 py-1 text-[10px] text-teal-200">JSON bundle</button></td></tr>)}</tbody></table><p className="mt-3 text-[10px] text-amber-200">Compare only runs with compatible datasets, labels and evaluation protocols. These are in-sample descriptive results.</p></div>}
          </section>
          <section className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6"><div className="flex flex-wrap items-center justify-between gap-2"><div><h3 className="font-semibold">Human-adjudicated evaluation</h3><p className="mt-1 text-xs text-slate-400">Metrics use only claims with a human CONFIRMED or OVERTURNED decision. No labels means no score.</p></div><span className="text-[10px] text-violet-200">In-sample · descriptive</span></div>
            {evaluations.length===0 ? <p className="mt-5 text-xs text-slate-500">No experiment evaluation records available.</p> : evaluations.map(item=><article key={item.experiment_id} className="mt-4 rounded-xl border border-white/[.07] bg-[#0b1828] p-4"><div className="flex flex-wrap items-center justify-between gap-2"><div><p className="text-xs font-semibold">{experiments.find(e=>e.id===item.experiment_id)?.name ?? item.experiment_id}</p><p className="mt-1 text-[10px] text-slate-500">{item.experiment_id} · {item.sample_size} human-labelled claims</p></div><span className={item.status==='MEASURED'?'text-[10px] text-teal-200':'text-[10px] text-amber-200'}>{item.status.replaceAll('_',' ')}</span></div>
              {item.sample_size===0 ? <p className="mt-3 text-xs text-slate-400">Not enough human labels to calculate evaluation metrics.</p> : <><div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">{[{name:'Precision',value:item.metrics.precision},{name:'Recall',value:item.metrics.recall},{name:'F1',value:item.metrics.f1},{name:'Accuracy',value:item.metrics.accuracy}].map(metric=><div key={metric.name} className="rounded-lg border border-white/[.06] p-3"><p className="text-[10px] text-slate-500">{metric.name}</p><p className="mt-2 text-lg font-semibold">{metric.value===null?'—':`${(metric.value*100).toFixed(1)}%`}</p></div>)}</div>
                <div className="mt-5 rounded-xl border border-white/[.06] bg-[#081321] p-4">
                  <div className="flex items-center justify-between gap-3"><p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">Metric comparison</p><span className="text-[9px] text-slate-500">0–100% scale</span></div>
                  <div className="mt-4 space-y-3">{[{name:'Precision',value:item.metrics.precision},{name:'Recall',value:item.metrics.recall},{name:'F1 score',value:item.metrics.f1},{name:'Accuracy',value:item.metrics.accuracy}].map(metric=><div key={metric.name} className="grid grid-cols-[76px_1fr_42px] items-center gap-3"><span className="text-[10px] text-slate-400">{metric.name}</span><div className="h-2 overflow-hidden rounded-full bg-white/[.07]"><div className="h-full rounded-full bg-teal-300" style={{width:metric.value===null?'0%':`${Math.max(0,Math.min(100,metric.value*100))}%`}}/></div><span className="text-right text-[10px] tabular-nums text-slate-300">{metric.value===null?'—':`${(metric.value*100).toFixed(1)}%`}</span></div>)}</div>
                </div>
                <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">{[{label:'True positive',value:item.denominators.tp},{label:'False positive',value:item.denominators.fp},{label:'True negative',value:item.denominators.tn},{label:'False negative',value:item.denominators.fn}].map(cell=><div key={cell.label} className="rounded-lg border border-white/[.06] p-3"><p className="text-[9px] text-slate-500">{cell.label}</p><p className="mt-1 text-base font-semibold tabular-nums">{cell.value}</p></div>)}</div>
                <p className="mt-3 text-[10px] text-slate-500">Confusion counts · TP {item.denominators.tp} · FP {item.denominators.fp} · TN {item.denominators.tn} · FN {item.denominators.fn}</p>
                <div className="mt-4 grid gap-4 lg:grid-cols-2">
                  <div className="rounded-xl border border-white/[.06] bg-[#081321] p-4">
                    <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">Per-class metrics</p>
                    {([{name:'Contradicted',tp:item.denominators.tp,fp:item.denominators.fp,fn:item.denominators.fn},{name:'Insufficient evidence',tp:item.denominators.tn,fp:item.denominators.fn,fn:item.denominators.fp}] as const).map(cls=>{const precision=cls.tp+cls.fp?cls.tp/(cls.tp+cls.fp):null;const recall=cls.tp+cls.fn?cls.tp/(cls.tp+cls.fn):null;const f1=precision!==null&&recall!==null&&precision+recall?2*precision*recall/(precision+recall):null;return <div key={cls.name} className="mt-3"><p className="mb-2 text-[11px] font-medium text-slate-300">{cls.name}</p><div className="grid grid-cols-3 gap-2">{[{label:'Precision',value:precision},{label:'Recall',value:recall},{label:'F1',value:f1}].map(metric=><div key={metric.label} className="rounded-lg border border-white/[.05] p-2"><p className="text-[9px] text-slate-500">{metric.label}</p><p className="mt-1 text-sm font-semibold tabular-nums">{metric.value===null?'—':(metric.value*100).toFixed(1)+'%'}</p></div>)}</div></div>})}
                    <p className="mt-3 text-[9px] leading-4 text-slate-500">One-vs-rest scores derived from the displayed binary confusion counts. A dash means the denominator is zero.</p>
                  </div>
                  <div className="rounded-xl border border-white/[.06] bg-[#081321] p-4">
                    <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">Model confusion matrix</p>
                    <div className="mt-3 grid grid-cols-3 gap-1 text-center text-[9px]"><div/><div className="rounded bg-white/[.04] p-2 text-slate-400">Predicted contradicted</div><div className="rounded bg-white/[.04] p-2 text-slate-400">Predicted insufficient</div><div className="rounded bg-white/[.04] p-2 text-left text-slate-400">Actual contradicted</div><div className="rounded border border-white/[.05] p-3 text-base font-semibold tabular-nums text-slate-100" style={{background:`rgba(45,212,191,${Math.min(.55,item.denominators.tp/Math.max(1,item.sample_size))})`}}>{item.denominators.tp}</div><div className="rounded border border-white/[.05] p-3 text-base font-semibold tabular-nums text-slate-100">{item.denominators.fn}</div><div className="rounded bg-white/[.04] p-2 text-left text-slate-400">Actual insufficient</div><div className="rounded border border-white/[.05] p-3 text-base font-semibold tabular-nums text-slate-100">{item.denominators.fp}</div><div className="rounded border border-white/[.05] p-3 text-base font-semibold tabular-nums text-slate-100" style={{background:`rgba(45,212,191,${Math.min(.55,item.denominators.tn/Math.max(1,item.sample_size))})`}}>{item.denominators.tn}</div></div>
                    <p className="mt-3 text-[9px] text-slate-500">Rows: human adjudication · Columns: verifier prediction</p>
                  </div>
                </div></>}
            </article>)}
          </section>
          <section className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6">
            <h3 className="font-semibold">Reviewer agreement and annotation quality</h3>
            <p className="mt-1 text-xs text-slate-400">Pairwise agreement uses the first two distinct reviewer labels on comparable factual decisions. It is not a measure of model accuracy.</p>
            {!annotationAgreement ? <p className="mt-4 text-xs text-slate-500">Agreement data is not available yet.</p> : <><div className="mt-4 grid gap-3 sm:grid-cols-3"><div className="rounded-xl border border-white/[.06] p-4"><p className="text-[10px] text-slate-500">Double-reviewed cases</p><p className="mt-2 text-2xl font-semibold">{annotationAgreement.double_annotated_case_count}</p></div><div className="rounded-xl border border-white/[.06] p-4"><p className="text-[10px] text-slate-500">Observed agreement</p><p className="mt-2 text-2xl font-semibold">{annotationAgreement.observed_agreement===null?'—':(annotationAgreement.observed_agreement*100).toFixed(1)+'%'}</p></div><div className="rounded-xl border border-white/[.06] p-4"><p className="text-[10px] text-slate-500">Cohen's kappa</p><p className="mt-2 text-2xl font-semibold">{annotationAgreement.cohen_kappa===null?'—':annotationAgreement.cohen_kappa.toFixed(3)}</p></div></div>
              <div className="mt-4 rounded-xl border border-white/[.06] bg-[#0b1828] p-4">
                <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">Reviewer agreement</p>
                <div className="mt-4 grid gap-4 sm:grid-cols-2">
                  <div><div className="flex justify-between text-[10px]"><span className="text-slate-400">Observed agreement</span><span className="text-slate-200">{annotationAgreement.observed_agreement===null?'Not measured':`${(annotationAgreement.observed_agreement*100).toFixed(1)}%`}</span></div><div className="mt-2 h-3 overflow-hidden rounded-full bg-white/[.08]"><div className="h-full rounded-full bg-violet-300" style={{width:annotationAgreement.observed_agreement===null?'0%':`${Math.max(0,Math.min(100,annotationAgreement.observed_agreement*100))}%`}}/></div></div>
                  <div><div className="flex justify-between text-[10px]"><span className="text-slate-400">Cohen's kappa</span><span className="text-slate-200">{annotationAgreement.cohen_kappa===null?'Not measured':annotationAgreement.cohen_kappa.toFixed(3)}</span></div><div className="mt-2 h-3 overflow-hidden rounded-full bg-white/[.08]"><div className="h-full rounded-full bg-blue-300" style={{width:annotationAgreement.cohen_kappa===null?'0%':`${Math.max(0,Math.min(100,annotationAgreement.cohen_kappa*100))}%`}}/></div></div>
                </div>
                <p className="mt-4 text-[9px] leading-4 text-slate-500">Kappa is shown on a 0–100% visual scale when non-negative; the numeric value above remains authoritative. Negative kappa is clipped to zero in this bar.</p>
                <div className="mt-4"><p className="mb-2 text-[10px] font-semibold text-slate-400">Reviewer confusion matrix</p><div className="grid grid-cols-3 gap-1 text-center text-[9px]"><div/><div className="rounded bg-white/[.04] p-2 text-slate-400">R2: Contradicted</div><div className="rounded bg-white/[.04] p-2 text-slate-400">R2: Insufficient</div>{(['CONTRADICTED','INSUFFICIENT_EVIDENCE'] as const).map(row=><><div key={row} className="rounded bg-white/[.04] p-2 text-left text-slate-400">R1: {row==='CONTRADICTED'?'Contradicted':'Insufficient'}</div>{(['CONTRADICTED','INSUFFICIENT_EVIDENCE'] as const).map(col=>{const value=(annotationAgreement as any).confusion_matrix_reviewer_1_rows_reviewer_2_columns?.[row]?.[col]??0;return <div key={col} className="rounded border border-white/[.05] p-3 text-sm font-semibold tabular-nums text-slate-100" style={{background:`rgba(45,212,191,${Math.min(.55,value/Math.max(1,annotationAgreement.double_annotated_case_count))})`}}>{value}</div>;})}</>)}</div></div>
              </div>
              <div className="mt-4 rounded-xl border border-white/[.06] p-4"><p className="text-xs font-semibold">Excluded from agreement</p><p className="mt-2 text-[11px] text-slate-400">Not double-reviewed: {annotationAgreement.excluded.not_double_reviewed} · Duplicate reviewer label: {annotationAgreement.excluded.duplicate_reviewer} · Unsupported decision: {annotationAgreement.excluded.unsupported_decision}</p></div><ul className="mt-3 list-disc space-y-1 pl-5 text-[10px] leading-5 text-slate-500">{annotationAgreement.limitations.map((limitation,index)=><li key={index}>{limitation}</li>)}</ul></>}
          </section>
          <section className="rounded-2xl border border-violet-300/15 bg-[#101e30] p-6">
            <div className="flex flex-wrap items-center justify-between gap-2"><div><h3 className="font-semibold">Curated evidence corpus</h3><p className="mt-1 text-xs text-slate-400">Paste trusted source text or fetch a public HTTPS HTML page by URL. Every indexed passage retains its original source URL.</p></div><span className="rounded-lg border border-white/10 px-3 py-2 text-[10px] text-violet-200">{evidenceSources.length} sources · {evidenceSources.reduce((n,item)=>n+item.passage_count,0)} passages</span></div>
            <div className="mt-5 grid gap-3">
              <label className="text-xs text-slate-300">Source title<input value={evidenceTitle} onChange={e=>setEvidenceTitle(e.target.value)} placeholder="e.g. WHO — Diabetes fact sheet" className="mt-2 w-full rounded-lg border border-white/10 bg-[#0b1828] px-3 py-2.5 text-xs outline-none focus:border-violet-300/50"/></label>
              <label className="text-xs text-slate-300">Source URL<input value={evidenceUrl} onChange={e=>setEvidenceUrl(e.target.value)} placeholder="https://…" className="mt-2 w-full rounded-lg border border-white/10 bg-[#0b1828] px-3 py-2.5 text-xs outline-none focus:border-violet-300/50"/></label><div className="flex flex-wrap gap-2"><button disabled={busy||!evidenceUrl.trim().startsWith("https://")} onClick={ingestWebsite} className="rounded-lg border border-violet-300/30 px-4 py-2.5 text-xs font-semibold text-violet-200 disabled:opacity-40">{busy?"Fetching…":"Fetch website and index passages"}</button><span className="self-center text-[10px] text-slate-500">Public HTTPS HTML pages only; redirects and private hosts are rejected.</span></div>
              <label className="text-xs text-slate-300">Evidence text <textarea value={evidenceText} onChange={e=>setEvidenceText(e.target.value)} rows={5} placeholder="Paste relevant source text with enough context to preserve meaning (minimum 30 characters)." className="mt-2 w-full rounded-lg border border-white/10 bg-[#0b1828] px-3 py-3 text-xs leading-5 outline-none focus:border-violet-300/50"/></label>
            </div>
            <div className="mt-3 flex flex-wrap items-center justify-between gap-3"><p className="text-[10px] text-slate-500">Use authoritative sources and respect their licence/terms. Retrieval currently uses lexical BM25, not semantic multilingual search.</p><button disabled={busy||evidenceTitle.trim().length<3||evidenceText.trim().length<30} onClick={addEvidence} className="rounded-lg bg-violet-300 px-4 py-2.5 text-xs font-bold text-[#17132c] disabled:opacity-40">{busy?'Saving…':'Add to evidence corpus'}</button></div>
            <div className="mt-6 border-t border-white/[.07] pt-5"><h4 className="text-sm font-semibold">Search indexed evidence</h4><div className="mt-3 flex flex-col gap-2 sm:flex-row"><input value={evidenceQuery} onChange={e=>setEvidenceQuery(e.target.value)} onKeyDown={e=>{if(e.key==='Enter')searchEvidence();}} placeholder="Search a claim or key phrase…" className="min-w-0 flex-1 rounded-lg border border-white/10 bg-[#0b1828] px-3 py-2.5 text-xs outline-none focus:border-violet-300/50"/><button onClick={searchEvidence} disabled={evidenceQuery.trim().length<2} className="rounded-lg border border-violet-300/20 px-4 py-2.5 text-xs text-violet-200 disabled:opacity-40">Search passages</button></div>
              {evidenceMatches.length>0&&<div className="mt-3 space-y-2">{evidenceMatches.map(item=><article key={item.passage_id} className="rounded-lg border border-white/[.07] bg-[#0b1828] p-3"><div className="flex flex-wrap justify-between gap-2"><b className="text-xs text-violet-200">{item.title}</b><span className="text-[10px] text-slate-500">BM25 score {item.score}</span></div><p className="mt-2 text-xs leading-5 text-slate-300">{item.text}</p>{item.source_url&&<a href={item.source_url} target="_blank" rel="noreferrer" className="mt-2 inline-block text-[10px] text-violet-200 underline">Open source</a>}</article>)}</div>}
              {evidenceQuery.trim().length>=2&&evidenceMatches.length===0&&<p className="mt-3 text-xs text-slate-500">No matching passages yet. Add relevant source material above, then search again.</p>}
            </div>
            <div className="mt-5 border-t border-white/[.07] pt-5"><h4 className="text-sm font-semibold">Indexed sources</h4>{evidenceSources.length===0?<p className="mt-3 rounded-lg border border-dashed border-white/10 p-4 text-xs text-slate-500">Evidence corpus is empty. Add a curated source to begin building a traceable knowledge base.</p>:<div className="mt-3 space-y-2">{evidenceSources.map(source=><div key={source.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-white/[.07] bg-[#0b1828] p-3"><div><p className="text-xs font-medium">{source.title}</p><p className="mt-1 text-[10px] text-slate-500">{source.publisher||'Publisher not recorded'} · {source.language} · {source.id}</p>{source.source_url&&<a href={source.source_url} target="_blank" rel="noreferrer" className="mt-1 inline-block text-[10px] text-violet-200 underline">View source</a>}</div><span className="text-[10px] text-slate-400">{source.passage_count} passages</span></div>)}</div>}</div>
          </section>
          <section className="rounded-2xl border border-white/[.08] bg-[#101e30] p-6"><h3 className="font-semibold">Language coverage inventory</h3><p className="mt-1 text-xs text-slate-400">Provider capability is not the same as ProofLoop validation.</p><div className="mt-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">{languageRegistry.map(lang=><div key={lang.code} className="flex justify-between rounded-lg border border-white/[.06] bg-[#0b1828] px-3 py-2 text-xs"><span>{lang.name}</span><span className="text-amber-200">NOT TESTED</span></div>)}</div></section>
        </div>}
        {persona === 'meena' && <div id="persona-top" className="space-y-6">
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
        <footer className="mt-8 flex flex-col justify-between gap-2 border-t border-white/[.07] pt-5 text-[11px] text-slate-600 sm:flex-row"><span>ProofLoop · Research build · 0.1.0</span><span>Scientific integrity over impressive-looking numbers.</span></footer>
      </div>
    </section>

    {showPersonaPicker && portalReady && createPortal(<div className="fixed inset-0 z-[10000] flex items-center justify-center overflow-y-auto bg-[#050b14]/90 p-4 backdrop-blur-xl"><div role="dialog" aria-modal="true" aria-labelledby="persona-title" className="my-auto w-full max-w-5xl rounded-3xl border border-white/10 bg-[#0d1b2d] p-6 shadow-2xl md:p-9"><div className="mx-auto max-w-2xl text-center"><div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-teal-400/10 text-teal-300"><Sparkles size={23}/></div><p className="text-[10px] font-semibold uppercase tracking-[.28em] text-teal-300">A workspace shaped around you</p><h2 id="persona-title" className="mt-3 text-3xl font-semibold tracking-tight md:text-4xl">How will you use <span className="text-teal-300">ProofLoop?</span></h2><p className="mt-3 text-sm leading-6 text-slate-400">Choose the perspective that best describes you. You can switch personas anytime; all roles use the same reliability engine.</p></div><div className="mt-8 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{personas.map(item => { const Icon=item.icon; return <button key={item.id} onClick={() => choosePersona(item.id)} className="group relative overflow-hidden rounded-2xl border border-white/10 bg-[#101f32] p-5 text-left transition duration-300 hover:-translate-y-1 hover:border-teal-300/40 hover:bg-[#14263b] hover:shadow-2xl focus-visible:outline-teal-300"><div className="absolute inset-x-0 top-0 h-24 bg-gradient-to-br from-teal-400/10 to-blue-400/5"/><div className="relative"><div className="flex items-center justify-between"><span className="flex h-11 w-11 items-center justify-center rounded-xl border border-white/10 bg-[#0b1828] text-teal-200"><Icon size={20}/></span><ArrowUpRight size={16} className="text-slate-600 transition group-hover:-translate-y-1 group-hover:translate-x-1 group-hover:text-teal-300"/></div><p className="mt-5 text-xl font-semibold">{item.name}</p><p className="mt-0.5 text-xs font-medium text-teal-300">{item.role}</p><p className="mt-4 text-sm font-medium text-slate-200">“{item.tagline}”</p><p className="mt-2 min-h-[76px] text-xs leading-5 text-slate-400">{item.description}</p><div className="mt-4 border-t border-white/[.07] pt-3 text-[10px] font-medium uppercase tracking-wider text-slate-500">{item.focus}</div></div></button>; })}</div><p className="mt-6 text-center text-[11px] text-slate-500">Personas are representative journeys, not real user profiles. Change your choice anytime from the top bar.</p></div></div>, document.body)}
    {showCreate && portalReady && createPortal(<div className="fixed inset-0 z-[10000] flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm" onMouseDown={e=>{if(e.target===e.currentTarget)setShowCreate(false);}}><div role="dialog" aria-modal="true" aria-labelledby="experiment-dialog-title" className="w-full max-w-lg rounded-2xl border border-white/10 bg-[#101e30] p-6 shadow-2xl"><div className="flex items-start justify-between"><div><h3 id="experiment-dialog-title" className="text-lg font-semibold">Configure an experiment</h3><p className="mt-1 text-xs text-slate-400">The first milestone begins with five reviewable questions.</p></div><button onClick={() => setShowCreate(false)} className="text-slate-400 hover:text-white">✕</button></div><label className="mt-6 block text-xs font-medium text-slate-300">Experiment name<input value={experimentName} onChange={e=>setExperimentName(e.target.value)} placeholder="e.g. Indic code-mix factuality pilot" className="mt-2 w-full rounded-xl border border-white/10 bg-[#0b1828] px-3 py-3 text-sm outline-none focus:border-teal-400"/></label><label className="mt-4 block text-xs font-medium text-slate-300">Input language<select value={language} onChange={e=>setLanguage(e.target.value)} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0b1828] px-3 py-3 text-sm outline-none focus:border-teal-400">{(languageRegistry.length ? languageRegistry : [{name:'English',code:'en-IN'}]).map(item=><option key={item.code} value={item.name}>{item.name} ({item.code})</option>)}</select></label><label className="mt-4 block text-xs font-medium text-slate-300">Writing format<select value={writingFormat} onChange={e=>setWritingFormat(e.target.value)} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0b1828] px-3 py-3 text-sm outline-none focus:border-teal-400"><option value="native">Native script</option><option value="romanized">Romanized</option><option value="code_mixed">Code-mixed</option></select></label><p className="mt-2 text-[10px] leading-4 text-slate-500">All languages and formats can be selected. Provider support and actual evaluation status are displayed separately; selecting a language does not imply validated accuracy.</p><div className="mt-4 rounded-xl border border-white/10 bg-[#0b1828] p-3 text-xs leading-5 text-slate-300">Provider status: <b className={providerConfigured ? 'text-teal-300' : 'text-amber-300'}>{providerConfigured ? 'Sarvam connected' : 'Not configured'}</b>. Provider credentials stay on the server; never place API keys in the browser.</div>{notice&&<p className="mt-3 text-xs text-slate-300">{notice}</p>}{createdExperimentId && <div className="mt-4 rounded-xl border border-teal-400/15 p-3"><div className="text-xs font-semibold text-teal-200">Experiment {createdExperimentId}</div><button disabled={busy || !providerConfigured} onClick={generateQuestions} className="mt-3 rounded-lg bg-teal-400 px-3 py-2 text-xs font-bold text-[#05201f] disabled:opacity-40">{busy ? 'Working…' : 'Generate five questions'}</button>{questions.map(question=><div key={question.id} className="mt-3 rounded-lg border border-white/10 bg-[#0b1828] p-3"><div className="text-xs leading-5">{question.question_text}</div><div className="mt-2 flex items-center justify-between"><span className="text-[10px] text-slate-500">{question.challenge_type} · {question.difficulty}</span><button onClick={()=>approveQuestion(question)} className="rounded-md border border-teal-400/20 px-2 py-1 text-[10px] text-teal-300">{question.status === 'APPROVED' ? 'Approved ✓' : 'Approve question'}</button>{question.status === 'APPROVED' && <span className="text-[10px] text-blue-200">Available in Ravi's review desk</span>}</div></div>)}{questions.length>0 && <button disabled={busy || !questions.some(q=>q.status==='APPROVED')} onClick={runApprovedQuestions} className="mt-3 w-full rounded-lg bg-blue-500 px-3 py-2.5 text-xs font-bold text-white disabled:opacity-40">Run approved questions × 3</button>}{runSummary&&<p className="mt-2 text-xs text-teal-300">{runSummary}</p>}</div>}<div className="mt-6 flex justify-end gap-2"><button onClick={()=>setShowCreate(false)} className="rounded-xl border border-white/10 px-4 py-2.5 text-xs text-slate-300">Close</button><button onClick={startExperiment} className="rounded-xl bg-teal-400 px-4 py-2.5 text-xs font-bold text-[#05201f]">Save configuration</button></div></div></div>, document.body)}
  </main>;
}
