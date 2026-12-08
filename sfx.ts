// Soft, warm UI sound design synthesized with WebAudio (no files). Starts after the first tap.
// Everything runs through a low-pass + gentle compressor so nothing is ever harsh or hissy.
export type Kind = 'tap' | 'open' | 'close' | 'confirm' | 'error' | 'slash' | 'clash' | 'gate' | 'spell' | 'release';

let ctx: AudioContext | null = null;
let master: GainNode | null = null;
let muted = false;
try { muted = localStorage.getItem('senka-muted') === '1'; } catch { /* storage blocked */ }

export const isMuted = () => muted;
export const setMuted = (v: boolean) => {
  muted = v;
  try { localStorage.setItem('senka-muted', v ? '1' : '0'); } catch { /* storage blocked */ }
};

function boot() {
  if (ctx) return;
  ctx = new AudioContext();
  const lp = ctx.createBiquadFilter();
  lp.type = 'lowpass'; lp.frequency.value = 4800; lp.Q.value = 0.4;
  const comp = ctx.createDynamicsCompressor();
  comp.threshold.value = -20; comp.ratio.value = 3.5; comp.attack.value = 0.004; comp.release.value = 0.25;
  master = ctx.createGain();
  master.gain.value = 0.5;
  master.connect(lp); lp.connect(comp); comp.connect(ctx.destination);
}

function shape(g: GainNode, at: number, attack: number, dur: number, vol: number) {
  g.gain.setValueAtTime(0.0001, at);
  g.gain.linearRampToValueAtTime(vol, at + attack);
  g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
}

function tone(freq: number, dur: number, vol: number, o: { type?: OscillatorType; attack?: number; delay?: number; to?: number } = {}) {
  const at = ctx!.currentTime + (o.delay ?? 0);
  const osc = ctx!.createOscillator();
  osc.type = o.type ?? 'sine';
  osc.frequency.setValueAtTime(freq, at);
  if (o.to) osc.frequency.exponentialRampToValueAtTime(o.to, at + dur);
  const g = ctx!.createGain();
  shape(g, at, o.attack ?? 0.01, dur, vol);
  osc.connect(g).connect(master!);
  osc.start(at); osc.stop(at + dur + 0.05);
}

// struck-bell: a few slightly inharmonic partials with long soft decay
function bell(freq: number, vol: number, dur: number, delay = 0) {
  [[1, 1], [2.01, 0.38], [2.76, 0.22], [4.1, 0.1]].forEach(([r, v]) =>
    tone(freq * r, dur / (0.6 + r * 0.4), vol * v, { delay, attack: 0.006 }));
}

// low, round body of a drum / wooden hit
function thump(vol: number, delay = 0, dur = 0.28, from = 150, to = 46) {
  tone(from, dur, vol, { delay, to, attack: 0.004 });
}

// soft breath of air, band-limited and slow to start (a whoosh, never a hiss)
function air(from: number, to: number, dur: number, vol: number, delay = 0) {
  const at = ctx!.currentTime + delay;
  const buf = ctx!.createBuffer(1, Math.ceil(ctx!.sampleRate * dur), ctx!.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  const src = ctx!.createBufferSource();
  src.buffer = buf;
  const f = ctx!.createBiquadFilter();
  f.type = 'bandpass'; f.Q.value = 0.8;
  f.frequency.setValueAtTime(from, at);
  f.frequency.exponentialRampToValueAtTime(to, at + dur);
  const g = ctx!.createGain();
  shape(g, at, dur * 0.45, dur, vol);
  src.connect(f).connect(g).connect(master!);
  src.start(at);
}

export function play(kind: Kind) {
  if (muted) return;
  try {
    boot();
    if (ctx!.state === 'suspended') void ctx!.resume();
    switch (kind) {
      case 'tap':
        tone(700, 0.07, 0.07, { to: 600 }); tone(1400, 0.05, 0.02);
        break;
      case 'open':
        tone(392, 0.2, 0.07); tone(588, 0.28, 0.06, { delay: 0.07 }); air(300, 900, 0.22, 0.025);
        break;
      case 'close':
        tone(588, 0.14, 0.05); tone(392, 0.22, 0.055, { delay: 0.06 });
        break;
      case 'confirm':
        bell(784, 0.1, 1.2); bell(1175, 0.065, 1.3, 0.1); bell(1568, 0.04, 1.4, 0.2);
        break;
      case 'error':
        tone(262, 0.18, 0.08, { type: 'triangle' }); tone(208, 0.26, 0.08, { type: 'triangle', delay: 0.13 });
        break;
      case 'slash':
        air(450, 2400, 0.2, 0.1); thump(0.2, 0.13, 0.2, 170, 60);
        break;
      case 'clash':
        air(800, 2800, 0.12, 0.07); thump(0.28, 0.1); bell(659, 0.09, 1, 0.1); bell(988, 0.05, 0.9, 0.12);
        break;
      case 'gate':
        tone(196, 1.7, 0.07, { attack: 0.55 }); tone(294, 1.7, 0.055, { attack: 0.65 }); tone(392, 1.7, 0.045, { attack: 0.75 });
        bell(784, 0.08, 1.5, 0.9); bell(1175, 0.05, 1.5, 1.05);
        break;
      case 'spell':
        [523, 659, 784, 988].forEach((f, i) => { tone(f, 0.55, 0.055, { delay: i * 0.07 }); });
        air(500, 1800, 0.3, 0.03);
        break;
      default: // release
        thump(0.45, 0, 0.9, 120, 38); tone(55, 1.4, 0.16, { attack: 0.08 });
        bell(440, 0.09, 1.9, 0.3); bell(660, 0.055, 1.9, 0.4); air(200, 1400, 0.8, 0.04);
    }
  } catch { /* audio unavailable */ }
}
