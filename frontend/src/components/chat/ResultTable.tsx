import { useMemo } from 'react';
import { Table, Button, Tooltip, message, Switch } from 'antd';
import { DownloadOutlined, DollarOutlined } from '@ant-design/icons';
import Papa from 'papaparse';
import { saveAs } from 'file-saver';
import {
  formatCurrency,
  formatNumber,
  toChineseUppercase,
  inferColumnType,
  isNumeric,
  type ColumnType,
} from '../../utils/format';

interface Props {
  columns: string[];
  rows: any[][];
  /** 是否使用财务视图（默认 true） */
  financialView?: boolean;
  onFinancialViewChange?: (v: boolean) => void;
}

export default function ResultTable({
  columns,
  rows,
  financialView = true,
  onFinancialViewChange,
}: Props) {
  // 推断每列的类型
  const colTypes = useMemo((): ColumnType[] => {
    return columns.map((_, ci) => {
      const colValues = rows.map((row) => (row[ci] != null ? String(row[ci]) : null));
      return inferColumnType(colValues);
    });
  }, [columns, rows]);

  // 标识列名（用来检测是否可能是金额列，含"额"、"金额"、"收入"等关键词）
  const looksLikeCurrencyName = (colName: string): boolean => {
    return /额|金额|收入|支出|费用|成本|价格|售价|单价|总计|合计|销售额|营收/i.test(colName);
  };

  // 最终列类型：启发式推断 + 列名关键词修正
  const effectiveType = (colName: string, inferred: ColumnType): ColumnType => {
    if (inferred === 'number' && looksLikeCurrencyName(colName)) return 'currency';
    return inferred;
  };

  // 计算合计行
  const summaryRow = useMemo((): Record<string, any> | null => {
    if (!financialView) return null;
    if (rows.length === 0 || rows.length > 50) return null;

    const hasCurrency = colTypes.some(
      (t, i) => effectiveType(columns[i], t) === 'currency',
    );
    if (!hasCurrency) return null;

    const record: Record<string, any> = { _key: '__summary__' };
    let hasAnySum = false;

    columns.forEach((col, ci) => {
      const etype = effectiveType(col, colTypes[ci]);
      if (etype === 'currency' || etype === 'number') {
        const sum = rows.reduce((acc, row) => {
          const v = row[ci];
          if (v != null && isNumeric(String(v))) {
            return acc + Number(v);
          }
          return acc;
        }, 0);
        if (sum !== 0) hasAnySum = true;
        record[String(ci)] = sum;
      } else {
        if (ci === 0) {
          record[String(ci)] = '合计';
        } else {
          record[String(ci)] = '';
        }
      }
    });

    return hasAnySum ? record : null;
  }, [rows, columns, colTypes, financialView]);

  // 构建表格列定义
  const tableColumns = useMemo(() => {
    return columns.map((col, ci) => {
      const etype = effectiveType(col, colTypes[ci]);
      const isCurrency = etype === 'currency' && financialView;
      const isNumber = (etype === 'currency' || etype === 'number') && financialView;

      return {
        title: col,
        dataIndex: String(ci),
        key: col,
        ellipsis: true,
        width: isCurrency ? 180 : isNumber ? 130 : 150,
        align: (isNumber ? 'right' : 'left') as 'right' | 'left',
        render: (val: any, record: any) => {
          if (val === null || val === undefined) return <span style={{ color: '#ccc' }}>—</span>;

          const strVal = String(val);

          if (record._key === '__summary__') {
            // 合计行样式
            if (isCurrency && isNumeric(strVal)) {
              return (
                <Tooltip title={toChineseUppercase(Number(strVal))}>
                  <strong style={{ color: '#cf1322' }}>{formatCurrency(Number(strVal))}</strong>
                </Tooltip>
              );
            }
            if (isNumber && isNumeric(strVal)) {
              return <strong>{formatNumber(Number(strVal))}</strong>;
            }
            return <strong>{strVal}</strong>;
          }

          // 普通行
          if (isCurrency && isNumeric(strVal)) {
            const num = Number(strVal);
            return (
              <Tooltip title={`大写: ${toChineseUppercase(num)}`}>
                <span style={{ fontVariantNumeric: 'tabular-nums' }}>
                  {formatCurrency(num)}
                </span>
              </Tooltip>
            );
          }

          if (isNumber && isNumeric(strVal)) {
            return (
              <span style={{ fontVariantNumeric: 'tabular-nums' }}>
                {formatNumber(Number(strVal))}
              </span>
            );
          }

          return strVal;
        },
      };
    });
  }, [columns, colTypes, financialView]);

  // 构建数据源
  const dataSource = useMemo(() => {
    const data = rows.map((row, i) => {
      const record: Record<string, any> = { _key: `row_${i}` };
      row.forEach((val, j) => {
        record[String(j)] = val;
      });
      return record;
    });

    if (summaryRow) {
      data.push(summaryRow);
    }

    return data;
  }, [rows, summaryRow]);

  // CSV 导出保持原始数据（不包含合计行，不含格式化）
  const handleExportCSV = () => {
    try {
      const csv = Papa.unparse({
        fields: columns,
        data: rows,
      });
      const blob = new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8' });
      saveAs(blob, `query_result_${Date.now()}.csv`);
      message.success('CSV 导出成功');
    } catch {
      message.error('导出失败');
    }
  };

  // 是否有可格式化的金额列
  const hasCurrencyCol = colTypes.some(
    (t, i) => effectiveType(columns[i], t) === 'currency',
  );

  if (!columns.length && !rows.length) {
    return <div style={{ color: '#999' }}>查询无结果</div>;
  }

  return (
    <div>
      <div
        style={{
          marginBottom: 8,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: 8,
        }}
      >
        {hasCurrencyCol && (
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <DollarOutlined style={{ color: '#faad14', fontSize: 14 }} />
            <span style={{ fontSize: 12, color: '#666' }}>财务视图</span>
            <Switch
              size="small"
              checked={financialView}
              onChange={onFinancialViewChange}
            />
          </div>
        )}
        <div style={{ flex: 1 }} />
        <Button icon={<DownloadOutlined />} size="small" onClick={handleExportCSV}>
          导出 CSV
        </Button>
      </div>

      {summaryRow && financialView && (
        <div
          style={{
            fontSize: 12,
            color: '#8c8c8c',
            marginBottom: 4,
            textAlign: 'right',
          }}
        >
          表格末尾有合计行
        </div>
      )}

      <Table
        columns={tableColumns}
        dataSource={dataSource}
        rowKey="_key"
        size="small"
        scroll={{ x: 'max-content' }}
        pagination={
          rows.length > 20 ? { pageSize: 20, showSizeChanger: true } : false
        }
        rowClassName={(record) =>
          record._key === '__summary__' ? 'financial-summary-row' : ''
        }
      />
    </div>
  );
}
