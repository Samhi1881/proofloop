'use client';

import { useEffect, useState } from 'react';
import PersonaNavigation from '@/components/PersonaNavigation';
import MeenaWorkspace from '@/components/MeenaWorkspace';
import RaviWorkspace from '@/components/RaviWorkspace';
import AnanyaWorkspace from '@/components/AnanyaWorkspace';
import FarahWorkspace from '@/components/FarahWorkspace';
import { createPortal } from 'react-dom';
import { Activity, ArrowUpRight, BadgeCheck, BookOpenCheck, ChevronDown, CircleHelp, FlaskConical, Gauge, Globe2, LayoutDashboard, ListChecks, Plus, Search, ShieldAlert, ShieldCheck, SlidersHorizontal, Sparkles, Workflow } from 'lucide-react';

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL || 'http://127.0.0.1:8001').replace(/\/$/, '');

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
      <PersonaNavigation persona={persona} onNavigate={(label, target) => { const section = document.getElementById(target); section?.scrollIntoView({ behavior: 'smooth', block: 'start' }); setActive(label); }} />>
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
        <AnanyaWorkspace providerConfigured={providerConfigured} checkQuestion={checkQuestion} onQuestionChange={setCheckQuestion} language={language} onLanguageChange={setLanguage} languageRegistry={languageRegistry} busy={busy} checkResult={checkResult} onRunQuickCheck={runQuickCheck} claims={claims} reviewerLabel={reviewerLabel} onReviewerLabelChange={setReviewerLabel} reviewNotes={reviewNotes} onReviewNotesChange={setReviewNotes} onReviewClaim={reviewClaim} onStartCheck={()=>{setActive('New experiment');setShowCreate(true);}} />
        <RaviWorkspace matrixVariants={matrixVariants} approvedQuestions={approvedQuestions} matrixQuestionId={matrixQuestionId} onMatrixQuestionChange={setMatrixQuestionId} languageRegistry={languageRegistry} matrixLanguageCodes={matrixLanguageCodes} onLanguageCodesChange={setMatrixLanguageCodes} matrixFormats={matrixFormats} onFormatsChange={setMatrixFormats} busy={busy} onCreateMatrix={(question)=>createLanguageMatrix(question,question.experiment_id)} reviewerLabel={languageReviewerLabel} onReviewerLabelChange={setLanguageReviewerLabel} reviewerNotes={languageReviewerNotes} onReviewerNotesChange={setLanguageReviewerNotes} correctedText={languageCorrectedText} onCorrectedTextChange={setLanguageCorrectedText} onReviewVariant={reviewVariant} />
        <FarahWorkspace experiments={experiments} claims={claims} failureCards={failureCards} correctionDraft={correctionDraft} busy={busy} retestResult={retestResult} retrievalEvaluation={retrievalEvaluation} calibrationCases={calibrationCases} evaluations={evaluations} annotationAgreement={annotationAgreement} evidenceSources={evidenceSources} evidenceTitle={evidenceTitle} evidenceUrl={evidenceUrl} evidenceText={evidenceText} evidenceQuery={evidenceQuery} evidenceMatches={evidenceMatches} languageRegistry={languageRegistry} onCorrectCard={correctCard} onRetestCorrection={retestCorrection} onExportEvaluationData={exportEvaluationData} onExportExperimentBundle={exportExperimentBundle} onIngestWebsite={ingestWebsite} onAddEvidence={addEvidence} onSearchEvidence={searchEvidence} onStartExperiment={()=>{setActive('New experiment');setShowCreate(true);}} onEvidenceTitleChange={setEvidenceTitle} onEvidenceUrlChange={setEvidenceUrl} onEvidenceTextChange={setEvidenceText} onEvidenceQueryChange={setEvidenceQuery} />
        {persona === 'meena' && <MeenaWorkspace claims={claims} teacherSearch={teacherSearch} teacherFilter={teacherFilter} onSearchChange={setTeacherSearch} onFilterChange={setTeacherFilter} onNotice={setNotice} />}
        <footer className="mt-8 flex flex-col justify-between gap-2 border-t border-white/[.07] pt-5 text-[11px] text-slate-600 sm:flex-row"><span>ProofLoop · Research build · 0.1.0</span><span>Scientific integrity over impressive-looking numbers.</span></footer>
      </div>
    </section>

    {showPersonaPicker && portalReady && createPortal(<div className="fixed inset-0 z-[10000] flex items-center justify-center overflow-y-auto bg-[#050b14]/90 p-4 backdrop-blur-xl"><div role="dialog" aria-modal="true" aria-labelledby="persona-title" className="my-auto w-full max-w-5xl rounded-3xl border border-white/10 bg-[#0d1b2d] p-6 shadow-2xl md:p-9"><div className="mx-auto max-w-2xl text-center"><div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-teal-400/10 text-teal-300"><Sparkles size={23}/></div><p className="text-[10px] font-semibold uppercase tracking-[.28em] text-teal-300">A workspace shaped around you</p><h2 id="persona-title" className="mt-3 text-3xl font-semibold tracking-tight md:text-4xl">How will you use <span className="text-teal-300">ProofLoop?</span></h2><p className="mt-3 text-sm leading-6 text-slate-400">Choose the perspective that best describes you. You can switch personas anytime; all roles use the same reliability engine.</p></div><div className="mt-8 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{personas.map(item => { const Icon=item.icon; return <button key={item.id} onClick={() => choosePersona(item.id)} className="group relative overflow-hidden rounded-2xl border border-white/10 bg-[#101f32] p-5 text-left transition duration-300 hover:-translate-y-1 hover:border-teal-300/40 hover:bg-[#14263b] hover:shadow-2xl focus-visible:outline-teal-300"><div className="absolute inset-x-0 top-0 h-24 bg-gradient-to-br from-teal-400/10 to-blue-400/5"/><div className="relative"><div className="flex items-center justify-between"><span className="flex h-11 w-11 items-center justify-center rounded-xl border border-white/10 bg-[#0b1828] text-teal-200"><Icon size={20}/></span><ArrowUpRight size={16} className="text-slate-600 transition group-hover:-translate-y-1 group-hover:translate-x-1 group-hover:text-teal-300"/></div><p className="mt-5 text-xl font-semibold">{item.name}</p><p className="mt-0.5 text-xs font-medium text-teal-300">{item.role}</p><p className="mt-4 text-sm font-medium text-slate-200">“{item.tagline}”</p><p className="mt-2 min-h-[76px] text-xs leading-5 text-slate-400">{item.description}</p><div className="mt-4 border-t border-white/[.07] pt-3 text-[10px] font-medium uppercase tracking-wider text-slate-500">{item.focus}</div></div></button>; })}</div><p className="mt-6 text-center text-[11px] text-slate-500">Personas are representative journeys, not real user profiles. Change your choice anytime from the top bar.</p></div></div>, document.body)}
    {showCreate && portalReady && createPortal(<div className="fixed inset-0 z-[10000] flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm" onMouseDown={e=>{if(e.target===e.currentTarget)setShowCreate(false);}}><div role="dialog" aria-modal="true" aria-labelledby="experiment-dialog-title" className="w-full max-w-lg rounded-2xl border border-white/10 bg-[#101e30] p-6 shadow-2xl"><div className="flex items-start justify-between"><div><h3 id="experiment-dialog-title" className="text-lg font-semibold">Configure an experiment</h3><p className="mt-1 text-xs text-slate-400">The first milestone begins with five reviewable questions.</p></div><button onClick={() => setShowCreate(false)} className="text-slate-400 hover:text-white">✕</button></div><label className="mt-6 block text-xs font-medium text-slate-300">Experiment name<input value={experimentName} onChange={e=>setExperimentName(e.target.value)} placeholder="e.g. Indic code-mix factuality pilot" className="mt-2 w-full rounded-xl border border-white/10 bg-[#0b1828] px-3 py-3 text-sm outline-none focus:border-teal-400"/></label><label className="mt-4 block text-xs font-medium text-slate-300">Input language<select value={language} onChange={e=>setLanguage(e.target.value)} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0b1828] px-3 py-3 text-sm outline-none focus:border-teal-400">{(languageRegistry.length ? languageRegistry : [{name:'English',code:'en-IN'}]).map(item=><option key={item.code} value={item.name}>{item.name} ({item.code})</option>)}</select></label><label className="mt-4 block text-xs font-medium text-slate-300">Writing format<select value={writingFormat} onChange={e=>setWritingFormat(e.target.value)} className="mt-2 w-full rounded-xl border border-white/10 bg-[#0b1828] px-3 py-3 text-sm outline-none focus:border-teal-400"><option value="native">Native script</option><option value="romanized">Romanized</option><option value="code_mixed">Code-mixed</option></select></label><p className="mt-2 text-[10px] leading-4 text-slate-500">All languages and formats can be selected. Provider support and actual evaluation status are displayed separately; selecting a language does not imply validated accuracy.</p><div className="mt-4 rounded-xl border border-white/10 bg-[#0b1828] p-3 text-xs leading-5 text-slate-300">Provider status: <b className={providerConfigured ? 'text-teal-300' : 'text-amber-300'}>{providerConfigured ? 'Sarvam connected' : 'Not configured'}</b>. Provider credentials stay on the server; never place API keys in the browser.</div>{notice&&<p className="mt-3 text-xs text-slate-300">{notice}</p>}{createdExperimentId && <div className="mt-4 rounded-xl border border-teal-400/15 p-3"><div className="text-xs font-semibold text-teal-200">Experiment {createdExperimentId}</div><button disabled={busy || !providerConfigured} onClick={generateQuestions} className="mt-3 rounded-lg bg-teal-400 px-3 py-2 text-xs font-bold text-[#05201f] disabled:opacity-40">{busy ? 'Working…' : 'Generate five questions'}</button>{questions.map(question=><div key={question.id} className="mt-3 rounded-lg border border-white/10 bg-[#0b1828] p-3"><div className="text-xs leading-5">{question.question_text}</div><div className="mt-2 flex items-center justify-between"><span className="text-[10px] text-slate-500">{question.challenge_type} · {question.difficulty}</span><button onClick={()=>approveQuestion(question)} className="rounded-md border border-teal-400/20 px-2 py-1 text-[10px] text-teal-300">{question.status === 'APPROVED' ? 'Approved ✓' : 'Approve question'}</button>{question.status === 'APPROVED' && <span className="text-[10px] text-blue-200">Available in Ravi's review desk</span>}</div></div>)}{questions.length>0 && <button disabled={busy || !questions.some(q=>q.status==='APPROVED')} onClick={runApprovedQuestions} className="mt-3 w-full rounded-lg bg-blue-500 px-3 py-2.5 text-xs font-bold text-white disabled:opacity-40">Run approved questions × 3</button>}{runSummary&&<p className="mt-2 text-xs text-teal-300">{runSummary}</p>}</div>}<div className="mt-6 flex justify-end gap-2"><button onClick={()=>setShowCreate(false)} className="rounded-xl border border-white/10 px-4 py-2.5 text-xs text-slate-300">Close</button><button onClick={startExperiment} className="rounded-xl bg-teal-400 px-4 py-2.5 text-xs font-bold text-[#05201f]">Save configuration</button></div></div></div>, document.body)}
  </main>;
}
