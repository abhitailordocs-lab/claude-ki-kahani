import React from 'react';
import {Composition, Still} from 'remotion';
import {Episode, Short} from './Episode';
import {Thumbnail} from './Thumbnail';
import sample from './sample-timeline.json';
import type {EpisodeProps, ShortProps, Timeline} from './types';

const tl = sample as unknown as Timeline;

export const Root: React.FC = () => (
  <>
    <Composition
      id="Episode"
      component={Episode}
      width={1920}
      height={1080}
      fps={30}
      durationInFrames={300}
      defaultProps={{timeline: tl} as EpisodeProps}
      calculateMetadata={({props}) => ({
        durationInFrames: Math.ceil(props.timeline.duration * props.timeline.fps),
        fps: props.timeline.fps,
      })}
    />
    <Composition
      id="Short"
      component={Short}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={300}
      defaultProps={{timeline: tl, from: 0, to: 10} as ShortProps}
      calculateMetadata={({props}) => ({
        durationInFrames: Math.ceil((props.to - props.from) * props.timeline.fps),
        fps: props.timeline.fps,
      })}
    />
    <Still id="Thumbnail" component={Thumbnail} width={1280} height={720} defaultProps={{timeline: tl} as EpisodeProps} />
  </>
);
