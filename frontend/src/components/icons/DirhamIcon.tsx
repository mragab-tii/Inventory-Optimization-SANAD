import React from 'react';

interface DirhamIconProps {
  size?: number;
  className?: string;
  color?: string;
}

export const DirhamIcon: React.FC<DirhamIconProps> = ({
  size = 24,
  className = '',
  color = 'currentColor'
}) => {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
    >
      {/* Letter D */}
      <path
        d="M6 4H12C16.4183 4 20 7.58172 20 12C20 16.4183 16.4183 20 12 20H6V4Z"
        stroke={color}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        fill="none"
      />
      {/* Vertical line of D */}
      <line
        x1="6"
        y1="4"
        x2="6"
        y2="20"
        stroke={color}
        strokeWidth="2"
        strokeLinecap="round"
      />
      {/* Two horizontal lines */}
      <line
        x1="4"
        y1="10"
        x2="16"
        y2="10"
        stroke={color}
        strokeWidth="2"
        strokeLinecap="round"
      />
      <line
        x1="4"
        y1="14"
        x2="16"
        y2="14"
        stroke={color}
        strokeWidth="2"
        strokeLinecap="round"
      />
    </svg>
  );
};
