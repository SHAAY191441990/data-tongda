import { useState } from 'react';
import { Typography, Tag, Spin } from 'antd';
import { UserOutlined, RobotOutlined } from '@ant-design/icons';
import type { QueryMessage } from '../../store/queryStore';
import ProgressBar from './ProgressBar';
import ResultTable from './ResultTable';

const { Text, Paragraph } = Typography;

const statusLabels: Record<string, { color: string; text: string }> = {
  pending: { color: 'default', text: '等待中' },
  running: { color: 'processing', text: '执行中' },
  success: { color: 'success', text: '成功' },
  failed: { color: 'error', text: '失败' },
};

export default function ChatBubble({ message }: { message: QueryMessage }) {
  const isQuestion = message.type === 'question';
  const statusInfo = message.status ? statusLabels[message.status] : null;
  const [financialView, setFinancialView] = useState(true);

  return (
    <div
      style={{
        display: 'flex',
        marginBottom: 20,
        justifyContent: isQuestion ? 'flex-end' : 'flex-start',
      }}
    >
      {/* 头像 */}
      <div
        style={{
          width: 36,
          height: 36,
          borderRadius: '50%',
          background: isQuestion ? '#1677ff' : '#52c41a',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: '#fff',
          marginRight: isQuestion ? 0 : 12,
          marginLeft: isQuestion ? 12 : 0,
          order: isQuestion ? 2 : 1,
          flexShrink: 0,
        }}
      >
        {isQuestion ? <UserOutlined /> : <RobotOutlined />}
      </div>

      {/* 内容 */}
      <div
        style={{
          maxWidth: '80%',
          minWidth: '60%',
          order: isQuestion ? 1 : 2,
        }}
      >
        {isQuestion ? (
          <div
            style={{
              background: '#1677ff',
              color: '#fff',
              padding: '10px 16px',
              borderRadius: 12,
              borderTopRightRadius: 2,
            }}
          >
            {message.content}
          </div>
        ) : (
          <div
            style={{
              background: '#f5f5f5',
              padding: '12px 16px',
              borderRadius: 12,
              borderTopLeftRadius: 2,
            }}
          >
            {/* 进度条 */}
            {message.progress && message.progress.length > 0 && (
              <ProgressBar steps={message.progress} status={message.status} />
            )}

            {/* 等待中 */}
            {message.status === 'pending' && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <Spin size="small" />
                <Text type="secondary">正在提交查询...</Text>
              </div>
            )}

            {/* 失败 */}
            {message.status === 'failed' && (
              <div style={{ color: '#ff4d4f' }}>
                <Text type="danger">❌ {message.errorMessage || '查询失败'}</Text>
              </div>
            )}

            {/* 成功 */}
            {message.status === 'success' && (
              <div>
                <div style={{ marginBottom: 8, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                  {statusInfo && <Tag color={statusInfo.color}>{statusInfo.text}</Tag>}
                  {message.rowCount !== undefined && (
                    <Tag>返回 {message.rowCount} 行</Tag>
                  )}
                  {message.durationMs !== undefined && (
                    <Tag>{(message.durationMs / 1000).toFixed(2)}s</Tag>
                  )}
                </div>

                {message.generatedSql && (
                  <Paragraph
                    copyable
                    style={{
                      background: '#1a1a2e',
                      color: '#00ff88',
                      padding: 8,
                      borderRadius: 4,
                      fontFamily: 'monospace',
                      fontSize: 12,
                      marginBottom: 8,
                    }}
                  >
                    {message.generatedSql}
                  </Paragraph>
                )}

                {message.columns && message.rows && (
                  <ResultTable
                    columns={message.columns}
                    rows={message.rows}
                    financialView={financialView}
                    onFinancialViewChange={setFinancialView}
                  />
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
