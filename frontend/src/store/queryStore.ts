import { create } from 'zustand';

export interface ProgressStep {
  step: string;
  label: string;
  detail: string;
}

export interface QueryMessage {
  id: string;
  type: 'question' | 'answer';
  content: string;
  progress?: ProgressStep[];
  columns?: string[];
  rows?: any[][];
  rowCount?: number;
  generatedSql?: string;
  durationMs?: number;
  status?: 'pending' | 'running' | 'success' | 'failed';
  errorMessage?: string;
  timestamp: number;
}

interface QueryState {
  messages: QueryMessage[];
  isQuerying: boolean;
  currentQueryId: string | null;
  addMessage: (msg: QueryMessage) => void;
  updateLastAnswer: (updates: Partial<QueryMessage>) => void;
  setIsQuerying: (v: boolean) => void;
  setCurrentQueryId: (id: string | null) => void;
  clearMessages: () => void;
}

export const useQueryStore = create<QueryState>((set) => ({
  messages: [],
  isQuerying: false,
  currentQueryId: null,

  addMessage: (msg) =>
    set((state) => ({ messages: [...state.messages, msg] })),

  updateLastAnswer: (updates) =>
    set((state) => {
      const messages = [...state.messages];
      for (let i = messages.length - 1; i >= 0; i--) {
        if (messages[i].type === 'answer') {
          messages[i] = { ...messages[i], ...updates };
          break;
        }
      }
      return { messages };
    }),

  setIsQuerying: (v) => set({ isQuerying: v }),
  setCurrentQueryId: (id) => set({ currentQueryId: id }),
  clearMessages: () => set({ messages: [] }),
}));
