import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Table, Input, Tag, Card, Typography } from 'antd';
import { SearchOutlined } from '@ant-design/icons';
import { getHistoryList, type HistoryItem } from '../api/history';

const { Title } = Typography;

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

export default function HistoryPage() {
  const navigate = useNavigate();
  const [data, setData] = useState<HistoryItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const [keyword, setKeyword] = useState('');

  const fetchData = async (p: number, kw: string) => {
    setLoading(true);
    try {
      const res = await getHistoryList({ page: p, page_size: 20, keyword: kw });
      setData(res.items);
      setTotal(res.total);
    } catch {
      // handled by interceptor
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData(page, keyword);
  }, [page]);

  const handleSearch = () => {
    setPage(1);
    fetchData(1, keyword);
  };

  const columns = [
    {
      title: '查询内容',
      dataIndex: 'natural_query',
      key: 'query',
      ellipsis: true,
      render: (text: string) => (
        <span style={{ cursor: 'pointer' }}>{text}</span>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (status: string) => (
        <Tag color={statusColors[status] || 'default'}>
          {statusLabels[status] || status}
        </Tag>
      ),
    },
    {
      title: '返回行数',
      dataIndex: 'result_row_count',
      key: 'rows',
      width: 100,
      render: (v: number | null) => v ?? '-',
    },
    {
      title: '耗时',
      dataIndex: 'duration_ms',
      key: 'duration',
      width: 100,
      render: (v: number | null) =>
        v ? `${(v / 1000).toFixed(2)}s` : '-',
    },
    {
      title: '时间',
      dataIndex: 'created_at',
      key: 'time',
      width: 180,
      render: (v: string) => new Date(v).toLocaleString('zh-CN'),
    },
  ];

  return (
    <Card>
      <Title level={4}>查询历史</Title>
      <div style={{ marginBottom: 16 }}>
        <Input.Search
          placeholder="搜索历史查询..."
          value={keyword}
          onChange={(e) => setKeyword(e.target.value)}
          onSearch={handleSearch}
          prefix={<SearchOutlined />}
          style={{ maxWidth: 400 }}
          allowClear
        />
      </div>
      <Table
        columns={columns}
        dataSource={data}
        rowKey="id"
        loading={loading}
        onRow={(record) => ({
          onClick: () => navigate(`/history/${record.id}`),
          style: { cursor: 'pointer' },
        })}
        pagination={{
          current: page,
          total,
          pageSize: 20,
          onChange: setPage,
          showTotal: (t) => `共 ${t} 条`,
        }}
      />
    </Card>
  );
}
