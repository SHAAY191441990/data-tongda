import client from './client';

export interface HistoryItem {
  id: string;
  natural_query: string;
  status: string;
  created_at: string;
  result_row_count: number | null;
  duration_ms: number | null;
}

export interface HistoryListResponse {
  items: HistoryItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface HistoryDetail {
  id: string;
  natural_query: string;
  generated_sql: string | null;
  status: string;
  error_message: string | null;
  duration_ms: number | null;
  result_row_count: number | null;
  result_preview: any[] | null;
  extracted_terms: Record<string, any> | null;
  recalled_fields: any[] | null;
  created_at: string;
}

export async function getHistoryList(params: {
  page?: number;
  page_size?: number;
  keyword?: string;
}): Promise<HistoryListResponse> {
  const { data } = await client.get('/history', { params });
  return data;
}

export async function getHistoryDetail(id: string): Promise<HistoryDetail> {
  const { data } = await client.get(`/history/${id}`);
  return data;
}
