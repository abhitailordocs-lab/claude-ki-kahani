import React from 'react';
import {AbsoluteFill} from 'remotion';
import {Background} from './Backgrounds';
import {Chhotu, Dadi} from './Characters';
import type {EpisodeProps} from './types';

const FONT = '"Baloo 2", sans-serif';

export const Thumbnail: React.FC<EpisodeProps> = ({timeline}) => (
  <AbsoluteFill style={{backgroundColor: '#000', overflow: 'hidden'}}>
    <AbsoluteFill style={{transform: 'scale(1.1)'}}>
      <Background setting="aangan" t={1.3} />
    </AbsoluteFill>
    <AbsoluteFill style={{background: 'linear-gradient(90deg, rgba(0,0,0,0) 30%, rgba(10,6,30,0.75) 100%)'}} />
    <div style={{position: 'absolute', left: -20, bottom: -40}}>
      <Dadi t={2} open={0.7} speaking emotion="dramatic" width={470} />
    </div>
    <div style={{position: 'absolute', left: 400, bottom: 60}}>
      <Chhotu t={0.4} age="kid" width={260} />
    </div>
    <div style={{position: 'absolute', right: 50, top: 150, width: 640, textAlign: 'right', fontFamily: FONT,
      fontWeight: 800, fontSize: 108, lineHeight: 0.98, color: '#ffd23f',
      WebkitTextStroke: '6px #1a0f2e', paintOrder: 'stroke fill', textShadow: '0 10px 30px rgba(0,0,0,0.7)'}}>
      {timeline.thumbnail_text}
    </div>
    <div style={{position: 'absolute', left: 36, top: 30, background: '#ffb347', color: '#1a0f2e', fontFamily: FONT,
      fontWeight: 800, fontSize: 46, padding: '4px 22px', borderRadius: 14}}>EP {timeline.episode}</div>
    <div style={{position: 'absolute', right: 50, bottom: 36, fontFamily: FONT, fontWeight: 700, fontSize: 40,
      color: '#fff', opacity: 0.9}}>CLAUDE KI KAHANI</div>
  </AbsoluteFill>
);
