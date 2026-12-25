import { TrendingUp, Zap, CreditCard, Wallet, PiggyBank, Shield } from 'lucide-react';
import type { SuggestedQuestion } from '../types';

const ICONS = {
  'trending-up': TrendingUp,
  zap: Zap,
  'credit-card': CreditCard,
  wallet: Wallet,
  'piggy-bank': PiggyBank,
  shield: Shield,
};

const QUESTIONS: SuggestedQuestion[] = [
  { text: 'What is the interest rate for senior citizens on fixed deposits?', icon: 'trending-up' },
  { text: 'What happens if my UPI payment fails but money is debited?', icon: 'zap' },
  { text: 'What is the annual fee for the FinBase credit card?', icon: 'credit-card' },
  { text: 'What is the minimum balance requirement for a savings account?', icon: 'wallet' },
  { text: 'Are there foreclosure charges on personal loans?', icon: 'piggy-bank' },
  { text: 'What documents do I need for Video KYC?', icon: 'shield' },
];

interface SuggestedQuestionsProps {
  onSelect: (question: string) => void;
}

export default function SuggestedQuestions({ onSelect }: SuggestedQuestionsProps) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
      {QUESTIONS.map((q) => {
        const Icon = ICONS[q.icon];
        return (
          <button
            key={q.text}
            onClick={() => onSelect(q.text)}
            className="group flex items-start gap-3 p-4 bg-white rounded-xl border border-slate-200 shadow-sm text-left
                       hover:border-blue-400 hover:shadow-md transition-all duration-200"
          >
            <div className="w-9 h-9 shrink-0 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center
                            group-hover:bg-blue-600 group-hover:text-white transition-colors duration-200">
              <Icon className="w-4.5 h-4.5" />
            </div>
            <p className="text-sm text-slate-700 leading-snug">{q.text}</p>
          </button>
        );
      })}
    </div>
  );
}
