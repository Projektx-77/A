/**
 * Format number with European style (72.532,042)
 * Uses dot for thousands separator and comma for decimal separator
 */
export const formatNumber = (value: any, decimals: number = 3): string => {
  if (value === null || value === undefined || value === '') {
    return '—';
  }
  
  const num = Number(value);
  if (isNaN(num)) {
    return '—';
  }
  
  // Format with the specified number of decimal places
  const formatted = num.toFixed(decimals);
  
  // Split into integer and decimal parts
  const [integerPart, decimalPart] = formatted.split('.');
  
  // Add thousands separator (dot) to integer part
  const integerWithDots = integerPart.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  
  // Remove trailing zeros from decimal part, but keep at least one digit if there was a decimal
  let cleanedDecimal = decimalPart;
  if (decimalPart) {
    // Remove trailing zeros
    cleanedDecimal = decimalPart.replace(/0+$/, '');
    // If all decimals were zeros, keep one zero
    if (cleanedDecimal === '') {
      cleanedDecimal = '0';
    }
  }
  
  // Combine with comma as decimal separator
  return cleanedDecimal ? `${integerWithDots},${cleanedDecimal}` : integerWithDots;
};

/**
 * Format money value with European style and TMT currency
 */
export const formatMoney = (value: any, decimals: number = 3): string => {
  const formatted = formatNumber(value, decimals);
  return formatted === '—' ? '—' : `${formatted} TMT`;
};

/**
 * Format number with exactly 2 decimal places (for financial display)
 */
export const formatMoneyTwoDecimals = (value: any): string => {
  if (value === null || value === undefined || value === '') {
    return '—';
  }
  
  const num = Number(value);
  if (isNaN(num)) {
    return '—';
  }
  
  // Format with exactly 2 decimal places
  const formatted = num.toFixed(2);
  
  // Split into integer and decimal parts
  const [integerPart, decimalPart] = formatted.split('.');
  
  // Add thousands separator (dot) to integer part
  const integerWithDots = integerPart.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  
  // Combine with comma as decimal separator
  return `${integerWithDots},${decimalPart} TMT`;
};
