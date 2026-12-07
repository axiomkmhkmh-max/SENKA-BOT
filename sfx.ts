// Synthesized with WebAudio: no audio files. Must first run from a user tap.
let ctx: AudioContext | null = null;
let muted = false;
try { muted = localStorage.getItem('senka-muted') === '1'; } catch { /* storage blocked */ }

export const isMuted = () => muted;
export const setMuted = (v: boolean) => {
  muted = v;
  try { localStorage.setItem('senka-muted', v ? '1' : '0'); } catch { /* storage blocked */ }
};

function fade(node: AudioNode, at: number, dur: number, vol: number) {
  const g = ctx!.createGain();
  g.gain.setValueAtTime(0.0001, at);
  g.gain.exponentialRampToValueAtTime(vol, at + 0.02);
  g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
  node.connect(g).connect(ctx!.destination);
}

function tone(from: number, to: number, dur: number, vol: number, type: OscillatorType = 'sine', delay = 0) {
  const at = ctx!.currentTime + delay;
  const o = ctx!.createOscillator();
  o.type = type;
  o.frequency.setValueAtTime(from, at);
  o.frequency.exponentialRampToValueAtTime(to, at + dur);
  fade(o, at, dur, vol);
  o.start(at); o.stop(at + dur);
}

function noise(from: number, to: number, dur: number, vol: number, delay = 0) {
  const at = ctx!.currentTime + delay;
  const buf = ctx!.createBuffer(1, Math.ceil(ctx!.sampleRate * dur), ctx!.sampleRate);
  const data = buf.getChannelData(0);
  for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  const src = ctx!.createBufferSource();
  src.buffer = buf;
  const f = ctx!.createBiquadFilter();
  f.type = 'bandpass'; f.Q.value = 1.4;
  f.frequency.setValueAtTime(from, at);
  f.frequency.exponentialRampToValueAtTime(to, at + dur);
  src.connect(f);
  fade(f, at, dur, vol);
  src.start(at);
}

export function play(kind: 'clash' | 'gate' | 'slash' | 'spell' | 'release') {
  if (muted) return;
  try {
    ctx ||= new AudioContext();
    void ctx.resume();
    if (kind === 'clash') {
      noise(900, 5000, 0.2, 0.25);               // both blades swinging in
      noise(5200, 3200, 0.09, 0.9, 0.2);         // the impact
      tone(190, 70, 0.14, 0.5, 'square', 0.2);   // weight of the hit
      [1480, 2215, 2960, 3740, 4630, 6120].forEach((f, i) =>
        tone(f, f * 0.99, 1.3 - i * 0.15, 0.13 - i * 0.015, i % 2 ? 'sine' : 'triangle', 0.2)); // ringing steel
      noise(8000, 4000, 0.45, 0.18, 0.34);       // edges grinding apart
    } else if (kind === 'gate') {
      noise(200, 900, 1.2, 0.35);
      tone(70, 45, 1.2, 0.4);
      [523, 784, 1046].forEach((f, i) => tone(f, f, 1.1, 0.08, 'sine', 0.35 + i * 0.14));
    } else if (kind === 'slash') {
      noise(7000, 900, 0.22, 0.6);
      tone(2400, 2100, 0.35, 0.07, 'triangle', 0.05);
    } else if (kind === 'spell') {
      tone(220, 880, 0.45, 0.14, 'sawtooth');
      noise(500, 4000, 0.45, 0.2);
    } else {
      tone(55, 30, 1.6, 0.6);
      tone(110, 440, 0.9, 0.14, 'sawtooth');
      noise(150, 5000, 0.9, 0.35);
      noise(8000, 600, 0.4, 0.6, 0.9);
    }
  } catch { /* audio unavailable */ }
}
