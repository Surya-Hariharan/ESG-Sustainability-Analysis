import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { api, ApiError, type ChatMessage } from '@/services/apiClient';

export default function ResearchAssistant() {
  const [open, setOpen] = useState(false);
  const [ticker, setTicker] = useState('');
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState<ChatMessage[]>([]);

  const chat = useMutation({
    mutationFn: async (message: string) => {
      const result = await api.sendChatMessage(message, ticker.trim().toUpperCase() || undefined, messages.slice(-6));
      if (!result.success) throw new ApiError(result.response);
      return { question: message, answer: result.response };
    },
    onSuccess: ({ question: previousQuestion, answer }) => {
      setMessages((previous) => [
        ...previous,
        { role: 'user', content: previousQuestion },
        { role: 'assistant', content: answer },
      ]);
      setQuestion('');
    },
  });

  return (
    <aside aria-label="Research assistant" className="fixed bottom-4 right-4 z-40 flex max-w-[calc(100%-2rem)] flex-col items-end gap-2">
      {open && (
        <section id="research-assistant" className="flex max-h-[70vh] w-96 max-w-full flex-col gap-3 overflow-auto rounded-lg border border-border bg-card p-4 shadow-lg">
          <h2 className="text-lg font-semibold">Research assistant</h2>
          {messages.length > 0 && (
            <div role="log" className="space-y-2 text-sm">
              {messages.slice(-8).map((message, index) => (
                <p key={index} className="whitespace-pre-wrap break-words rounded bg-muted p-2">
                  <strong>{message.role === 'user' ? 'You' : 'Assistant'} </strong>{message.content}
                </p>
              ))}
            </div>
          )}
          <form className="space-y-2" onSubmit={(event) => {
            event.preventDefault();
            if (question.trim() && !chat.isPending) chat.mutate(question.trim());
          }}>
            <label htmlFor="assistant-ticker" className="block text-sm">Company ticker (optional)</label>
            <Input id="assistant-ticker" maxLength={16} value={ticker} onChange={(event) => {
              setTicker(event.target.value);
              setMessages([]);
              chat.reset();
            }} disabled={chat.isPending} />
            <label htmlFor="assistant-question" className="block text-sm">Question</label>
            <textarea id="assistant-question" className="w-full rounded border border-border bg-background p-2 text-sm"
              rows={3} maxLength={4000} required value={question} onChange={(event) => setQuestion(event.target.value)} disabled={chat.isPending} />
            {chat.error && <p role="alert" className="text-sm text-muted-foreground">{chat.error.message}</p>}
            <Button type="submit" disabled={!question.trim() || chat.isPending}>{chat.isPending ? 'Sending…' : 'Send question'}</Button>
          </form>
        </section>
      )}
      <Button type="button" aria-expanded={open} aria-controls={open ? 'research-assistant' : undefined} onClick={() => setOpen(!open)}>
        {open ? 'Close assistant' : 'Ask about ESG'}
      </Button>
    </aside>
  );
}
