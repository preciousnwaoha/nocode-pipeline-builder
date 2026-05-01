import React from 'react';

/**
 * Segmented pill toggle for two or more mutually exclusive options.
 *
 * Whether to use this vs a dropdown is a per-node design decision.
 * (e.g. Input node has two modes but uses a dropdown; Time and File Loader use segmented.)
 *
 * Props:
 *   options      – display labels, e.g. ['Select/ Upload File', 'File Name']
 *   optionValues – stored values, same length as options (defaults to options)
 *   value        – currently selected value (must match one of optionValues)
 *   onChange     – (value: string) => void
 *   size         – 'sm' | 'md' (default 'md')
 *   className    – extra class names
 */
const SegmentedControl = ({
  options,
  optionValues,
  value,
  onChange,
  size = 'md',
  className = '',
}) => {
  const vals = optionValues || options;

  const base    = 'flex-1 font-medium transition-colors nodrag nopan';
  const sizeMap = { sm: 'px-2 py-1 text-[0.65rem]', md: 'px-3 py-2 text-xs' };
  const pad     = sizeMap[size] || sizeMap.md;

  return (
    <div className={`flex rounded-lg overflow-hidden border border-slate-200 dark:border-border ${className}`}>
      {options.map((label, i) => {
        const val      = vals[i];
        const selected = value === val;
        return (
          <button
            key={val}
            type="button"
            onClick={() => onChange(val)}
            className={[
              base,
              pad,
              selected
                ? 'bg-primary-600 text-white'
                : 'bg-white dark:bg-gray-800 text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-gray-700',
            ].join(' ')}
          >
            {label}
          </button>
        );
      })}
    </div>
  );
};

export default SegmentedControl;
