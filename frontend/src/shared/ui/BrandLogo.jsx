import React from 'react';

const BrandLogo = ({ size = 'default', className = '' }) => {
  const dimensions = {
    small: { width: 32, height: 32, fontSize: 14 },
    default: { width: 40, height: 40, fontSize: 16 },
    large: { width: 48, height: 48, fontSize: 18 }
  };

  const { width, height, fontSize } = dimensions[size] || dimensions.default;

  return (
    <div className={`relative ${className}`} style={{ width, height }}>
      <svg
        width={width}
        height={height}
        viewBox="0 0 100 100"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        {/* Gradient Definitions */}
        <defs>
          <linearGradient id="logoGradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" style={{ stopColor: '#8B5CF6', stopOpacity: 1 }} />
            <stop offset="50%" style={{ stopColor: '#A78BFA', stopOpacity: 1 }} />
            <stop offset="100%" style={{ stopColor: '#EC4899', stopOpacity: 1 }} />
          </linearGradient>
          
          <linearGradient id="keyGradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" style={{ stopColor: '#F472B6', stopOpacity: 1 }} />
            <stop offset="100%" style={{ stopColor: '#E879F9', stopOpacity: 1 }} />
          </linearGradient>

          {/* Glow effect */}
          <filter id="glow">
            <feGaussianBlur stdDeviation="3" result="coloredBlur"/>
            <feMerge>
              <feMergeNode in="coloredBlur"/>
              <feMergeNode in="SourceGraphic"/>
            </feMerge>
          </filter>
        </defs>

        {/* Background Circle with gradient */}
        <circle 
          cx="50" 
          cy="50" 
          r="48" 
          fill="url(#logoGradient)" 
          opacity="0.95"
          filter="url(#glow)"
        />

        {/* Key Shape */}
        <g transform="translate(50, 50)">
          {/* Key shaft */}
          <rect 
            x="-25" 
            y="-3" 
            width="35" 
            height="6" 
            rx="3" 
            fill="#FFFFFF" 
            opacity="0.95"
          />
          
          {/* Key head (circle) */}
          <circle 
            cx="18" 
            cy="0" 
            r="12" 
            fill="none" 
            stroke="#FFFFFF" 
            strokeWidth="4" 
            opacity="0.95"
          />
          
          {/* Inner circle detail */}
          <circle 
            cx="18" 
            cy="0" 
            r="5" 
            fill="#FFFFFF" 
            opacity="0.95"
          />
          
          {/* Key teeth */}
          <rect 
            x="-25" 
            y="3" 
            width="6" 
            height="8" 
            rx="1" 
            fill="#FFFFFF" 
            opacity="0.95"
          />
          <rect 
            x="-16" 
            y="3" 
            width="6" 
            height="12" 
            rx="1" 
            fill="#FFFFFF" 
            opacity="0.95"
          />
          <rect 
            x="-7" 
            y="3" 
            width="6" 
            height="6" 
            rx="1" 
            fill="#FFFFFF" 
            opacity="0.95"
          />
        </g>

        {/* Bridge arc connecting */}
        <path
          d="M 30 45 Q 50 25, 70 45"
          stroke="#FFFFFF"
          strokeWidth="3"
          fill="none"
          opacity="0.7"
          strokeLinecap="round"
        />

        {/* Small lock icon detail at bottom */}
        <rect
          x="44"
          y="65"
          width="12"
          height="10"
          rx="2"
          fill="#FFFFFF"
          opacity="0.8"
        />
        <path
          d="M 47 65 L 47 60 Q 47 56, 50 56 Q 53 56, 53 60 L 53 65"
          stroke="#FFFFFF"
          strokeWidth="2"
          fill="none"
          opacity="0.8"
        />
      </svg>
    </div>
  );
};

export default BrandLogo;
