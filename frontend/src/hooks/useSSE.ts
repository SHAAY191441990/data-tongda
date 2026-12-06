import { useEffect, useRef } from 'react';
import { getStreamUrl } from '../api/query';
import { useQueryStore, type ProgressStep } from '../store/queryStore';

export function useSSE(queryId: string | null) {
  const eventSourceRef = useRef<EventSource | null>(null);
  const { updateLastAnswer, setIsQuerying, setCurrentQueryId } = useQueryStore();

  useEffect(() => {
    if (!queryId) return;

    const url = getStreamUrl(queryId);
    const es = new EventSource(url);
    eventSourceRef.current = es;

    const progressSteps: ProgressStep[] = [];

    es.addEventListener('progress', (event) => {
      const data = JSON.parse(event.data);
      progressSteps.push({
        step: data.step,
        label: data.label,
        detail: data.detail || '',
      });
      updateLastAnswer({
        progress: [...progressSteps],
        status: 'running',
      });
    });

    es.addEventListener('result', (event) => {
      const data = JSON.parse(event.data);
      updateLastAnswer({
        columns: data.columns,
        rows: data.rows,
        rowCount: data.row_count,
        generatedSql: data.generated_sql,
        durationMs: data.duration_ms,
        status: 'success',
      });
      setIsQuerying(false);
      setCurrentQueryId(null);
      es.close();
    });

    es.addEventListener('error', (event) => {
      // SSE 的 error 事件可能是连接错误，也可能包含我们的业务错误数据
      try {
        const data = JSON.parse((event as any).data);
        updateLastAnswer({
          status: 'failed',
          errorMessage: data.message || '查询失败',
        });
      } catch {
        // 业务错误：检查是否已经收到过进度事件（表示连接已建立）
        if (progressSteps.length === 0) {
          updateLastAnswer({
            status: 'failed',
            errorMessage: '连接失败，请重试',
          });
        }
      }
      setIsQuerying(false);
      setCurrentQueryId(null);
      es.close();
    });

    return () => {
      es.close();
    };
  }, [queryId]);

  return eventSourceRef;
}
