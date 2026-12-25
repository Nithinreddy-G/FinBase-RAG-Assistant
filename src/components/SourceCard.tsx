import { FileText } from 'lucide-react';
import type { Source } from '../types';

export default function SourceCard({ source }: { source: Source }) {
  return (
    <div className="flex items-start gap-2 bg-blue-50 border-l-4 border-blue-500 rounded-r-lg px-3 py-2 text-xs">
      <FileText className="w-3.5 h-3.5 text-blue-600 mt-0.5 shrink-0" />
      <div>
        <p className="font-medium text-navy-900">{source.document}</p>
        <p className="text-slate-600">
          {source.section} · Page {source.page}
        </p>
      </div>
    </div>
  );
}
