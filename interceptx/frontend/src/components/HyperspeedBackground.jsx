import Hyperspeed, { hyperspeedPresets } from './Hyperspeed';

const HyperspeedBackground = ({ verdict = 'ok' }) => {
  // Map verdict states to different hyperspeed presets
  const presetMap = {
    ok: hyperspeedPresets.one,
    suspicious: hyperspeedPresets.three,
    compromised: hyperspeedPresets.two
  };

  const selectedPreset = presetMap[verdict] || hyperspeedPresets.one;

  return <Hyperspeed effectOptions={selectedPreset} />;
};

export default HyperspeedBackground;

