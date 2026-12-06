import { useRef, useEffect } from 'react';
import { Card } from 'antd';
import ChatInput from '../components/chat/ChatInput';
import ChatBubble from '../components/chat/ChatBubble';
import { useQueryStore } from '../store/queryStore';
import { useSSE } from '../hooks/useSSE';

export default function ChatPage() {
  const { messages, isQuerying, currentQueryId } = useQueryStore();
  const bottomRef = useRef<HTMLDivElement>(null);

  useSSE(currentQueryId);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  return (
    <div style={{ maxWidth: 900, margin: '0 auto', height: 'calc(100vh - 140px)', display: 'flex', flexDirection: 'column' }}>
      <Card
        style={{ flex: 1, marginBottom: 16, overflow: 'auto' }}
        bodyStyle={{ padding: '16px 24px' }}
      >
        {messages.length === 0 ? (
          <div
            style={{
              display: 'flex',
              justifyContent: 'center',
              alignItems: 'center',
              height: '100%',
              color: '#999',
              fontSize: 16,
            }}
          >
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: 48, marginBottom: 16 }}>💬</div>
              <div>输入一个业务问题开始查询</div>
              <div style={{ fontSize: 13, marginTop: 8, color: '#bbb' }}>
                例如："去年华东区销售额前 3 的省份"
              </div>
            </div>
          </div>
        ) : (
          messages.map((msg) => (
            <ChatBubble key={msg.id} message={msg} />
          ))
        )}
        <div ref={bottomRef} />
      </Card>
      <ChatInput disabled={isQuerying} />
    </div>
  );
}
