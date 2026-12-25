import { useState, useRef, useEffect } from 'react';
import { Send, Trash2 } from 'lucide-react';

interface ChatInputProps {
  onSend: (text: string) => void;
  onClear: () => void;
  disabled: boolean;
  hasMessages: boolean;
}

export default function ChatInput({ onSend, onClear, disabled, hasMessages }: ChatInputProps) {
  const [text, setText] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const el = textareaRef.current;
    if (el) {
      el.style.height = 'auto';
      el.style.height = `${Math.min(el.scrollHeight, 120)}px`;
    }
  }, [text]);

  const submit = () => {
    const trimmed = text.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
    setText('');
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <div className="border-t border-slate-200 bg-white p-3">
      <div className="max-w-4xl mx-auto flex items-end gap-2">
        {hasMessages && (
          <button
            onClick={onClear}
            title="Clear conversation"
            className="p-3 rounded-xl text-slate-400 hover:text-red-500 hover:bg-red-50 transition-colors"
          >
            <Trash2 className="w-5 h-5" />
          </button>
        )}
        <div className="flex-1 flex items-end bg-slate-100 rounded-2xl border border-slate-200 focus-within:border-blue-400 focus-within:bg-white transition-colors">
          <textarea
            ref={textareaRef}
            rows={1}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about FinBase products, fees, KYC, refunds..."
            className="flex-1 resize-none bg-transparent px-4 py-3 text-sm outline-none placeholder:text-slate-400"
          />
        </div>
        <button
          onClick={submit}
          disabled={disabled || !text.trim()}
          className="p-3 rounded-xl bg-blue-600 text-white shadow-sm
                     hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed
                     transition-colors"
        >
          <Send className="w-5 h-5" />
        </button>
      </div>
      <p className="max-w-4xl mx-auto mt-2 text-[11px] text-slate-400 text-center">
        Enter to send · Shift+Enter for a new line · Answers come only from FinBase knowledge-base documents
      </p>
    </div>
  );
}
