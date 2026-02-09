import { motion } from 'motion/react';

const InterceptXLogo = ({ className = "w-16 h-16", variant = "default" }) => {
  const variants = {
    default: { primary: "#22D3EE", secondary: "#06B6D4", accent: "#0891B2" },
    danger: { primary: "#EF4444", secondary: "#DC2626", accent: "#B91C1C" },
    warning: { primary: "#F59E0B", secondary: "#D97706", accent: "#B45309" },
    success: { primary: "#10B981", secondary: "#059669", accent: "#047857" },
  };

  const colors = variants[variant] || variants.default;

  return (
    <motion.svg
      className={className}
      viewBox="0 0 100 100"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.8, ease: "easeOut" }}
    >
      <defs>
        <radialGradient id={`radarGlow-${variant}`} cx="50%" cy="50%">
          <stop offset="0%" stopColor={colors.primary} stopOpacity="0.4" />
          <stop offset="100%" stopColor={colors.primary} stopOpacity="0" />
        </radialGradient>
        <linearGradient id={`beam-${variant}`} x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor={colors.primary} stopOpacity="0" />
          <stop offset="50%" stopColor={colors.primary} stopOpacity="0.8" />
          <stop offset="100%" stopColor={colors.primary} stopOpacity="0" />
        </linearGradient>
      </defs>

      {/* Outer radar ring - pulsing */}
      <motion.circle
        cx="50"
        cy="50"
        r="45"
        stroke={colors.primary}
        strokeWidth="1.5"
        fill="none"
        opacity="0.3"
        animate={{
          scale: [1, 1.1, 1],
          opacity: [0.3, 0.6, 0.3],
        }}
        transition={{
          duration: 3,
          repeat: Infinity,
          ease: "easeInOut"
        }}
        style={{ originX: "50px", originY: "50px" }}
      />

      {/* Middle ring */}
      <circle
        cx="50"
        cy="50"
        r="35"
        stroke={colors.secondary}
        strokeWidth="1"
        fill="none"
        opacity="0.5"
      />

      {/* Inner ring */}
      <circle
        cx="50"
        cy="50"
        r="25"
        stroke={colors.accent}
        strokeWidth="1"
        fill="none"
        opacity="0.4"
      />

      {/* Radar sweep beam - rotating */}
      <motion.line
        x1="50"
        y1="50"
        x2="50"
        y2="8"
        stroke={`url(#beam-${variant})`}
        strokeWidth="2"
        strokeLinecap="round"
        animate={{
          rotate: 360,
        }}
        transition={{
          duration: 4,
          repeat: Infinity,
          ease: "linear"
        }}
        style={{ originX: "50px", originY: "50px" }}
      />

      {/* Signal wave lines - intercepting the center */}
      <motion.path
        d="M 10 30 Q 30 28 50 30"
        stroke={colors.primary}
        strokeWidth="2"
        fill="none"
        strokeLinecap="round"
        initial={{ pathLength: 0, opacity: 0 }}
        animate={{ 
          pathLength: [0, 1, 1],
          opacity: [0, 1, 0]
        }}
        transition={{
          duration: 2,
          repeat: Infinity,
          repeatDelay: 1,
          ease: "easeInOut"
        }}
      />
      <motion.path
        d="M 90 70 Q 70 68 50 70"
        stroke={colors.primary}
        strokeWidth="2"
        fill="none"
        strokeLinecap="round"
        initial={{ pathLength: 0, opacity: 0 }}
        animate={{ 
          pathLength: [0, 1, 1],
          opacity: [0, 1, 0]
        }}
        transition={{
          duration: 2,
          delay: 0.5,
          repeat: Infinity,
          repeatDelay: 1,
          ease: "easeInOut"
        }}
      />

      {/* Central shield/monitor shape */}
      <motion.path
        d="M 50 20 L 65 28 L 65 72 L 50 80 L 35 72 L 35 28 Z"
        stroke={colors.primary}
        strokeWidth="2"
        fill={colors.primary}
        fillOpacity="0.1"
        animate={{
          fillOpacity: [0.1, 0.2, 0.1],
        }}
        transition={{
          duration: 2,
          repeat: Infinity,
          ease: "easeInOut"
        }}
      />

      {/* X marker in center - intercept symbol */}
      <motion.g
        initial={{ scale: 0 }}
        animate={{ scale: 1 }}
        transition={{ delay: 0.3, duration: 0.5, type: "spring" }}
        style={{ originX: "50px", originY: "50px" }}
      >
        <line x1="42" y1="42" x2="58" y2="58" stroke={colors.primary} strokeWidth="2.5" strokeLinecap="round" />
        <line x1="58" y1="42" x2="42" y2="58" stroke={colors.primary} strokeWidth="2.5" strokeLinecap="round" />
      </motion.g>

      {/* Corner detection nodes - sequential pulse */}
      {[
        { x: 15, y: 15 },
        { x: 85, y: 15 },
        { x: 85, y: 85 },
        { x: 15, y: 85 }
      ].map((pos, i) => (
        <motion.g key={i}>
          <motion.circle
            cx={pos.x}
            cy={pos.y}
            r="3"
            fill={colors.secondary}
            animate={{
              scale: [1, 1.5, 1],
              opacity: [0.6, 1, 0.6],
            }}
            transition={{
              duration: 1.5,
              delay: i * 0.2,
              repeat: Infinity,
              ease: "easeInOut"
            }}
          />
          <motion.circle
            cx={pos.x}
            cy={pos.y}
            r="6"
            stroke={colors.secondary}
            strokeWidth="1"
            fill="none"
            animate={{
              scale: [1, 2, 1],
              opacity: [0.5, 0, 0.5],
            }}
            transition={{
              duration: 1.5,
              delay: i * 0.2,
              repeat: Infinity,
              ease: "easeInOut"
            }}
          />
        </motion.g>
      ))}

      {/* Center pulse glow */}
      <motion.circle
        cx="50"
        cy="50"
        r="20"
        fill={`url(#radarGlow-${variant})`}
        animate={{
          scale: [1, 1.2, 1],
          opacity: [0.3, 0.6, 0.3],
        }}
        transition={{
          duration: 2,
          repeat: Infinity,
          ease: "easeInOut"
        }}
        style={{ originX: "50px", originY: "50px" }}
      />
    </motion.svg>
  );
};

export default InterceptXLogo;
