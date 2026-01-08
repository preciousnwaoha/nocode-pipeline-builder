import React from "react";
import { CircleQuestionMarkIcon, CircleXIcon, InfoIcon } from "lucide-react";
/**
 * Dropdown component
 * Standard select dropdown (no variable support needed)
 */
const Dropdown = ({
  value,
  onChange,
  options = [],
  label,
  desc,
  className = "",
}) => {
  return (
    <div className={`w-full text-left nodrag ${className}`}>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="nodrag w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm bg-white"
      >
        {options.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
      {desc && (
        <div className="flex items-center gap-1 mt-1">
          <CircleQuestionMarkIcon
            size={10}
            className="text-slate-600 flex-shrink-0"
          />
          <div className="text-[0.65rem] text-gray-600">{desc}</div>
        </div>
      )}
    </div>
  );
};

export default Dropdown;
