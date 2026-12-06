import { Steps } from 'antd';
import {
  SearchOutlined,
  CodeOutlined,
  SafetyOutlined,
  PlayCircleOutlined,
  LoadingOutlined,
} from '@ant-design/icons';
import type { ProgressStep } from '../../store/queryStore';

const stepIcons: Record<string, React.ReactNode> = {
  term_extraction: <SearchOutlined />,
  sql_generation: <CodeOutlined />,
  sql_validation: <SafetyOutlined />,
  execution: <PlayCircleOutlined />,
};

const stepLabels: Record<string, string> = {
  term_extraction: '分析表结构',
  sql_generation: '生成SQL',
  sql_validation: '安全检查',
  execution: '执行查询',
};

interface Props {
  steps: ProgressStep[];
  status?: string;
}

export default function ProgressBar({ steps, status }: Props) {
  const isRunning = status === 'running';

  const currentStep = steps.length > 0 ? steps[steps.length - 1].step : undefined;
  const stepIndex = currentStep
    ? Object.keys(stepLabels).indexOf(currentStep)
    : 0;

  const items = Object.entries(stepLabels).map(([key, label]) => {
    const stepData = steps.find((s) => s.step === key);
    const idx = Object.keys(stepLabels).indexOf(key);

    let icon = stepIcons[key];
    if (isRunning && idx === stepIndex) {
      icon = <LoadingOutlined />;
    }

    // 根据整体状态决定每步的视觉状态
    let itemStatus: 'finish' | 'process' | 'wait' | 'error';
    if (status === 'success') {
      // 成功：所有已到达的步骤全部完成
      itemStatus = idx <= stepIndex ? 'finish' : 'wait';
    } else if (status === 'failed') {
      // 失败：当前步骤标红，之前的完成
      itemStatus = idx < stepIndex ? 'finish' : idx === stepIndex ? 'error' : 'wait';
    } else if (isRunning) {
      // 运行中：当前步骤 loading，之前的完成，之后等待
      itemStatus = idx < stepIndex ? 'finish' : idx === stepIndex ? 'process' : 'wait';
    } else {
      itemStatus = 'wait';
    }

    return {
      title: label,
      description: stepData?.detail || undefined,
      status: itemStatus,
      icon,
    };
  });

  return (
    <div style={{ marginBottom: 12 }}>
      <Steps
        size="small"
        current={stepIndex}
        status={status === 'failed' ? 'error' : 'process'}
        items={items}
      />
    </div>
  );
}
