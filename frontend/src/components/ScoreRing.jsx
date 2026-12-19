import React from 'react';

export default function ScoreRing({ score = 0, label = 'Match Score', size = 148 }) {
  const safeScore = Math.max(0, Math.min(100, Number(score) || 0));
  const stroke = 11;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (safeScore / 100) * circumference;

  let color = '#e11d48';
  if (safeScore >= 80) color = '#059669';
  else if (safeScore >= 60) color = '#4f46e5';
  else if (safeScore >= 40) color = '#d97706';

  return (
    <div className="score-ring-wrap" style={{ width: size, height: size }}>
      <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }}>
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#e2e8f0"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          style={{ transition: 'stroke-dashoffset 0.5s ease' }}
        />
      </svg>
      <div className="score-ring-center">
        <div className="score-ring-value">{Math.round(safeScore)}%</div>
        <div className="score-ring-label">{label}</div>
      </div>
    </div>
  );
}
