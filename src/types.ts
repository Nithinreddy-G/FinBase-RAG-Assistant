export interface Source {
  document: string;
  section: string;
  page: number;
  category?: string;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: Source[];
  grounded?: boolean;
  timestamp: Date;
  isLoading?: boolean;
}

export interface ChatResponse {
  answer: string;
  conversation_id: string;
  sources: Source[];
  grounded: boolean;
}

export interface DocumentInfo {
  document_name: string;
  category: string;
  total_chunks: number;
  indexed: boolean;
}

export interface DocumentStatus {
  total_documents: number;
  total_chunks: number;
  documents: DocumentInfo[];
  vector_store_ready: boolean;
}

export interface SuggestedQuestion {
  text: string;
  icon: 'trending-up' | 'zap' | 'credit-card' | 'wallet' | 'piggy-bank' | 'shield';
}
