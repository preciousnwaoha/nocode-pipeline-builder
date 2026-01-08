import React from 'react';
import { ChevronRight } from 'lucide-react';

/**
 * NodeLink component
 * Displays name, desc, and chevron
 * When clicked, navigates to/focuses the linked node
 */
const NodeLink = ({ linkedNodeId, label, desc, onNavigate, className = '' }) => {
  const handleClick = () => {
    if (onNavigate) {
      onNavigate(linkedNodeId);
    }
  };

  return (
    <button
      type="button"
      onClick={handleClick}
      className={`
        w-full flex items-center justify-between px-3 py-2
        border border-gray-300 rounded-md
        hover:bg-gray-50 hover:border-gray-400
        transition-colors
        ${className}
      `}
    >
      <div className="flex-1 text-left">
        {label && <div className="text-sm font-medium text-gray-700">{label}</div>}
        {desc && <div className="text-xs text-gray-500 mt-0.5">{desc}</div>}
      </div>

      <ChevronRight size={16} className="text-gray-400" />
    </button>
  );
};

export default NodeLink;
