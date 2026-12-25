import { Sparkles } from 'lucide-react';
import SuggestedQuestions from './SuggestedQuestions';

interface WelcomeScreenProps {
  onSelectQuestion: (question: string) => void;
}

export default function WelcomeScreen({ onSelectQuestion }: WelcomeScreenProps) {
  return (
    <div className="flex flex-col items-center py-10 px-4">
      <div className="w-14 h-14 rounded-2xl bg-blue-600 text-white flex items-center justify-center shadow-lg mb-4">
        <Sparkles className="w-7 h-7" />
      </div>
      <h2 className="text-2xl sm:text-3xl font-bold text-navy-900 text-center">
        How can we help you?
      </h2>
      <p className="mt-2 text-sm text-slate-500 text-center max-w-md">
        Ask anything about FinBase accounts, cards, loans, payments, deposits or KYC.
        Every answer is grounded in our official knowledge base with cited sources.
      </p>
      <div className="mt-8 w-full max-w-3xl">
        <SuggestedQuestions onSelect={onSelectQuestion} />
      </div>
    </div>
  );
}
