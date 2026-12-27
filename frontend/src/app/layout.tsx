import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'ProofLoop — Catch. Verify. Correct.',
  description: 'Evidence-grounded reliability testing for multilingual GenAI.',
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
