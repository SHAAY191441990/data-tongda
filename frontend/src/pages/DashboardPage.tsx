import { Card, Typography, Empty } from 'antd';
import { BarChartOutlined } from '@ant-design/icons';

const { Title, Paragraph } = Typography;

export default function DashboardPage() {
  return (
    <Card>
      <Title level={4}>📊 数据看板</Title>
      <div
        style={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          minHeight: 400,
        }}
      >
        <Empty
          image={<BarChartOutlined style={{ fontSize: 64, color: '#d9d9d9' }} />}
          description={
            <div>
              <Paragraph>看板功能正在规划中</Paragraph>
              <Paragraph type="secondary">
                此页面为占位页面。待业务侧确认需求后，将提供真实的数据可视化指标看板。
              </Paragraph>
            </div>
          }
        />
      </div>
    </Card>
  );
}
