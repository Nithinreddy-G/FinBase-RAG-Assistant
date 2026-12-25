import { useState } from 'react';
import { ChevronDown, ChevronUp, RefreshCw, Database } from 'lucide-react';
import type { DocumentStatus } from '../types';

interface DocumentStatusProps {
  status: DocumentStatus | null;
  onReindex: () => void;
  isReindexing: boolean;
}

export default function DocumentStatusPanel({ status, onReindex, isReindexing }: DocumentStatusProps) {
  const [open, setOpen] = useState(false);

  return (
    <div className="w-full max-w-3xl border border-slate-200 bg-white rounded-xl shadow-sm overflow-hidden">
      <button
        onClick={() => setOpen((o) => !o)}
        className="w-full flex items-center justify-between px-4 py-2.5 text-sm text-slate-600 hover:bg-slate-50 transition-colors"
      >
        <span className="inline-flex items-center gap-2">
          <Database className="w-4 h-4 text-blue-600" />
          Knowledge base: {status ? `${status.total_documents} documents · ${status.total_chunks} chunks` : 'loading...'}
        </span>
        {open ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
      </button>
      {open && status && (
        <div className="px-4 pb-3 border-t border-slate-100">
          <ul className="mt-2 space-y-1">
            {status.documents.map((doc) => (
              <li key={doc.document_name} className="flex items-center justify-between text-xs text-slate-600">
                <span className="truncate pr-2">{doc.document_name}</span>
                <span className="shrink-0 text-slate-400">
                  {doc.category} · {doc.indexed ? `${doc.total_chunks} chunks` : 'not indexed'}
                </span>
              </li>
            ))}
          </ul>
          <button
            onClick={onReindex}
            disabled={isReindexing}
            className="mt-3 inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg
                       bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50 transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isReindexing ? 'animate-spin' : ''}`} />
            {isReindexing ? 'Re-indexing...' : 'Re-index documents'}
          </button>
        </div>
      )}
    </div>
  );
}
