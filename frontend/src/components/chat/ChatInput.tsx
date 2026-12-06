import { useState } from 'react';
import { Input, Button, Space } from 'antd';
import { SendOutlined, ClearOutlined } from '@ant-design/icons';
import { askQuestion } from '../../api/query';
import { useQueryStore, type QueryMessage } from '../../store/queryStore';

export default function ChatInput({ disabled }: { disabled: boolean }) {
  const [value, setValue] = useState('');
  const [sending, setSending] = useState(false);
  const { addMessage, setIsQuerying, setCurrentQueryId, clearMessages } = useQueryStore();

  const handleSend = async () => {
    const question = value.trim();
    if (!question || disabled) return;

    setValue('');
    setSending(true);

    // 添加用户问题
    const questionMsg: QueryMessage = {
      id: `q-${Date.now()}`,
      type: 'question',
      content: question,
      timestamp: Date.now(),
    };
    addMessage(questionMsg);

    // 添加占位回答
    const answerMsg: QueryMessage = {
      id: `a-${Date.now()}`,
      type: 'answer',
      content: '',
      status: 'pending',
      progress: [],
      timestamp: Date.now(),
    };
    addMessage(answerMsg);
    setIsQuerying(true);

    try {
      const { query_id } = await askQuestion(question);
      setCurrentQueryId(query_id);
    } catch (err: any) {
      const msg = err.response?.data?.detail || '提交查询失败';
      const errorMsg: QueryMessage = {
        id: `a-${Date.now()}`,
        type: 'answer',
        content: '',
        status: 'failed',
        errorMessage: msg,
        timestamp: Date.now(),
      };
      addMessage(errorMsg);
      setIsQuerying(false);
    } finally {
      setSending(false);
    }
  };

  return (
    <Space.Compact style={{ width: '100%' }}>
      <Input
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onPressEnter={handleSend}
        placeholder="输入业务问题，例如：去年华东区销售额前 3 的省份"
        disabled={disabled}
        size="large"
        suffix={
          <Button
            type="text"
            icon={<ClearOutlined />}
            size="small"
            onClick={clearMessages}
            disabled={disabled}
          />
        }
      />
      <Button
        type="primary"
        icon={<SendOutlined />}
        onClick={handleSend}
        loading={sending}
        disabled={disabled || !value.trim()}
        size="large"
      >
        查询
      </Button>
    </Space.Compact>
  );
}
