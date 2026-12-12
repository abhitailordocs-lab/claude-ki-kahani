import React from 'react';

/** Colour grade per era: the same set looks different in each year of the story. */
export const ERA_GRADE: Record<string, {filter: string; tint: string; tintOpacity: number}> = {
  present: {filter: 'none', tint: '#ff9a3c', tintOpacity: 0.06},
  '1948': {filter: 'sepia(0.85) contrast(1.05)', tint: '#6b4a2a', tintOpacity: 0.18},
  '2016': {filter: 'sepia(0.55)', tint: '#7a5a3a', tintOpacity: 0.12},
  '2017': {filter: 'sepia(0.5)', tint: '#7a5a3a', tintOpacity: 0.12},
  '2020': {filter: 'sepia(0.45) saturate(0.9)', tint: '#7a5a3a', tintOpacity: 0.12},
  '2021': {filter: 'sepia(0.4) saturate(0.9)', tint: '#806040', tintOpacity: 0.1},
  '2022': {filter: 'saturate(0.8) hue-rotate(-10deg)', tint: '#2a4a7a', tintOpacity: 0.22},
  '2023': {filter: 'saturate(1.35)', tint: '#a23cff', tintOpacity: 0.14},
  '2024': {filter: 'saturate(1.2)', tint: '#00b3a4', tintOpacity: 0.12},
  '2025': {filter: 'saturate(1.15)', tint: '#00a0c8', tintOpacity: 0.12},
  '2026': {filter: 'saturate(0.95) contrast(1.05)', tint: '#3a6ea5', tintOpacity: 0.16},
};

const W = 1920;
const H = 1080;

const Stars: React.FC<{t: number; n?: number}> = ({t, n = 70}) => (
  <g>
    {Array.from({length: n}, (_, i) => {
      const x = (i * 337) % W;
      const y = (i * 151) % 520;
      const tw = 0.4 + 0.6 * Math.abs(Math.sin(t * 1.3 + i));
      return <circle key={i} cx={x} cy={y} r={(i % 3) + 1} fill="#fff" opacity={tw * 0.8} />;
    })}
  </g>
);

const Aangan: React.FC<{t: number}> = ({t}) => {
  const flicker = 0.85 + 0.15 * Math.sin(t * 9) * Math.sin(t * 3.7);
  return (
    <svg viewBox={`0 0 ${W} ${H}`} width="100%" height="100%" preserveAspectRatio="xMidYMid slice">
      <defs>
        <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#0b1033" />
          <stop offset="100%" stopColor="#2a1f4d" />
        </linearGradient>
        <radialGradient id="lamp" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#ffd27a" stopOpacity={0.9 * flicker} />
          <stop offset="100%" stopColor="#ffb347" stopOpacity={0} />
        </radialGradient>
      </defs>
      <rect width={W} height={H} fill="url(#sky)" />
      <Stars t={t} />
      <circle cx={1580} cy={170} r={70} fill="#f6f1d8" />
      <circle cx={1610} cy={150} r={70} fill="#0f1438" opacity={0.92} />
      <path d={`M0 640 H${W} V${H} H0 Z`} fill="#3b2a3d" />
      <path d={`M0 600 H${W} V650 H0 Z`} fill="#5a3d4a" />
      {Array.from({length: 24}, (_, i) => (
        <rect key={i} x={i * 82 + 10} y={560} width={30} height={45} rx={6} fill="#6b4757" />
      ))}
      <rect x={0} y={900} width={W} height={180} fill="#2b1d2c" />
      <circle cx={960} cy={520} r={420} fill="url(#lamp)" />
      <g transform="translate(940 455)">
        <rect x={-14} y={-60} width={28} height={14} fill="#3a2a1a" />
        <rect x={-26} y={-46} width={52} height={80} rx={10} fill="#ffcf6b" opacity={0.95 * flicker} stroke="#3a2a1a" strokeWidth={6} />
        <rect x={-30} y={34} width={60} height={12} fill="#3a2a1a" />
      </g>
    </svg>
  );
};

const Lab: React.FC<{t: number}> = ({t}) => (
  <svg viewBox={`0 0 ${W} ${H}`} width="100%" height="100%" preserveAspectRatio="xMidYMid slice">
    <rect width={W} height={H} fill="#0d1726" />
    {Array.from({length: 5}, (_, i) => (
      <g key={i}>
        <rect x={120 + i * 360} y={90} width={260} height={360} fill="#142640" stroke="#24406a" strokeWidth={6} />
        {Array.from({length: 12}, (_, j) => (
          <rect key={j} x={140 + i * 360 + (j % 4) * 60} y={120 + Math.floor(j / 4) * 100} width={22}
            height={40} fill="#ffd98a" opacity={((i * 7 + j * 3) % 5) / 6 + 0.1} />
        ))}
      </g>
    ))}
    <rect y={760} width={W} height={320} fill="#0a121e" />
    {Array.from({length: 4}, (_, i) => (
      <g key={i} transform={`translate(${200 + i * 440} 640)`}>
        <rect width={300} height={20} y={120} fill="#22344f" />
        <rect x={60} width={180} height={115} rx={8} fill="#1b2b44" stroke="#3a5a86" strokeWidth={5} />
        <rect x={72} y={12} width={156} height={90} fill="#5fb6ff" opacity={0.35 + 0.15 * Math.sin(t * 2 + i)} />
      </g>
    ))}
  </svg>
);

const Exit: React.FC<{t: number}> = ({t}) => (
  <svg viewBox={`0 0 ${W} ${H}`} width="100%" height="100%" preserveAspectRatio="xMidYMid slice">
    <rect width={W} height={H} fill="#2a2620" />
    <rect x={260} y={80} width={900} height={760} fill="#4a4338" />
    {Array.from({length: 24}, (_, j) => (
      <rect key={j} x={310 + (j % 6) * 140} y={130 + Math.floor(j / 6) * 140} width={80} height={90} fill="#e8d6a8" opacity={0.5} />
    ))}
    <rect x={630} y={660} width={160} height={180} fill="#f3e2b0" />
    <path d={`M630 840 L-200 ${H} H${W} L790 840 Z`} fill="#3a342c" />
    <circle cx={1550} cy={260} r={90} fill="#f1dca0" opacity={0.6 + 0.1 * Math.sin(t)} />
  </svg>
);

const City: React.FC<{t: number}> = ({t}) => (
  <svg viewBox={`0 0 ${W} ${H}`} width="100%" height="100%" preserveAspectRatio="xMidYMid slice">
    <rect width={W} height={H} fill="#120a2a" />
    <Stars t={t} n={40} />
    {Array.from({length: 4}, (_, k) => {
      const p = ((t * 0.6 + k * 0.27) % 1);
      const cx = 300 + k * 430;
      const cy = 200 + (k % 2) * 90;
      return (
        <g key={k} opacity={1 - p}>
          {Array.from({length: 14}, (_, i) => {
            const a = (i / 14) * Math.PI * 2;
            return <circle key={i} cx={cx + Math.cos(a) * p * 160} cy={cy + Math.sin(a) * p * 160} r={6}
              fill={['#ff5fa2', '#ffd166', '#5ff2ff', '#9b7bff'][k]} />;
          })}
        </g>
      );
    })}
    {Array.from({length: 16}, (_, i) => {
      const h = 220 + ((i * 97) % 300);
      return <rect key={i} x={i * 122} y={H - 200 - h} width={110} height={h + 200} fill={i % 2 ? '#1d1440' : '#251a52'} />;
    })}
    <rect y={H - 160} width={W} height={160} fill="#0c0820" />
  </svg>
);

const Montage: React.FC<{t: number}> = ({t}) => (
  <svg viewBox={`0 0 ${W} ${H}`} width="100%" height="100%" preserveAspectRatio="xMidYMid slice">
    <rect width={W} height={H} fill="#0a1424" />
    {Array.from({length: 18}, (_, i) => {
      const x = ((i * 211 + t * 900) % (W + 800)) - 400;
      return <rect key={i} x={x} y={i * 62} width={420} height={10} rx={5} fill={i % 3 ? '#2c6db0' : '#7fd6ff'} opacity={0.35} transform={`rotate(-12 ${x} ${i * 62})`} />;
    })}
    <circle cx={960} cy={540} r={330} fill="none" stroke="#3b82c4" strokeWidth={4} strokeDasharray="12 24" transform={`rotate(${t * 20} 960 540)`} />
  </svg>
);

const Vault: React.FC<{t: number}> = ({t}) => (
  <svg viewBox={`0 0 ${W} ${H}`} width="100%" height="100%" preserveAspectRatio="xMidYMid slice">
    <rect width={W} height={H} fill="#0b0f16" />
    <circle cx={960} cy={500} r={380} fill="#7fdcff" opacity={0.08 + 0.05 * Math.sin(t * 2)} />
    <circle cx={960} cy={500} r={330} fill="#2b3440" stroke="#9fb3c8" strokeWidth={14} />
    <circle cx={960} cy={500} r={250} fill="#36414f" stroke="#5f7080" strokeWidth={8} />
    <g transform={`rotate(${t * 8} 960 500)`} stroke="#c9d6e3" strokeWidth={16} strokeLinecap="round">
      <line x1={960} y1={380} x2={960} y2={620} />
      <line x1={840} y1={500} x2={1080} y2={500} />
    </g>
    <circle cx={960} cy={500} r={46} fill="#c9d6e3" />
  </svg>
);

const Chalkboard: React.FC<{t: number}> = () => (
  <svg viewBox={`0 0 ${W} ${H}`} width="100%" height="100%" preserveAspectRatio="xMidYMid slice">
    <rect width={W} height={H} fill="#2a1d16" />
    <rect x={260} y={110} width={1400} height={720} rx={18} fill="#1f4a3a" stroke="#8a5a35" strokeWidth={30} />
    <text x={960} y={230} textAnchor="middle" fontFamily="'Baloo 2', sans-serif" fontWeight={800} fontSize={96} fill="#f3f0e6" opacity={0.92}>
      KAHANI KA SACH
    </text>
    <path d="M560 270 H1360" stroke="#f3f0e6" strokeWidth={5} opacity={0.6} strokeDasharray="20 14" />
  </svg>
);

const Timeline: React.FC<{t: number}> = ({t}) => (
  <svg viewBox={`0 0 ${W} ${H}`} width="100%" height="100%" preserveAspectRatio="xMidYMid slice">
    <rect width={W} height={H} fill="#1b1410" />
    <rect x={-100} y={480} width={W + 200} height={40} fill="#d9b26a" />
    {Array.from({length: 14}, (_, i) => {
      const x = ((i * 180 - t * 60) % (W + 180) + W + 180) % (W + 180) - 90;
      return <rect key={i} x={x} y={440} width={10} height={120} fill="#f3dfb2" />;
    })}
  </svg>
);

const Paper: React.FC<{t: number}> = ({t}) => (
  <svg viewBox={`0 0 ${W} ${H}`} width="100%" height="100%" preserveAspectRatio="xMidYMid slice">
    <rect width={W} height={H} fill="#3a2b20" />
    <g transform={`rotate(${-3 + Math.sin(t * 0.4)} 960 540)`}>
      <rect x={560} y={90} width={800} height={900} fill="#f5f0e2" />
      {Array.from({length: 22}, (_, i) => (
        <rect key={i} x={620} y={190 + i * 34} width={i % 5 === 4 ? 420 : 680} height={10} rx={5} fill="#b9b2a0" />
      ))}
      <rect x={620} y={120} width={480} height={30} rx={8} fill="#6a6250" />
    </g>
  </svg>
);

export const Background: React.FC<{setting: string; t: number}> = ({setting, t}) => {
  switch (setting) {
    case 'lab': return <Lab t={t} />;
    case 'exit': return <Exit t={t} />;
    case 'city': return <City t={t} />;
    case 'montage': return <Montage t={t} />;
    case 'vault': return <Vault t={t} />;
    case 'chalkboard': return <Chalkboard t={t} />;
    case 'timeline': return <Timeline t={t} />;
    case 'paper': return <Paper t={t} />;
    default: return <Aangan t={t} />;
  }
};
