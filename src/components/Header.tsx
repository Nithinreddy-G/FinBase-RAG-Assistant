import { Building2 } from 'lucide-react';

interface HeaderProps {
  documentCount: number;
  isConnected: boolean;
}

export default function Header({ documentCount, isConnected }: HeaderProps) {
  return (
    <header className="bg-navy-950 text-white shadow-lg sticky top-0 z-20">
      <div className="max-w-4xl mx-auto px-4 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center shadow-md">
            <Building2 className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-lg font-semibold leading-tight">FinBase Support</h1>
            <p className="text-xs text-blue-200">AI-Powered Customer Support Assistant</p>
          </div>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <span className="relative flex h-2.5 w-2.5">
            <span
              className={`absolute inline-flex h-full w-full rounded-full ${
                isConnected ? 'bg-green-400 animate-ping opacity-75' : 'bg-red-400'
              }`}
            />
            <span
              className={`relative inline-flex rounded-full h-2.5 w-2.5 ${
                isConnected ? 'bg-green-400' : 'bg-red-400'
              }`}
            />
          </span>
          <span className="text-blue-100 hidden sm:inline">
            {isConnected ? 'Online' : 'Offline'}
          </span>
          {documentCount > 0 && (
            <span className="ml-2 px-2 py-0.5 rounded-full bg-navy-800 text-blue-200 border border-navy-700">
              {documentCount} docs indexed
            </span>
          )}
        </div>
      </div>
    </header>
  );
}
