import React from 'react';

/**
 * Switch component
 * Label + toggle switch (flex layout, no variable support)
 */
const Switch = ({ value, onChange, label, desc, className = '' }) => {
  const isOn = Boolean(value);

  const handleToggle = () => {
    onChange(!isOn);
  };

  return (
    <div className={`flex items-center justify-between w-full ${className}`}>
      <div className="flex-1">
        {label && <div className="text-sm font-medium text-gray-700">{label}</div>}
        {desc && <div className="text-xs text-gray-500 mt-0.5">{desc}</div>}
      </div>

      <button
        type="button"
        role="switch"
        aria-checked={isOn}
        onClick={handleToggle}
        className={`
          relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full
          border-2 border-transparent transition-colors duration-200 ease-in-out
          focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2
          ${isOn ? 'bg-blue-600' : 'bg-gray-200'}
        `}
      >
        <span
          aria-hidden="true"
          className={`
            pointer-events-none inline-block h-5 w-5 transform rounded-full
            bg-white shadow ring-0 transition duration-200 ease-in-out
            ${isOn ? 'translate-x-5' : 'translate-x-0'}
          `}
        />
      </button>
    </div>
  );
};

export default Switch;
