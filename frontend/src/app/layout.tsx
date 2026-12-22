import './globals.css';
import type { Metadata } from 'next';
import { AuthProvider } from '../context/AuthContext';
import { WorkspaceProvider } from '../context/WorkspaceContext';

export const metadata: Metadata = {
  title: 'RAGForge - Adaptive Hybrid RAG Platform',
  description: 'An Adaptive Hybrid Retrieval-Augmented Generation Platform for Efficient, Explainable and Cost-Aware Document Question Answering',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="antialiased bg-slate-950 text-slate-100 selection:bg-sky-500 selection:text-white">
        <AuthProvider>
          <WorkspaceProvider>{children}</WorkspaceProvider>
        </AuthProvider>
      </body>
    </html>
  );
}
