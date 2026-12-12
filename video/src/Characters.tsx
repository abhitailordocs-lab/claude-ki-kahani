import React from 'react';
import type {Line, Speaker} from './types';

/** How open a speaker's mouth is at time t (0 = closed, 1 = wide), from the word timings. */
export const mouthOpen = (lines: Line[], speaker: Speaker, t: number): number => {
  const ln = lines.find((l) => l.speaker === speaker && t >= l.start && t <= l.end);
  if (!ln) return 0;
  const w = ln.words.find((x) => t >= x.start && t <= x.end);
  if (!w) return 0.08;
  const p = (t - w.start) / Math.max(0.05, w.end - w.start);
  return 0.3 + 0.7 * Math.abs(Math.sin(p * Math.PI * Math.max(1, Math.round(w.text.length / 3))));
};

export const speakingLine = (lines: Line[], t: number): Line | undefined =>
  lines.find((l) => t >= l.start - 0.05 && t <= l.end + 0.05);

const blink = (t: number, seed: number) => {
  const c = (t + seed) % 4.3;
  return c < 0.12 ? 0.1 : 1;
};

type CharProps = {t: number; open: number; speaking: boolean; emotion?: string; width: number};

export const Dadi: React.FC<CharProps> = ({t, open, speaking, emotion, width}) => {
  const bob = speaking ? Math.sin(t * 5) * 2 : Math.sin(t * 1.2) * 1.5;
  const eye = blink(t, 0.7);
  const brow = emotion === 'stern' || emotion === 'serious' ? 6 : emotion === 'dramatic' ? -4 : 0;
  return (
    <svg viewBox="0 0 300 420" width={width} style={{overflow: 'visible'}}>
      <path d="M40 420 C40 300 80 250 150 245 C220 250 260 300 260 420 Z" fill="#8E1B3A" />
      <path d="M150 245 C110 260 85 330 95 420 L120 420 C115 340 130 285 170 252 Z" fill="#E8B04A" />
      <path d="M40 420 C40 300 80 250 150 245" fill="none" stroke="#E8B04A" strokeWidth={8} />
      <g transform={`translate(0 ${bob})`}>
        <rect x={130} y={200} width={40} height={50} fill="#B97A52" />
        <circle cx={150} cy={140} r={72} fill="#C98B5E" />
        <path d="M80 135 C80 75 115 58 150 58 C185 58 220 75 220 135 C205 100 180 88 150 88 C120 88 95 100 80 135 Z" fill="#ECE8E2" />
        <circle cx={150} cy={50} r={30} fill="#ECE8E2" />
        <circle cx={150} cy={108} r={5} fill="#C0182F" />
        <g transform={`translate(0 ${brow * 0.3})`} stroke="#d9d3cb" strokeWidth={5} strokeLinecap="round">
          <line x1={108} y1={116 + brow} x2={134} y2={118} />
          <line x1={166} y1={118} x2={192} y2={116 + brow} />
        </g>
        <ellipse cx={122} cy={140} rx={6} ry={7 * eye} fill="#2a1a12" />
        <ellipse cx={178} cy={140} rx={6} ry={7 * eye} fill="#2a1a12" />
        <circle cx={122} cy={140} r={20} fill="none" stroke="#3a3a3a" strokeWidth={4} />
        <circle cx={178} cy={140} r={20} fill="none" stroke="#3a3a3a" strokeWidth={4} />
        <line x1={142} y1={140} x2={158} y2={140} stroke="#3a3a3a" strokeWidth={4} />
        <path d="M102 140 C95 175 98 205 110 230" fill="none" stroke="#C9A24A" strokeWidth={2} />
        <path d="M198 140 C205 175 202 205 190 230" fill="none" stroke="#C9A24A" strokeWidth={2} />
        <path d="M140 160 Q150 168 160 160" fill="none" stroke="#9b6440" strokeWidth={3} />
        {open > 0.05 ? (
          <ellipse cx={150} cy={182} rx={15} ry={3 + 11 * open} fill="#5a2a20" />
        ) : (
          <path d="M134 180 Q150 192 166 180" fill="none" stroke="#5a2a20" strokeWidth={4} strokeLinecap="round" />
        )}
      </g>
    </svg>
  );
};

export const Bunty: React.FC<CharProps> = ({t, open, speaking, emotion, width}) => {
  const bob = speaking ? Math.sin(t * 6) * 3 : Math.sin(t * 1.5 + 1) * 2;
  const eye = blink(t, 2.1);
  const big = emotion === 'shocked' || emotion === 'excited' ? 1.35 : 1;
  return (
    <svg viewBox="0 0 300 420" width={width} style={{overflow: 'visible'}}>
      <path d="M45 420 C45 305 85 255 150 252 C215 255 255 305 255 420 Z" fill="#1F7A7A" />
      <path d="M95 262 C110 300 190 300 205 262" fill="none" stroke="#155e5e" strokeWidth={10} />
      <line x1={135} y1={300} x2={128} y2={360} stroke="#e9e3d6" strokeWidth={4} />
      <line x1={165} y1={300} x2={172} y2={360} stroke="#e9e3d6" strokeWidth={4} />
      <rect x={196} y={330} width={44} height={78} rx={8} fill="#222" stroke="#555" strokeWidth={3} />
      <rect x={201} y={337} width={34} height={60} rx={4} fill="#4ea3ff" opacity={0.85} />
      <g transform={`translate(0 ${bob})`}>
        <rect x={132} y={205} width={36} height={52} fill="#a86b42" />
        <circle cx={150} cy={145} r={70} fill="#B97A4E" />
        <path d="M78 130 L92 80 L108 100 L120 60 L138 92 L152 52 L166 90 L184 60 L194 98 L212 78 L222 132 C205 104 180 96 150 96 C120 96 96 104 78 130 Z" fill="#1d1410" />
        <ellipse cx={124} cy={145} rx={8 * big} ry={9 * eye * big} fill="#fff" />
        <ellipse cx={176} cy={145} rx={8 * big} ry={9 * eye * big} fill="#fff" />
        <circle cx={124} cy={146} r={4.5} fill="#1a0f0a" />
        <circle cx={176} cy={146} r={4.5} fill="#1a0f0a" />
        <path d="M110 124 L136 122" stroke="#1d1410" strokeWidth={6} strokeLinecap="round" />
        <path d="M164 122 L190 124" stroke="#1d1410" strokeWidth={6} strokeLinecap="round" />
        {open > 0.05 ? (
          <ellipse cx={150} cy={186} rx={16} ry={3 + 12 * open} fill="#4a1e14" />
        ) : (
          <path d="M136 184 Q150 194 164 184" fill="none" stroke="#4a1e14" strokeWidth={4} strokeLinecap="round" />
        )}
      </g>
    </svg>
  );
};

export const Dadaji: React.FC<CharProps> = ({t, open, speaking, width}) => {
  const breathe = Math.sin(t * 1.4) * 2;
  return (
    <svg viewBox="0 0 320 380" width={width} style={{overflow: 'visible'}}>
      <rect x={20} y={120} width={280} height={250} rx={40} fill="#6b3f22" />
      <rect x={45} y={150} width={230} height={200} rx={30} fill="#8a5530" />
      <g transform={`translate(0 ${breathe})`}>
        <path d="M80 360 C80 260 110 220 160 218 C210 220 240 260 240 360 Z" fill="#f2efe6" />
        <circle cx={160} cy={150} r={62} fill="#C08758" />
        <path d="M98 150 C96 120 104 105 112 100 L116 150 Z M222 150 C224 120 216 105 208 100 L204 150 Z" fill="#f4f1ea" />
        {speaking ? (
          <>
            <circle cx={138} cy={145} r={6} fill="#2a1a12" />
            <circle cx={182} cy={145} r={6} fill="#2a1a12" />
          </>
        ) : (
          <>
            <path d="M128 146 Q138 152 148 146" stroke="#2a1a12" strokeWidth={4} fill="none" />
            <path d="M172 146 Q182 152 192 146" stroke="#2a1a12" strokeWidth={4} fill="none" />
          </>
        )}
        <path d="M118 176 C135 162 150 168 160 172 C170 168 185 162 202 176 C188 184 172 180 160 178 C148 180 132 184 118 176 Z" fill="#f4f1ea" />
        {open > 0.05 && <ellipse cx={160} cy={190} rx={12} ry={3 + 8 * open} fill="#4a1e14" />}
      </g>
      {!speaking && (
        <text x={240} y={70 - ((t * 20) % 30)} fontSize={34} fontFamily="'Baloo 2', sans-serif" fontWeight={800} fill="#cfe3ff" opacity={0.85}>
          z
        </text>
      )}
    </svg>
  );
};

const AGE_SCALE: Record<string, number> = {baby: 0.5, kid: 0.68, teen: 0.84, adult: 1};

/** Chhotu: an original glowing character who stands for Claude in the flashbacks. */
export const Chhotu: React.FC<{t: number; age: string; width: number}> = ({t, age, width}) => {
  const s = AGE_SCALE[age] ?? 0;
  if (!s) return null;
  const bob = Math.sin(t * 2.2) * 8;
  const eye = blink(t, 1.3);
  const glow = 0.55 + 0.25 * Math.sin(t * 3);
  return (
    <svg viewBox="0 0 300 360" width={width * s} style={{overflow: 'visible'}}>
      <defs>
        <radialGradient id="chg" cx="50%" cy="45%" r="60%">
          <stop offset="0%" stopColor="#FFFFFF" />
          <stop offset="55%" stopColor="#BFF3FF" />
          <stop offset="100%" stopColor="#56C7E8" />
        </radialGradient>
        <radialGradient id="chhalo">
          <stop offset="0%" stopColor="#9EEBFF" stopOpacity={glow} />
          <stop offset="100%" stopColor="#9EEBFF" stopOpacity={0} />
        </radialGradient>
      </defs>
      <g transform={`translate(0 ${bob})`}>
        <circle cx={150} cy={190} r={170} fill="url(#chhalo)" />
        <line x1={150} y1={70} x2={150} y2={30} stroke="#8fdcf0" strokeWidth={6} />
        <circle cx={150} cy={24} r={12} fill="#FFE27A" opacity={0.6 + 0.4 * glow} />
        <rect x={50} y={70} width={200} height={230} rx={95} fill="url(#chg)" />
        <ellipse cx={115} cy={170} rx={18} ry={24 * eye} fill="#173447" />
        <ellipse cx={185} cy={170} rx={18} ry={24 * eye} fill="#173447" />
        <circle cx={121} cy={160} r={6} fill="#fff" />
        <circle cx={191} cy={160} r={6} fill="#fff" />
        <path d="M128 222 Q150 238 172 222" fill="none" stroke="#173447" strokeWidth={6} strokeLinecap="round" />
        <circle cx={95} cy={210} r={12} fill="#ff9fb2" opacity={0.5} />
        <circle cx={205} cy={210} r={12} fill="#ff9fb2" opacity={0.5} />
      </g>
    </svg>
  );
};
