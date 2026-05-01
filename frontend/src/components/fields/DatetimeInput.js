import React from 'react';

/**
 * Datetime field — wraps <input type="datetime-local">.
 *
 * Value is an ISO 8601 string as produced by the browser's datetime-local picker
 * (e.g. "2024-06-15T10:30"). The backend TimeExecutor accepts this via
 * datetime.fromisoformat().
 */
const DatetimeInput = ({ value, onChange, onBlur }) => {
  return (
    <input
      type="datetime-local"
      value={value || ''}
      onChange={e => onChange(e.target.value)}
      onBlur={e => onBlur && onBlur(e.target.value)}
      className="w-full px-2 py-1.5 text-xs border border-slate-200 dark:border-border rounded
                 bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-200
                 focus:outline-none focus:ring-1 focus:ring-primary-500 transition-colors
                 nodrag nopan"
    />
  );
};

export default DatetimeInput;
