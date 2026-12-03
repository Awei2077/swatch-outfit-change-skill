import React from 'react';
import { Composition } from 'remotion';
import { VIDEO_SPEC } from './config/looksConfig';
import { SwatchOutfitsComp } from './SwatchOutfitsComp';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="SwatchOutfits"
        component={SwatchOutfitsComp}
        durationInFrames={VIDEO_SPEC.durationInFrames}
        fps={VIDEO_SPEC.fps}
        width={VIDEO_SPEC.width}
        height={VIDEO_SPEC.height}
      />
    </>
  );
};
