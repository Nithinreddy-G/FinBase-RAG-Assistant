import { useState, useEffect, useRef, useCallback } from 'react';
import Header from './components/Header';
import WelcomeScreen from './components/WelcomeScreen';
import ChatMessageItem from './components/ChatMessage';
import ChatInput from './components/ChatInput';
import DocumentStatusPanel from './components/DocumentStatus';
import { sendChatMessage, getDocumentStatus, triggerIngestion, resetConversation, checkHealth } from './lib/api';
import type { ChatMessage, DocumentStatus } from './types';

export default function App() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<string>('');
  const [isLoading, setIsLoading] = useState(false);
  const [documentStatus, setDocumentStatus] = useState<DocumentStatus | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [isReindexing, setIsReindexing] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const load = async () => {
      const healthy = await checkHealth();
      setIsConnected(healthy);
      if (healthy) {
        try {
          const status = await getDocumentStatus();
          setDocumentStatus(status);
        } catch {
          /* status panel stays in loading state */
        }
      }
    };
    load();
    const interval = setInterval(load, 30000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const copyToClipboard = useCallback((text: string) => {
    navigator.clipboard.writeText(text).catch(() => {});
  }, []);

  const sendMessage = useCallback(
    async (question: string) => {
      const userMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: 'user',
        content: question,
        timestamp: new Date(),
      };
      const loadingId = crypto.randomUUID();
      setMessages((prev) => [
        ...prev,
        userMsg,
        { id: loadingId, role: 'assistant', content: '', timestamp: new Date(), isLoading: true },
      ]);
      setIsLoading(true);
      try {
        const response = await sendChatMessage(question, conversationId);
        setIsConnected(true);
        setConversationId(response.conversation_id);
        setMessages((prev) =>
          prev.map((m) =>
            m.id === loadingId
              ? {
                  ...m,
                  content: response.answer,
                  sources: response.sources,
                  grounded: response.grounded,
                  isLoading: false,
                }
              : m
          )
        );
      } catch (err) {
        setIsConnected(false);
        const errorMessage = err instanceof Error ? err.message : 'The backend request failed.';
        setMessages((prev) =>
          prev.map((m) =>
            m.id === loadingId
              ? {
                  ...m,
                  content: `I could not complete that request. ${errorMessage}`,
                  grounded: false,
                  isLoading: false,
                }
              : m
          )
        );
      } finally {
        setIsLoading(false);
      }
    },
    [conversationId]
  );

  const clearConversation = useCallback(async () => {
    if (conversationId) {
      await resetConversation(conversationId).catch(() => {});
    }
    setMessages([]);
    setConversationId('');
  }, [conversationId]);

  const reindex = useCallback(async () => {
    setIsReindexing(true);
    try {
      await triggerIngestion();
      const status = await getDocumentStatus();
      setDocumentStatus(status);
    } catch {
      /* panel keeps previous status */
    } finally {
      setIsReindexing(false);
    }
  }, []);

  return (
    <div className="h-screen flex flex-col bg-slate-50">
      <Header documentCount={documentStatus?.total_documents ?? 0} isConnected={isConnected} />

      <main className="flex-1 overflow-y-auto">
        <div className="max-w-4xl mx-auto px-4 py-6 space-y-4">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center gap-6">
              <WelcomeScreen onSelectQuestion={sendMessage} />
              <DocumentStatusPanel status={documentStatus} onReindex={reindex} isReindexing={isReindexing} />
            </div>
          ) : (
            messages.map((m) => <ChatMessageItem key={m.id} message={m} onCopy={copyToClipboard} />)
          )}
          <div ref={bottomRef} />
        </div>
      </main>

      <ChatInput
        onSend={sendMessage}
        onClear={clearConversation}
        disabled={isLoading}
        hasMessages={messages.length > 0}
      />
    </div>
  );
}
