import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, Descriptions, Tag, Button, Typography, Spin, Empty } from 'antd';
import { ArrowLeftOutlined } from '@ant-design/icons';
import { getHistoryDetail, type HistoryDetail } from '../api/history';
import ResultTable from '../components/chat/ResultTable';

const { Title, Paragraph } = Typography;

const statusColors: Record<string, string> = {
  success: 'success',
  failed: 'error',
  timeout: 'warning',
  processing: 'processing',
};

const statusLabels: Record<string, string> = {
  success: '成功',
  failed: '失败',
  timeout: '超时',
  processing: '处理中',
};

export default function HistoryDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [detail, setDetail] = useState<HistoryDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    getHistoryDetail(id)
      .then(setDetail)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 48 }}>
        <Spin size="large" />
      </div>
    );
  }

  if (!detail) {
    return <Empty description="记录不存在" />;
  }

  return (
    <Card>
      <div style={{ marginBottom: 16 }}>
        <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/history')} type="text">
          返回列表
        </Button>
      </div>

      <Title level={4}>查询详情</Title>

      <Descriptions column={2} bordered size="small" style={{ marginBottom: 24 }}>
        <Descriptions.Item label="查询内容" span={2}>
          {detail.natural_query}
        </Descriptions.Item>
        <Descriptions.Item label="状态">
          <Tag color={statusColors[detail.status] || 'default'}>
            {statusLabels[detail.status] || detail.status}
          </Tag>
        </Descriptions.Item>
        <Descriptions.Item label="耗时">
          {detail.duration_ms ? `${(detail.duration_ms / 1000).toFixed(2)} 秒` : '-'}
        </Descriptions.Item>
        <Descriptions.Item label="返回行数">
          {detail.result_row_count ?? '-'}
        </Descriptions.Item>
        <Descriptions.Item label="查询时间">
          {new Date(detail.created_at).toLocaleString('zh-CN')}
        </Descriptions.Item>
        {detail.error_message && (
          <Descriptions.Item label="错误信息" span={2}>
            <span style={{ color: '#ff4d4f' }}>{detail.error_message}</span>
          </Descriptions.Item>
        )}
      </Descriptions>

      {detail.generated_sql && (
        <div style={{ marginBottom: 24 }}>
          <Title level={5}>生成的 SQL</Title>
          <Paragraph
            copyable
            style={{
              background: '#1a1a2e',
              color: '#00ff88',
              padding: 12,
              borderRadius: 4,
              fontFamily: 'monospace',
              fontSize: 13,
            }}
          >
            {detail.generated_sql}
          </Paragraph>
        </div>
      )}

      {detail.extracted_terms && Object.keys(detail.extracted_terms).length > 0 && (
        <div style={{ marginBottom: 24 }}>
          <Title level={5}>抽取的关键信息</Title>
          <pre style={{ background: '#f5f5f5', padding: 12, borderRadius: 4, fontSize: 12 }}>
            {JSON.stringify(detail.extracted_terms, null, 2)}
          </pre>
        </div>
      )}

      {detail.result_preview && detail.result_preview.length > 0 && (
        <div>
          <Title level={5}>结果预览（前 {detail.result_preview.length} 行）</Title>
          <ResultTable
            columns={detail.result_preview[0] ? Object.keys(detail.result_preview[0] || {}) : []}
            rows={detail.result_preview.map((row: any) => Object.values(row))}
          />
        </div>
      )}
    </Card>
  );
}
