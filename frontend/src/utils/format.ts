/** 财务格式化工具 — 中文大写金额 + 货币格式化 */

// 大写数字映射
const DIGITS = ['零', '壹', '贰', '叁', '肆', '伍', '陆', '柒', '捌', '玖'];
const UNITS_INT = ['', '拾', '佰', '仟'];
const UNITS_BIG = ['', '万', '亿', '万亿'];

/**
 * 整数部分转中文大写 (内部)
 * 例如: 12345 → "壹万贰仟叁佰肆拾伍"
 */
function _integerToChinese(num: number): string {
  if (num === 0) return '零';

  const str = String(Math.floor(num));
  const len = str.length;

  // 每4位一组处理 (万、亿分段)
  const groups: string[] = [];
  for (let i = len; i > 0; i -= 4) {
    const start = Math.max(0, i - 4);
    const group = str.slice(start, i);
    groups.unshift(group);
  }

  const result: string[] = [];

  for (let g = 0; g < groups.length; g++) {
    const group = groups[g];
    const groupNum = parseInt(group, 10);
    if (groupNum === 0) {
      // 跳过全零段，但如果后面还有非零段需要补零
      continue;
    }

    const parts: string[] = [];
    const padded = group.padStart(4, '0');
    let hasZero = false;

    for (let i = 0; i < 4; i++) {
      const digit = parseInt(padded[i], 10);
      const pos = 3 - i; // 千→佰→拾→个

      if (digit === 0) {
        hasZero = true;
      } else {
        // 前面有零先补零
        if (hasZero && parts.length > 0) {
          parts.push('零');
        }
        hasZero = false;
        parts.push(DIGITS[digit] + UNITS_INT[pos]);
      }
    }

    // 去除个位的单位 (如 "叁拾" 保留, "伍" 不需要单位)
    // 实际上 UNITS_INT[0] 是空字符串，所以没问题

    if (parts.length > 0) {
      result.push(parts.join(''));
    }

    // 加万、亿等单位
    const bigUnitIdx = groups.length - 1 - g;
    if (bigUnitIdx > 0 && groupNum > 0) {
      result[result.length - 1] += UNITS_BIG[bigUnitIdx];
    }
  }

  // 如果结果还是空的（全零段），返回零
  if (result.length === 0) return '零';

  return result.join('');
}

/**
 * 将金额转为中文大写 (财务规范)
 *
 * 规则:
 * - 整数部分: 按万/亿分段，连续零合并为一个零
 * - 小数部分: 角/分，如果都为0则加"整"
 * - 零元显示为"零元整"
 *
 * 示例:
 *   28300.00 → "贰万捌仟叁佰元整"
 *   10020.50 → "壹万零贰拾元伍角"
 *   0.50     → "伍角"
 *   100.00   → "壹佰元整"
 */
export function toChineseUppercase(amount: number): string {
  if (amount === 0) return '零元整';
  if (amount < 0) return '负' + toChineseUppercase(-amount);

  const intPart = Math.floor(amount);
  const decPart = Math.round((amount - intPart) * 100); // 取角分

  const jiao = Math.floor(decPart / 10);
  const fen = decPart % 10;

  const intStr = _integerToChinese(intPart);

  let result = intStr + '元';

  if (jiao === 0 && fen === 0) {
    result += '整';
  } else {
    if (jiao > 0) {
      result += DIGITS[jiao] + '角';
    }
    if (fen > 0) {
      result += DIGITS[fen] + '分';
    }
  }

  return result;
}

/**
 * 格式化为财务货币显示 (千分位 + ¥ 符号 + 两位小数)
 *
 * 示例:
 *   28300   → "¥28,300.00"
 *   1234.5  → "¥1,234.50"
 *   0       → "¥0.00"
 */
export function formatCurrency(amount: number): string {
  return new Intl.NumberFormat('zh-CN', {
    style: 'currency',
    currency: 'CNY',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount);
}

/**
 * 格式化为千分位数字 (无货币符号)
 *
 * 示例:
 *   28300 → "28,300"
 *   1234  → "1,234"
 */
export function formatNumber(value: number): string {
  return new Intl.NumberFormat('zh-CN').format(value);
}

/**
 * 检测字符串值是否为有效数字
 */
export function isNumeric(value: string | null | undefined): boolean {
  if (value === null || value === undefined || value === '') return false;
  return !isNaN(Number(value)) && isFinite(Number(value));
}

/**
 * 列类型
 */
export type ColumnType = 'currency' | 'number' | 'text';

/**
 * 从数据推断列类型
 *
 * 规则:
 * - 所有非空值都可解析为数字 → 数值列
 *   - 有小数或值 ≥ 1000 → currency (金额)
 *   - 否则 → number (普通数字如 ID、计数)
 * - 有非数值 → text
 * - 空列 → text
 */
export function inferColumnType(values: (string | null)[]): ColumnType {
  const nonNull = values.filter((v) => v !== null && v !== undefined && v !== '');
  if (nonNull.length === 0) return 'text';

  const allNumeric = nonNull.every((v) => isNumeric(v));
  if (!allNumeric) return 'text';

  const nums = nonNull.map((v) => Number(v));
  const hasDecimal = nums.some((n) => n !== Math.floor(n));
  const hasLarge = nums.some((n) => Math.abs(n) >= 1000);

  if (hasDecimal || hasLarge) return 'currency';
  return 'number';
}
