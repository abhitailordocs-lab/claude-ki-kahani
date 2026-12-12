import React from 'react';
import {AbsoluteFill, Audio, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import * as Icons from 'lucide-react';
import {Background, ERA_GRADE} from './Backgrounds';
import {Bunty, Chhotu, Dadaji, Dadi, mouthOpen, speakingLine} from './Characters';
import type {EpisodeProps, Line, Scene, ShortProps, Timeline} from './types';

const FONT = '"Baloo 2", "Noto Sans", sans-serif';
const SPEAKER_COLOR: Record<string, string> = {dadi: '#ffb347', bunty: '#5fe0d0', dadaji: '#d9d4ff'};
const SPEAKER_NAME: Record<string, string> = {dadi: 'Dadi', bunty: 'Bunty', dadaji: 'Dadaji'};

const sceneAt = (tl: Timeline, t: number): Scene =>
  tl.scenes.find((s) => t >= s.start && t < s.end) ?? tl.scenes[tl.scenes.length - 1];

const Icon: React.FC<{name: string; size: number; color: string}> = ({name, size, color}) => {
  const C = ((Icons as unknown as Record<string, React.FC<any>>)[name] ?? Icons.Sparkles) as React.FC<any>;
  return <C size={size} color={color} strokeWidth={2.2} />;
};

/** The picture: set, colour grade, camera move and characters. */
export const Stage: React.FC<{tl: Timeline; t: number}> = ({tl, t}) => {
  const sc = sceneAt(tl, t);
  const local = t - sc.start;
  const len = Math.max(1, sc.end - sc.start);
  const grade = ERA_GRADE[sc.era] ?? ERA_GRADE.present;
  const p = Math.min(1, local / len);
  const cam =
    sc.camera === 'push' ? `scale(${1 + 0.09 * p})` :
    sc.camera === 'pan' ? `scale(1.08) translateX(${(0.5 - p) * 70}px)` : 'scale(1.02)';
  const line = speakingLine(tl.lines, t);
  const present = sc.era === 'present';
  const fadeIn = interpolate(local, [0, 0.45], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const fadeOut = interpolate(sc.end - t, [0, 0.3], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  const ch = (who: 'dadi' | 'bunty' | 'dadaji', width: number) => {
    const open = mouthOpen(tl.lines, who, t);
    const speaking = line?.speaker === who;
    const props = {t, open, speaking, emotion: speaking ? line?.emotion : undefined, width};
    return who === 'dadi' ? <Dadi {...props} /> : who === 'bunty' ? <Bunty {...props} /> : <Dadaji {...props} />;
  };

  return (
    <AbsoluteFill style={{backgroundColor: '#000', overflow: 'hidden'}}>
      <AbsoluteFill style={{transform: cam, filter: grade.filter}}>
        <Background setting={sc.setting} t={t} />
        {present ? (
          <>
            {sc.setting === 'aangan' && (
              <div style={{position: 'absolute', left: 760, bottom: 150, opacity: 0.95}}>{ch('dadaji', 300)}</div>
            )}
            <div style={{position: 'absolute', left: 170, bottom: -20}}>{ch('dadi', 470)}</div>
            <div style={{position: 'absolute', right: 170, bottom: -30}}>{ch('bunty', 470)}</div>
          </>
        ) : (
          <div style={{position: 'absolute', left: 0, right: 0, bottom: 150, display: 'flex', justifyContent: 'center'}}>
            <Chhotu t={t} age={sc.chhotu} width={420} />
          </div>
        )}
        <AbsoluteFill style={{backgroundColor: grade.tint, opacity: grade.tintOpacity, mixBlendMode: 'overlay'}} />
      </AbsoluteFill>

      {!present && line && (
        <div style={{position: 'absolute', bottom: 60, [line.speaker === 'bunty' ? 'right' : 'left']: 60, width: 230,
          height: 230, borderRadius: 999, overflow: 'hidden', border: `6px solid ${SPEAKER_COLOR[line.speaker]}`,
          background: '#1a1426', display: 'flex', justifyContent: 'center', alignItems: 'flex-start'}}>
          <div style={{marginTop: 18}}>{ch(line.speaker, 230)}</div>
        </div>
      )}

      {sc.title_card && local < 2.6 && (
        <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center',
          opacity: interpolate(local, [0.2, 0.7, 2.0, 2.6], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}}>
          <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 150, color: '#fff', letterSpacing: 4,
            textShadow: '0 8px 40px rgba(0,0,0,0.8)'}}>{sc.title_card}</div>
        </AbsoluteFill>
      )}

      {sc.name_card && t >= sc.name_card.start && t <= sc.name_card.end && (
        <div style={{position: 'absolute', left: 80, top: 90, padding: '18px 30px', background: 'rgba(10,10,20,0.82)',
          borderLeft: '10px solid #ffb347', fontFamily: FONT, color: '#fff', maxWidth: 1000,
          opacity: interpolate(t - sc.name_card.start, [0, 0.4], [0, 1], {extrapolateRight: 'clamp'})}}>
          <div style={{fontSize: 44, fontWeight: 700}}>{sc.name_card.text.split('|')[0].trim()}</div>
          {sc.name_card.text.includes('|') && (
            <div style={{fontSize: 30, opacity: 0.8}}>{sc.name_card.text.split('|')[1].trim()}</div>
          )}
        </div>
      )}

      <AbsoluteFill style={{background: 'radial-gradient(ellipse at center, rgba(0,0,0,0) 55%, rgba(0,0,0,0.55) 100%)'}} />
      <AbsoluteFill style={{backgroundColor: '#000', opacity: Math.max(fadeIn, fadeOut)}} />
    </AbsoluteFill>
  );
};

/** Pop-word cards: each key word appears as an icon at the moment it is spoken. */
export const Pops: React.FC<{tl: Timeline; t: number; fps: number; scale?: number; area?: React.CSSProperties}> =
  ({tl, t, fps, scale = 1, area}) => {
    const live = tl.lines.flatMap((l) => l.pop).filter((p) => t >= p.start && t <= p.start + 1.9);
    return (
      <AbsoluteFill style={{pointerEvents: 'none', ...area}}>
        {live.map((p, i) => {
          const s = spring({frame: (t - p.start) * fps, fps, config: {damping: 11, mass: 0.6}});
          const out = interpolate(t - p.start, [1.5, 1.9], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
          const idx = tl.lines.flatMap((l) => l.pop).indexOf(p);
          const side = idx % 2 === 0 ? {right: 90 * scale} : {left: 90 * scale};
          return (
            <div key={`${p.word}-${p.start}`} style={{position: 'absolute', top: (110 + i * 40) * scale, ...side,
              transform: `scale(${s}) rotate(${idx % 2 ? -4 : 4}deg)`, opacity: out,
              background: '#fff8e7', borderRadius: 28 * scale, padding: `${22 * scale}px ${34 * scale}px`,
              boxShadow: '0 14px 40px rgba(0,0,0,0.45)', display: 'flex', alignItems: 'center', gap: 20 * scale,
              border: `${5 * scale}px solid #ffb347`}}>
              <Icon name={p.icon} size={110 * scale} color="#3a1d5c" />
              <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 64 * scale, color: '#3a1d5c'}}>
                {p.word.toUpperCase()}
              </div>
            </div>
          );
        })}
      </AbsoluteFill>
    );
  };

/** Word-by-word captions with the current word highlighted. */
export const Captions: React.FC<{tl: Timeline; t: number; size?: number; bottom?: number; maxWidth?: number}> =
  ({tl, t, size = 54, bottom = 40, maxWidth = 1500}) => {
    const ln: Line | undefined = speakingLine(tl.lines, t);
    if (!ln || !ln.words.length) return null;
    let cur = ln.words.findIndex((w) => t < w.end);
    if (cur < 0) cur = ln.words.length - 1;
    const start = Math.floor(cur / 7) * 7;
    const chunk = ln.words.slice(start, start + 7);
    return (
      <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: bottom}}>
        <div style={{maxWidth, textAlign: 'center', fontFamily: FONT, fontWeight: 700, fontSize: size,
          lineHeight: 1.15, color: '#fff', textShadow: '0 3px 0 #000', background: 'rgba(8,6,20,0.72)',
          padding: `${size * 0.18}px ${size * 0.5}px`, borderRadius: size * 0.35}}>
          <span style={{fontSize: size * 0.6, color: SPEAKER_COLOR[ln.speaker], marginRight: 16}}>
            {SPEAKER_NAME[ln.speaker]}:
          </span>{' '}
          {chunk.map((w, i) => (
            <React.Fragment key={i}>
              <span style={{color: start + i === cur ? '#ffd23f' : '#fff'}}>{w.text}</span>{' '}
            </React.Fragment>
          ))}
        </div>
      </AbsoluteFill>
    );
  };

export const Episode: React.FC<EpisodeProps> = ({timeline}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      <Audio src={staticFile(timeline.audio)} />
      <Stage tl={timeline} t={t} />
      <Pops tl={timeline} t={t} fps={fps} />
      <Captions tl={timeline} t={t} bottom={44} maxWidth={1300} />
    </AbsoluteFill>
  );
};

/** Vertical Short: the scene in a 16:9 window, big captions and pop words around it. */
export const Short: React.FC<ShortProps> = ({timeline, from}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = from + frame / fps;
  return (
    <AbsoluteFill style={{background: 'linear-gradient(180deg, #160f2e 0%, #2a1f4d 55%, #120a1f 100%)'}}>
      <Audio src={staticFile(timeline.audio)} trimBefore={Math.round(from * fps)} />
      <div style={{position: 'absolute', top: 120, width: '100%', textAlign: 'center', fontFamily: FONT,
        fontWeight: 800, fontSize: 64, color: '#ffb347'}}>CLAUDE KI KAHANI</div>
      <div style={{position: 'absolute', top: 205, width: '100%', textAlign: 'center', fontFamily: FONT,
        fontWeight: 700, fontSize: 44, color: '#fff', opacity: 0.85}}>Episode {timeline.episode}</div>
      <div style={{position: 'absolute', top: 420, left: 0, width: 1920, height: 1080, transform: 'scale(0.5625)',
        transformOrigin: 'top left'}}>
        <Stage tl={timeline} t={t} />
      </div>
      <Pops tl={timeline} t={t} fps={fps} scale={0.75} area={{top: 1060}} />
      <Captions tl={timeline} t={t} size={70} bottom={260} maxWidth={960} />
    </AbsoluteFill>
  );
};
