import client from './client';

export interface QueryAskResponse {
  query_id: string;
  message: string;
}

export interface QueryResult {
  query_id: string;
  status: string;
  natural_query?: string;
  generated_sql?: string;
  result_preview?: any[];
  result_row_count?: number;
  error_message?: string;
  duration_ms?: number;
  created_at?: string;
}

export async function askQuestion(question: string): Promise<QueryAskResponse> {
  const { data } = await client.post('/query/ask', { question });
  return data;
}

export async function getQueryResult(queryId: string): Promise<QueryResult> {
  const { data } = await client.get(`/query/${queryId}/result`);
  return data;
}

export function getStreamUrl(queryId: string): string {
  const token = localStorage.getItem('token');
  return `/api/query/${queryId}/stream?token=${token}`;
}

export function getExportUrl(queryId: string): string {
  const token = localStorage.getItem('token');
  return `/api/query/${queryId}/export?token=${token}`;
}
