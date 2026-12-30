'use client';

type PersonaNavigationItem = {
  label: string;
  target: string;
  hint: string;
};

const personaNavigation: Record<string, PersonaNavigationItem[]> = {
  ananya: [
    { label: 'Check an answer', target: 'persona-primary', hint: 'Run a guided reliability check' },
    { label: 'Latest result', target: 'persona-secondary', hint: 'Inspect claims and verification status' },
  ],
  ravi: [
    { label: 'Create language batch', target: 'persona-primary', hint: 'Generate script and code-mixed variants' },
    { label: 'Review equivalence', target: 'persona-secondary', hint: 'Approve or correct generated variants' },
  ],
  farah: [
    { label: 'Failure overview', target: 'persona-primary', hint: 'Inspect persisted model failures' },
    { label: 'Correction and retest', target: 'persona-secondary', hint: 'Test whether a correction resolves a failure' },
    { label: 'Evaluation', target: 'persona-tertiary', hint: 'Review retrieval and adjudicated metrics' },
  ],
  meena: [
    { label: 'Classroom library', target: 'persona-secondary', hint: 'Explore human-adjudicated examples' },
  ],
};

type PersonaNavigationProps = {
  persona: string;
  onNavigate: (label: string, target: string) => void;
};

export default function PersonaNavigation({ persona, onNavigate }: PersonaNavigationProps) {
  const items = personaNavigation[persona] ?? [];

  return (
    <nav aria-label="Workspace tasks" className="mt-5 space-y-1">
      <div className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-[.2em] text-slate-500">Workspace tasks</div>
      {items.map(item => (
        <button
          key={item.target}
          onClick={() => onNavigate(item.label, item.target)}
          className="group w-full rounded-xl px-3 py-3 text-left transition hover:bg-white/[.05] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-300"
        >
          <span className="block text-xs font-medium text-slate-200">{item.label}</span>
          <span className="mt-1 block text-[10px] leading-4 text-slate-500 group-hover:text-slate-300">{item.hint}</span>
        </button>
      ))}
    </nav>
  );
}
