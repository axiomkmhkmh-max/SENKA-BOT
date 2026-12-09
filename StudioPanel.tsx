import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Catalog, Design, Profile, StudioState, studio } from './studioApi.js';
import skinArtwork from './assets/skin-celadon-warden.png';
import bladeArtwork from './assets/zanpakuto-moon-jade.png';
import './studio.css';

// SENKA palette only (no reds, no cyan, no neon). Colours chosen for designs come from the server's catalog.
const C = { obsidian: '#080b09', gunmetal: '#1a241b', mist: '#a9b1a1', jade: '#91b29a', champagne: '#c7b58b', ash: '#dce2d7' };
const box: React.CSSProperties = { background: 'linear-gradient(145deg,#202a21,#131a14 65%,#101510)', border: `1px solid ${C.jade}66`, borderRadius: 17, padding: 15, marginBottom: 14, boxShadow: 'inset 0 1px 0 #ffffff20,inset 0 -3px 0 #03050380,0 5px 0 #050805,0 16px 28px #0009' };
const btn = (on = false): React.CSSProperties => ({
  background: on ? 'linear-gradient(135deg,#e7e3d4,#c6d8c0 45%,#91b29a)' : 'linear-gradient(145deg,#202a21,#111711)', color: on ? C.obsidian : C.ash,
  border: `1px solid ${on ? C.champagne : C.jade}`, borderRadius: 11, padding: '8px 12px', fontSize: 12, fontWeight: 700,
  minHeight: 38, cursor: 'pointer', boxShadow: on ? 'inset 0 1px 0 #ffffffaa,0 3px 0 #53644f,0 8px 14px #0008' : 'inset 0 1px 0 #ffffff18,0 3px 0 #050805,0 7px 12px #0007',
});
const input: React.CSSProperties = { width: '100%', background: 'linear-gradient(145deg,#0b100c,#141c15)', color: C.ash, border: `1px solid ${C.jade}88`, borderRadius: 11, padding: 10, fontSize: 13, boxSizing: 'border-box', boxShadow: 'inset 0 2px 7px #0009,0 1px 0 #ffffff0c' };
const label: React.CSSProperties = { color: C.jade, fontSize: 10, fontWeight: 700, letterSpacing: 1.2, textTransform: 'uppercase', margin: '13px 0 6px' };

const nice = (s: string) => s.replace(/_/g, ' ');
const hex = (cat: Catalog, id: string) => cat.palette[id] || C.mist;
const completeSkinData = (data: any, cat: Catalog) => ({
  layers: Object.fromEntries(Object.entries(cat.skin_layers).map(([k, options]) => [k, data?.layers?.[k] ?? options[0]])),
  colors: Object.fromEntries(cat.skin_colors.map((k) => [k, data?.colors?.[k] ?? ({ primary: 'obsidian', secondary: 'gunmetal', trim: 'champagne' }[k] || 'obsidian')])),
});

// ---------- layered 2D previews (architecture keeps layers separate so a 3D renderer can replace them later) ----------
const FacePreview: React.FC<{ layers: any; trim: string }> = ({ layers, trim }) => {
  const face = layers.face_shape || 'oval', eyes = layers.eye_style || 'calm', hair = layers.hair || 'tied', makeup = layers.makeup || 'natural';
  const shape = face === 'angular' ? 'M46 51 Q80 27 114 51 L108 93 L80 122 L52 93Z'
    : face === 'soft' ? 'M48 51 Q80 32 112 51 Q118 78 107 101 Q98 119 80 123 Q62 119 53 101 Q42 78 48 51Z'
      : face === 'heart' ? 'M46 51 Q80 28 114 51 L108 88 L80 123 L52 88Z'
        : 'M48 51 Q80 31 112 51 L108 95 Q99 119 80 123 Q61 119 52 95Z';
  const backHair = hair === 'short' ? 'M43 82 Q38 35 80 31 Q122 35 117 82 L108 73 L104 54 Q80 43 56 54 L52 73Z'
    : hair === 'long' ? 'M42 83 Q37 34 80 30 Q123 34 118 83 L120 151 L103 139 L108 58 Q80 42 52 58 L57 139 L40 151Z'
      : hair === 'flowing' ? 'M42 83 Q36 35 80 30 Q124 35 118 83 L137 145 L116 139 L107 57 Q80 41 52 57 L45 138 L26 151Z'
        : 'M43 82 Q38 35 80 31 Q122 35 117 82 L113 113 L104 56 Q80 42 56 56 L52 113Z';
  const fringe = hair === 'short' ? 'M47 70 Q48 41 79 38 Q106 39 113 63 Q96 51 81 56 Q65 55 47 70Z'
    : hair === 'flowing' ? 'M45 72 Q45 39 79 37 Q108 39 115 66 Q101 55 89 55 Q73 59 64 72 L61 60Z'
      : 'M46 71 Q47 39 80 37 Q108 39 114 65 Q99 55 88 54 Q70 55 62 73 L58 59Z';
  const eyePath = eyes === 'sharp' ? 'M57 78 Q67 69 77 78 M83 78 Q93 69 103 78'
    : eyes === 'narrow' ? 'M58 79 Q67 74 77 79 M83 79 Q93 74 102 79'
      : eyes === 'spirit' ? 'M57 78 Q67 68 77 78 M83 78 Q93 68 103 78'
        : 'M58 78 Q67 71 77 78 M83 78 Q93 71 102 78';
  const iris = eyes === 'spirit' ? trim : '#252b25';
  return (
    <svg className="studio-face-svg" viewBox="0 0 160 170" role="img" aria-label="Live face, hair and makeup preview">
      <path d="M43 80 Q38 34 80 30 Q122 34 117 80 L126 147 Q80 161 34 147Z" fill="#171b17" stroke={trim} strokeWidth="1.2" />
      <path d="M68 112 L68 139 Q80 150 92 139 L92 112Z" fill="#a5aa9d" />
      <path d={shape} fill="#d5d0bc" stroke="#f0ead8" strokeOpacity=".28" strokeWidth="1.4" />
      <path d={eyePath} fill="none" stroke={makeup === 'liner' ? trim : '#45493e'} strokeWidth={eyes === 'spirit' ? 3 : 2.4} strokeLinecap="round" />
      <circle cx="68" cy="78" r={eyes === 'narrow' ? 2 : 3.1} fill={iris} /><circle cx="93" cy="78" r={eyes === 'narrow' ? 2 : 3.1} fill={iris} />
      <path d="M80 79 L77 97 L82 99" fill="none" stroke="#8d8a7d" strokeWidth="1.6" strokeLinecap="round" />
      <path d="M72 107 Q80 111 88 107" fill="none" stroke={makeup === 'natural' ? '#75665e' : trim} strokeWidth="1.7" strokeLinecap="round" />
      {makeup === 'seal' && <path d="M80 50 L84 56 L80 62 L76 56Z" fill={trim} />}
      {makeup === 'scar' && <path d="M96 84 L88 99 L92 103" fill="none" stroke="#8d8a7d" strokeWidth="1.4" />}
      {layers.mask !== 'none' && <path d={layers.mask === 'half' ? 'M55 84 H105 L101 106 Q80 114 59 106Z' : layers.mask === 'ritual' ? 'M53 63 H107 L103 107 Q80 116 57 107Z' : 'M54 78 H106 V109 H54Z'} fill="#141914" stroke={trim} strokeWidth="1.5" />}
      <path d={fringe} fill="#171b17" stroke={trim} strokeOpacity=".4" strokeWidth="1.1" />
      <path d="M58 48 Q80 37 102 48" fill="none" stroke="#dce2d72a" strokeWidth="2" />
    </svg>
  );
};

export const SkinPreview: React.FC<{ data: any; cat: Catalog }> = ({ data, cat }) => {
  const L = data.layers, p = hex(cat, data.colors.primary), s = hex(cat, data.colors.secondary), t = hex(cat, data.colors.trim);
  const metal = L.material === 'brushed_metal', silk = L.material === 'silk';
  const bodyScale = L.body_type === 'broad' ? 1.12 : L.body_type === 'slender' ? 0.9 : L.body_type === 'athletic' ? 1.05 : 1;
  return (
    <div className="studio-preview-stage studio-preview-skin" role="group" aria-label="Outfit preview">
      <div className="studio-preview-seal" />
      <img className="studio-preview-art" src={skinArtwork} alt="" />
      <div className="studio-preview-caption"><b>CELADON WARDEN</b><small>LIVE OUTFIT DESIGN</small></div>
      <div className="studio-face-detail"><span>FACE / HAIR / MAKEUP</span><FacePreview layers={L} trim={t} /></div>
      <div className="studio-preview-swatch"><span>COLOR / LAYER PREVIEW</span>
    <svg viewBox="0 0 200 320" role="img" aria-label="Editable outfit preview">
      {L.cloak !== 'none' && <path d={L.cloak === 'short' ? 'M60 80 L140 80 L150 170 L50 170Z' : 'M55 78 L145 78 L165 280 L35 280Z'} fill={s} opacity={0.85} />}
      {L.cloak === 'hooded' && <path d="M72 52 Q100 20 128 52 L120 80 L80 80Z" fill={s} />}
      <circle cx="100" cy="48" r="20" fill="#c6c2ae" />
      <path d={L.hair === 'short' ? 'M80 43 Q79 25 100 25 Q121 28 120 44 L113 39 Q100 33 86 41Z' : L.hair === 'long' ? 'M80 44 Q77 23 100 24 Q123 25 120 45 L121 97 L113 86 L113 42 Q100 32 87 42 L88 87 L79 98Z' : L.hair === 'flowing' ? 'M79 44 Q77 22 100 23 Q124 24 121 45 L133 96 L119 88 L113 42 Q100 32 87 42 L78 90 L68 99Z' : 'M80 44 Q78 23 100 24 Q122 25 120 43 L114 39 Q100 33 86 41 L85 50Z'} fill={C.obsidian} stroke={t} strokeWidth="1" />
      <path d={L.eye_style === 'sharp' ? 'M87 45l7-3M106 42l7 3' : 'M87 45h6M107 45h6'} stroke={L.makeup === 'liner' ? t : C.obsidian} strokeWidth="1.5" />
      {L.makeup === 'seal' && <path d="M100 32l3 4-3 4-3-4Z" fill={t} />}
      {L.makeup === 'scar' && <path d="M112 45l-4 8" stroke={t} strokeWidth="1.5" />}
      {L.mask !== 'none' && <path d={L.mask === 'half' ? 'M82 48 H118 V66 Q100 76 82 66Z' : L.mask === 'ritual' ? 'M80 32 H120 V64 Q100 76 80 64Z' : 'M80 50 H120 V70 H80Z'} fill={C.obsidian} stroke={t} />}
      <g transform={`translate(${100 - 100 * bodyScale} 0) scale(${bodyScale} 1)`}>
      <path d={L.upper === 'plated' ? 'M62 76 H138 L130 160 H70Z' : L.upper === 'wrapped' ? 'M66 76 H134 L126 160 H74Z' : 'M64 76 H136 L128 160 H72Z'} fill={p} />
      {L.upper === 'layered' && <path d="M64 100 H136" stroke={t} strokeWidth="3" />}
      <path d="M72 160 H128 L136 262 H108 L100 190 L92 262 H64Z" fill={L.lower === 'tapered' ? s : p} stroke={t} strokeWidth="1" />
      <rect x="70" y="150" width="60" height="8" fill={t} />
      {L.shoulder !== 'none' && <><ellipse cx="62" cy="80" rx="16" ry="8" fill={t} /><ellipse cx="138" cy="80" rx="16" ry="8" fill={t} /></>}
      <rect x="40" y="90" width="22" height="72" fill={p} /><rect x="138" y="90" width="22" height="72" fill={p} />
      {L.gloves !== 'none' && <><rect x="38" y="150" width="26" height="16" fill={s} stroke={t} /><rect x="136" y="150" width="26" height="16" fill={s} stroke={t} /></>}
      {L.accessory !== 'none' && <circle cx="100" cy="96" r="6" fill={t} />}
      <rect x="62" y="262" width="34" height="14" fill={L.footwear === 'boots' ? s : C.gunmetal} stroke={t} />
      <rect x="104" y="262" width="34" height="14" fill={L.footwear === 'boots' ? s : C.gunmetal} stroke={t} />
      </g>
      {metal && [90, 110, 130].map((y) => <line key={y} x1="66" x2="134" y1={y} y2={y} stroke={C.ash} opacity="0.18" />)}
      {silk && <path d="M70 80 L96 150" stroke={C.ash} opacity="0.2" strokeWidth="6" />}
      {L.fx !== 'none' && [0, 1, 2, 3, 4, 5].map((i) => <circle key={i} cx={40 + i * 24} cy={300 - ((i * 37) % 120)} r="2" fill={t} opacity="0.55" />)}
    </svg>
      </div>
    </div>
  );
};

export const BladePreview: React.FC<{ data: any; cat: Catalog }> = ({ data, cat }) => {
  const P = data.parts, bc = hex(cat, data.colors.blade_color), hc = hex(cat, data.colors.handle_color), sc = hex(cat, data.colors.scabbard_color);
  const len = 120 + P.blade_length * 30;           // cosmetic length only
  const gx = 70, bx = gx + 8;
  const guard = P.guard_shape === 'six_point' ? <polygon points={`${gx},40 ${gx + 8},28 ${gx + 16},40 ${gx + 16},56 ${gx + 8},68 ${gx},56`} />
    : P.guard_shape === 'hollow_ring' ? <circle cx={gx + 8} cy="48" r="16" fill="none" strokeWidth="5" />
    : P.guard_shape === 'minimal' ? <rect x={gx + 2} y="38" width="10" height="20" />
    : <path d={`M${gx} 32 Q${gx + 20} 48 ${gx} 64Z`} />;
  return (
    <div className="studio-preview-stage studio-preview-blade" role="group" aria-label="Blade preview">
      <div className="studio-preview-seal" />
      <img className="studio-preview-art" src={bladeArtwork} alt="" />
      <div className="studio-preview-caption"><b>{data.signature || 'MOON-JADE FORGE'}</b><small>LIVE ZANPAKUTŌ DESIGN</small></div>
      <div className="studio-preview-swatch"><span>EDGE / HILT PREVIEW</span>
    <svg viewBox="0 0 520 96" role="img" aria-label="Editable blade preview">
      <rect x={bx} y="62" width={len} height="16" rx={P.scabbard_material === 'leather' ? 5 : 2} fill={sc} opacity={P.scabbard_material === 'metal' ? 1 : 0.88} stroke={P.scabbard_material === 'metal' ? C.ash : C.champagne} strokeOpacity=".42" />
      {P.scabbard_ornament !== 'none' && <rect x={bx + 40} y="60" width="8" height="20" rx="2" fill={P.scabbard_ornament === 'inlay' ? C.jade : C.champagne} />}
      {P.scabbard_ornament === 'tassel' && <path d={`M${bx + 48} 70 Q${bx + 58} 74 ${bx + 54} 88 M${bx + 48} 70 Q${bx + 64} 74 ${bx + 60} 86`} stroke={C.champagne} fill="none" strokeWidth="2" />}
      <rect x="10" y="40" width="60" height="16" rx={P.handle_material === 'bone' ? 7 : 3} fill={hc} stroke={P.handle_material === 'bone' ? C.ash : C.champagne} strokeOpacity=".65" />
      {[0, 1, 2, 3, 4].map((i) => <line key={i} x1={16 + i * 11} x2={24 + i * 11} y1={P.wrap === 'cord' ? 39 : 40} y2={P.wrap === 'cord' ? 57 : 56} stroke={P.wrap === 'silk' ? C.ash : C.champagne} opacity={P.wrap === 'linen' ? 0.55 : 0.35} />)}
      {P.handle_ornament !== 'none' && <circle cx="40" cy="48" r="5" fill={C.champagne} />}
      <g fill={P.guard_material === 'palladium' ? C.mist : C.jade} stroke={C.champagne}>{guard}</g>
      {P.guard_decoration === 'engraved' && <path d={`M${gx + 3} 40 Q${gx + 8} 48 ${gx + 13} 56`} fill="none" stroke={C.obsidian} strokeWidth="1.4" />}
      {P.guard_decoration === 'inlaid' && <circle cx={gx + 8} cy="48" r="3" fill={C.champagne} stroke={C.ash} />}
      {P.guard_decoration === 'pierced' && <><circle cx={gx + 4} cy="43" r="1.5" fill={C.obsidian} /><circle cx={gx + 12} cy="53" r="1.5" fill={C.obsidian} /></>}
      <path d={P.blade_shape === 'wide' ? `M${bx} 36 H${bx + len} L${bx + len + 14} 46 L${bx + len} 56 H${bx}Z` : P.blade_shape === 'tapered' ? `M${bx} 38 L${bx + len + 10} 48 L${bx} 54Z` : `M${bx} 40 H${bx + len} L${bx + len + 12} 46 L${bx + len} 54 H${bx}Z`}
        fill={P.blade_material === 'obsidian' ? C.obsidian : bc} stroke={P.blade_material === 'palladium' ? C.ash : C.champagne} strokeOpacity={P.blade_material === 'palladium' ? '.5' : '.2'} opacity={P.blade_finish === 'dark' ? 0.7 : 1} />
      {P.blade_material === 'folded_steel' && [0, 1, 2].map((i) => <path key={i} d={`M${bx + 14} ${42 + i * 3} Q${bx + len / 2} ${37 + i * 3} ${bx + len - 14} ${42 + i * 3}`} fill="none" stroke={C.ash} strokeOpacity=".33" strokeWidth="1" />)}
      {P.blade_finish === 'polished' && <line x1={bx + 6} x2={bx + len} y1="44" y2="44" stroke={C.ash} opacity="0.5" />}
      {P.blade_finish === 'satin' && [0, 1, 2].map((i) => <line key={i} x1={bx + 16} x2={bx + len - 18} y1={42 + i * 3} y2={42 + i * 3} stroke={C.ash} opacity=".16" />)}
      {P.blade_finish === 'etched' && <path d={`M${bx + 10} 50 Q${bx + len / 2} 42 ${bx + len - 10} 50`} stroke={C.ash} fill="none" opacity="0.5" />}
    </svg>
      </div>
    </div>
  );
};

// ---------- small building blocks ----------
const Picker: React.FC<{ title: string; value: any; options: readonly any[]; onPick: (v: any) => void; swatch?: Palette }> = ({ title, value, options, onPick, swatch }) => (
  <div>
    <div style={label}>{nice(title)}</div>
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
      {options.map((o) => (
        <button key={String(o)} type="button" aria-pressed={value === o} onClick={() => onPick(o)} style={btn(value === o)}>
          {swatch && <span style={{ display: 'inline-block', width: 10, height: 10, background: swatch[o], marginRight: 6, border: `1px solid ${C.ash}` }} />}
          {nice(String(o))}
        </button>
      ))}
    </div>
  </div>
);
type Palette = Record<string, string>;

const blankDraft = (kind: 'skin' | 'blade', cat: Catalog) => kind === 'skin'
  ? { name: 'New outfit', data: { layers: Object.fromEntries(Object.entries(cat.skin_layers).map(([k, v]) => [k, v[0]])), colors: { primary: 'obsidian', secondary: 'gunmetal', trim: 'champagne' } } }
  : { name: 'New blade', data: { parts: { ...Object.fromEntries(Object.entries(cat.blade_parts).map(([k, v]) => [k, v[0]])), blade_length: 3 }, colors: { blade_color: 'palladium', handle_color: 'obsidian', scabbard_color: 'gunmetal' }, description: '', signature: '' } };

interface Draft { id?: string; rev?: number; name: string; data: any }

export const StudioPanel: React.FC<{ fa: boolean; onClose: () => void }> = ({ fa, onClose }) => {
  const [st, setSt] = useState<StudioState | null>(null);
  const [err, setErr] = useState('');
  const [toast, setToast] = useState('');
  const [busy, setBusy] = useState(false);
  const [tab, setTab] = useState<'profile' | 'skin' | 'blade' | 'gallery'>('profile');
  const [skinSection, setSkinSection] = useState<'face' | 'hair' | 'body' | 'palette'>('face');
  const [bladeSection, setBladeSection] = useState<'blade' | 'guard' | 'handle' | 'scabbard'>('blade');
  const [pf, setPf] = useState<Partial<Profile>>({});
  const [draft, setDraft] = useState<Draft | null>(null);
  const [confirm, setConfirm] = useState<{ what: string; run: () => Promise<void> } | null>(null);
  const [gal, setGal] = useState<{ kind: 'skin' | 'blade'; sort: string; q: string; page: number; items: Design[]; more: boolean; loaded: boolean }>({ kind: 'skin', sort: 'latest', q: '', page: 0, items: [], more: false, loaded: false });
  const [reportFor, setReportFor] = useState<{ id: string; reason: string } | null>(null);
  const [imgs, setImgs] = useState<{ avatar: string | null; banner: string | null }>({ avatar: null, banner: null });
  const urls = useRef<string[]>([]);
  const T = (a: string, b: string) => (fa ? b : a);

  const say = (m: string) => { setToast(m); window.setTimeout(() => setToast(''), 3500); };
  const fail = (e: unknown) => say((e as Error).message || 'Error');

  const load = useCallback(async () => {
    try { const s = await studio.state(); setSt(s); setPf({}); setErr(''); return s; }
    catch (e) { setErr((e as Error).message); return null; }
  }, []);
  useEffect(() => { void load(); return () => urls.current.forEach((u) => URL.revokeObjectURL(u)); }, [load]);
  useEffect(() => { // Telegram back button closes the studio
    const b = (window as any).Telegram?.WebApp?.BackButton; if (!b) return;
    b.show(); b.onClick(onClose); return () => { b.offClick(onClose); b.hide(); };
  }, [onClose]);
  const myId = useRef<string>('');
  useEffect(() => { // own image previews (only when saved on the server)
    if (!st) return; const uid = (window as any).Telegram?.WebApp?.initDataUnsafe?.user?.id; if (!uid) return; myId.current = String(uid);
    (['avatar', 'banner'] as const).forEach(async (k) => {
      if (!st.profile[k]) { setImgs((v) => ({ ...v, [k]: null })); return; }
      const u = await studio.assetUrl(String(uid), k); if (u) urls.current.push(u); setImgs((v) => ({ ...v, [k]: u }));
    });
  }, [st?.profile.avatar, st?.profile.banner]); // eslint-disable-line react-hooks/exhaustive-deps

  const act = async (fn: () => Promise<void>, ok?: string) => {
    if (busy) return; setBusy(true);
    try { await fn(); if (ok) say(ok); } catch (e) { fail(e); } finally { setBusy(false); }
  };

  const loadGallery = async (patch: Partial<typeof gal>, append = false) => {
    const g = { ...gal, ...patch }; setGal({ ...g, loaded: false });
    try {
      const r = await studio.gallery(g.kind, g.sort, g.q, g.page);
      setGal({ ...g, items: append ? [...gal.items, ...r.items] : r.items, more: r.more, loaded: true });
    } catch (e) { fail(e); setGal({ ...g, loaded: true }); }
  };
  useEffect(() => { if (tab === 'gallery') void loadGallery({ page: 0 }); }, [tab]); // eslint-disable-line react-hooks/exhaustive-deps

  if (err && !st) return <div style={{ ...box, margin: 16 }}><p style={{ color: C.ash }}>{err}</p><button type="button" style={btn()} onClick={() => void load()}>{T('Retry', 'تلاش دوباره')}</button> <button type="button" style={btn()} onClick={onClose}>{T('Close', 'بستن')}</button></div>;
  if (!st) return <div style={{ color: C.mist, padding: 24 }}>{T('Loading studio…', 'در حال بارگذاری…')}</div>;
  const cat = st.catalog, prof = { ...st.profile, ...pf } as Profile;
  const mine = st.designs.filter((d) => d.kind === tab);
  const kind = tab === 'skin' || tab === 'blade' ? tab : null;

  const saveDraft = () => act(async () => {
    if (!draft || !kind) return;
    const data = kind === 'skin' ? completeSkinData(draft.data, cat) : draft.data;
    const r = draft.id ? await studio.updateDesign(draft.id, { name: draft.name, data, rev: draft.rev }) : await studio.createDesign(kind, draft.name, data);
    await load(); setDraft({ id: r.design.id, rev: r.design.rev, name: r.design.name, data: r.design.data });
  }, T('Saved on the server', 'روی سرور ذخیره شد'));

  const setLayer = (group: 'layers' | 'parts' | 'colors', k: string, v: any) => {
    if (!draft) return;
    const base = kind === 'skin' ? completeSkinData(draft.data, cat) : draft.data;
    setDraft({ ...draft, data: { ...base, [group]: { ...base[group], [k]: v } } });
  };
  const edit = draft ? draft.data : null;
  const cur = draft?.id ? st.designs.find((d) => d.id === draft.id) : undefined;
  const tabBtn = (id: typeof tab, text: string) => <button key={id} className="studio-tab" type="button" aria-pressed={tab === id} style={btn(tab === id)} onClick={() => { setTab(id); setDraft(null); }}>{text}</button>;
  const intro = tab === 'blade'
    ? { art: bladeArtwork, kicker: T('ZANPAKUTŌ / THE FORGE', 'زانپاکتو / فورج تیغه'), title: T('Give your blade a soul.', 'به تیغه‌ات روح بده.'), text: T('Shape the hilt, edge, finish and signature of a blade that is yours.', 'دسته، لبه، پرداخت و امضای تیغه‌ای که مال توست را بساز.') }
    : tab === 'skin'
      ? { art: skinArtwork, kicker: T('WARDROBE / SPIRIT FORM', 'کمد لباس / فرم روحی'), title: T('Wear your legend.', 'افسانه‌ات را به تن کن.'), text: T('Build a signature silhouette in obsidian, celadon and moonstone.', 'سیلوئت اختصاصی‌ات را با ابسیدین، یشم و سنگ ماه بساز.') }
      : tab === 'gallery'
        ? { art: bladeArtwork, kicker: T('THE ARCHIVE / COMMUNITY', 'آرشیو / جامعه'), title: T('Made by soul reapers.', 'ساخته‌ی روح‌برها.'), text: T('Explore, remix and share original designs from the SENKA community.', 'طرح‌های جامعه‌ی سنکا را کشف کن، از نو بساز و به اشتراک بگذار.') }
        : { art: skinArtwork, kicker: T('IDENTITY / CHARACTER RECORD', 'هویت / پرونده‌ی کاراکتر'), title: T('Design your legacy.', 'میراثت را طراحی کن.'), text: T('A profile that feels like a captain’s dossier—not another menu.', 'پروفایلی بساز که شبیه پرونده‌ی یک کاپیتان باشد، نه یک منوی تکراری.') };
  const skinGroups = [
    { id: 'face', label: T('Face', 'چهره'), keys: ['face_shape', 'eye_style', 'mask', 'makeup'] },
    { id: 'hair', label: T('Hair', 'مو'), keys: ['hair'] },
    { id: 'body', label: T('Body & attire', 'بدن و پوشش'), keys: ['body_type', 'outfit', 'upper', 'lower', 'cloak', 'shoulder', 'gloves', 'footwear', 'accessory', 'material', 'fx'] },
    { id: 'palette', label: T('Palette', 'پالت رنگ'), keys: [] },
  ] as const;
  const bladeGroups = [
    { id: 'blade', label: T('Blade', 'تیغه'), keys: ['blade_shape', 'blade_material', 'blade_finish'] },
    { id: 'guard', label: T('Guard', 'محافظ'), keys: ['guard_shape', 'guard_material', 'guard_decoration'] },
    { id: 'handle', label: T('Handle', 'دسته'), keys: ['handle_material', 'wrap', 'handle_ornament'] },
    { id: 'scabbard', label: T('Scabbard', 'غلاف'), keys: ['scabbard_material', 'scabbard_ornament'] },
  ] as const;
  const fieldLabels: Record<string, string> = {
    body_type: T('Body form', 'فرم بدن'), face_shape: T('Face shape', 'فرم چهره'), eye_style: T('Eyes', 'چشم‌ها'), hair: T('Hairstyle', 'مدل مو'), makeup: T('Makeup & marks', 'آرایش و نقش'),
    outfit: T('Outfit style', 'سبک لباس'), upper: T('Upper silhouette', 'فرم بالاتنه'), lower: T('Lower silhouette', 'فرم پایین‌تنه'), cloak: T('Outer layer', 'لایهٔ بیرونی'), mask: T('Face covering', 'پوشش صورت'),
    accessory: T('Adornment', 'زیور'), shoulder: T('Shoulder armor', 'زره شانه'), gloves: T('Gloves', 'دستکش'), footwear: T('Footwear', 'پاپوش'), material: T('Fabric / material', 'پارچه / متریال'), fx: T('Aura', 'هاله'),
    blade_shape: T('Blade silhouette', 'فرم تیغه'), blade_material: T('Blade steel', 'جنس تیغه'), blade_finish: T('Surface finish', 'پرداخت سطح'), guard_shape: T('Guard shape', 'فرم محافظ'), guard_material: T('Guard material', 'جنس محافظ'), guard_decoration: T('Guard engraving', 'نقش محافظ'), handle_material: T('Handle core', 'جنس دسته'), wrap: T('Handle wrap', 'روکش دسته'), handle_ornament: T('Hilt ornament', 'زیور دسته'), scabbard_material: T('Scabbard material', 'جنس غلاف'), scabbard_ornament: T('Scabbard detail', 'جزئیات غلاف'),
  };
  const fieldTitle = (key: string) => fieldLabels[key] || nice(key);

  return (
    <div className="studio-shell" dir={fa ? 'rtl' : 'ltr'}>
      <div className="studio-header">
        <div className="studio-wordmark"><small>SENKA / SOUL FORGE</small><b>{T('Creation Studio', 'استودیوی خلق')}</b></div>
        <button type="button" style={btn()} onClick={onClose}>{T('Close', 'بستن')}</button>
      </div>
      <div className={`studio-intro studio-intro-${tab}`}>
        <img className="studio-intro-art" src={intro.art} alt="" />
        <div className="studio-intro-copy"><small>{intro.kicker}</small><h1>{intro.title}</h1><p>{intro.text}</p></div>
      </div>
      <div className="studio-tabs">
        {tabBtn('profile', T('Profile', 'پروفایل'))}{tabBtn('skin', T('Skin designer', 'طراحی اسکین'))}{tabBtn('blade', T('Zanpakutō forge', 'فورج زانپاکتو'))}{tabBtn('gallery', T('Gallery', 'گالری'))}
      </div>
      {toast && <div role="status" style={{ ...box, borderColor: C.champagne, position: 'sticky', top: 60, zIndex: 25 }}>{toast}</div>}
      <p className="studio-note">{T('Cosmetic only: nothing here changes stats, items or real weapons.', 'فقط ظاهری است: هیچ‌چیز آمار، آیتم یا سلاح واقعی را تغییر نمی‌دهد.')}</p>

      {tab === 'profile' && (
        <div className="studio-card" style={box}>
          <div className="studio-card-title"><b>{T('Your identity card', 'کارت هویت تو')}</b><small>SOUL SOCIETY / 01</small></div>
          <div className="studio-profile-card" style={{ borderColor: hex(cat, prof.frame) }}>
            <img className="profile-backdrop" src={imgs.banner || skinArtwork} alt="" />
            <img className="studio-profile-portrait" src={skinArtwork} alt="" />
            <div className="studio-profile-copy">
              <small>SOUL SOCIETY / CHARACTER DOSSIER</small>
              <h2>{prof.title ? nice(prof.title) : T('Soulbound', 'پیوندخورده با روح')}</h2>
              <p>{prof.bio || T('A legend is more than a name. Write the line they will remember.', 'افسانه فقط یک نام نیست؛ جمله‌ای را بنویس که از تو به یادگار می‌ماند.')}</p>
              <div className="studio-profile-meta"><span>{T('Frame', 'قاب')}: {nice(prof.frame)}</span><span>{T('Visibility', 'نمایش')}: {nice(prof.visibility)}</span></div>
            </div>
            <div className="studio-profile-avatar" style={{ borderColor: hex(cat, prof.frame) }}><img src={imgs.avatar || skinArtwork} alt={T('Profile portrait preview', 'پیش‌نمایش تصویر پروفایل')} /></div>
          </div>
          <div style={label}>{T('Biography', 'بیوگرافی')} ({(prof.bio || '').length}/160)</div>
          <textarea style={{ ...input, minHeight: 70 }} maxLength={160} value={prof.bio} onChange={(e) => setPf({ ...pf, bio: e.target.value })} />
          <Picker title="frame" value={prof.frame} options={cat.frames} swatch={cat.palette} onPick={(v) => setPf({ ...pf, frame: v })} />
          <Picker title="title" value={prof.title} options={cat.titles} onPick={(v) => setPf({ ...pf, title: v })} />
          <Picker title="background" value={prof.background} options={cat.backgrounds} onPick={(v) => setPf({ ...pf, background: v })} />
          <Picker title="visibility" value={prof.visibility} options={['public', 'private']} onPick={(v) => setPf({ ...pf, visibility: v })} />
          {(['avatar', 'banner'] as const).map((k) => (
            <div key={k}><div style={label}>{k} (PNG/JPEG/WebP ≤ 1.5 MB)</div>
              <input type="file" accept="image/png,image/jpeg,image/webp" disabled={busy} onChange={(e) => {
                const f = e.target.files?.[0]; e.target.value = ''; if (!f) return;
                if (f.size > 1_500_000) return say(T('Image is larger than 1.5 MB.', 'تصویر بزرگ‌تر از ۱٫۵ مگابایت است.'));
                void act(async () => { await studio.upload(k, f); await load(); }, T('Image saved', 'تصویر ذخیره شد'));
              }} /></div>
          ))}
          <div style={{ display: 'flex', gap: 8, marginTop: 14 }}>
            <button type="button" style={btn(true)} disabled={busy || !Object.keys(pf).length} onClick={() => void act(async () => { await studio.saveProfile(pf); await load(); }, T('Profile saved', 'پروفایل ذخیره شد'))}>{T('Save', 'ذخیره')}</button>
            <button type="button" style={btn()} disabled={busy} onClick={() => setConfirm({ what: T('Reset your profile customization and uploaded images?', 'سفارشی‌سازی پروفایل و تصاویر آپلودشده بازنشانی شود؟'), run: async () => { await studio.resetProfile(); await load(); } })}>{T('Reset to default', 'بازنشانی')}</button>
          </div>
        </div>
      )}

      {kind && (
        <>
          <div style={box}>
            <b>{T('My designs', 'طرح‌های من')} ({mine.length}/{st.limits.max_per_kind})</b>
            {!mine.length && <p style={{ color: C.mist }}>{T('No saved designs yet. Build one below.', 'هنوز طرحی ندارید. یکی بسازید.')}</p>}
            {mine.map((d) => (
              <div key={d.id} style={{ display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap', padding: '6px 0', borderTop: `1px solid ${C.obsidian}` }}>
                <button type="button" style={btn(draft?.id === d.id)} onClick={() => { const data = JSON.parse(JSON.stringify(d.data)); setDraft({ id: d.id, rev: d.rev, name: d.name, data: kind === 'skin' ? completeSkinData(data, cat) : data }); }}>{d.name}</button>
                {(kind === 'skin' ? prof.equipped_skin : prof.equipped_blade) === d.id && <span style={{ color: C.champagne, fontSize: 12 }}>{T('equipped', 'فعال')}</span>}
                {d.public && <span style={{ color: C.mist, fontSize: 12 }}>{T('shared', 'منتشر شده')} · {d.likes}</span>}
              </div>
            ))}
            <div style={{ marginTop: 8 }}><button type="button" style={btn()} onClick={() => setDraft({ ...blankDraft(kind, cat) })}>{T('+ New design', '+ طرح جدید')}</button></div>
          </div>

          {draft && edit && (
            <div style={box}>
              {kind === 'skin' ? <SkinPreview data={edit} cat={cat} /> : <BladePreview data={edit} cat={cat} />}
              <div style={label}>{T('Name', 'نام')}</div>
              <input style={input} maxLength={24} value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })} />
              {kind === 'skin' && <>
                <div className="studio-creator-tabs" role="tablist" aria-label={T('Character design sections', 'بخش‌های طراحی کاراکتر')}>
                  {skinGroups.map((group) => <button key={group.id} className="studio-creator-tab" type="button" role="tab" aria-selected={skinSection === group.id} style={btn(skinSection === group.id)} onClick={() => setSkinSection(group.id)}>{group.label}</button>)}
                </div>
                <div className="studio-creator-panel">
                  <div className="studio-creator-heading"><b>{skinGroups.find((group) => group.id === skinSection)?.label}</b><small>{T('APPEARANCE / LIVE PREVIEW', 'ظاهر / پیش‌نمایش زنده')}</small></div>
                  {skinSection === 'palette'
                    ? cat.skin_colors.map((k) => <Picker key={k} title={fieldTitle(k)} value={edit.colors[k]} options={Object.keys(cat.palette)} swatch={cat.palette} onPick={(v) => setLayer('colors', k, v)} />)
                    : skinGroups.find((group) => group.id === skinSection)?.keys.filter((k) => cat.skin_layers[k]).map((k) => <Picker key={k} title={fieldTitle(k)} value={edit.layers[k]} options={cat.skin_layers[k]} onPick={(v) => setLayer('layers', k, v)} />)}
                </div>
              </>}
              {kind === 'blade' && <>
                <div className="studio-creator-tabs studio-forge-tabs" role="tablist" aria-label={T('Katana forge sections', 'بخش‌های فورج کاتانا')}>
                  {bladeGroups.map((group) => <button key={group.id} className="studio-creator-tab" type="button" role="tab" aria-selected={bladeSection === group.id} style={btn(bladeSection === group.id)} onClick={() => setBladeSection(group.id)}>{group.label}</button>)}
                </div>
                <div className="studio-creator-panel">
                  <div className="studio-creator-heading"><b>{bladeGroups.find((group) => group.id === bladeSection)?.label}</b><small>{T('ZANPAKUTŌ / MASTERWORK', 'زانپاکتو / اثر دست‌ساز')}</small></div>
                  {bladeSection === 'blade' && <><div style={label}>{T('Blade length', 'طول تیغه')} · {edit.parts.blade_length}</div><input aria-label={T('Blade length', 'طول تیغه')} type="range" min={cat.blade_length[0]} max={cat.blade_length[1]} value={edit.parts.blade_length} onChange={(e) => setLayer('parts', 'blade_length', Number(e.target.value))} style={{ width: '100%' }} /></>}
                  {bladeGroups.find((group) => group.id === bladeSection)?.keys.filter((k) => cat.blade_parts[k]).map((k) => <Picker key={k} title={fieldTitle(k)} value={edit.parts[k]} options={cat.blade_parts[k]} onPick={(v) => setLayer('parts', k, v)} />)}
                  {(bladeSection === 'blade' ? ['blade_color'] : bladeSection === 'handle' ? ['handle_color'] : bladeSection === 'scabbard' ? ['scabbard_color'] : []).map((k) => <Picker key={k} title={fieldTitle(k)} value={edit.colors[k]} options={Object.keys(cat.palette)} swatch={cat.palette} onPick={(v) => setLayer('colors', k, v)} />)}
                </div>
                <div className="studio-creator-panel studio-inscription-panel">
                  <div className="studio-creator-heading"><b>{T('Inscription', 'کتیبه و امضا')}</b><small>{T('GIVE THE BLADE A NAME', 'به تیغه نام بده')}</small></div>
                  <div style={label}>{T('Description', 'توضیح')}</div><input style={input} maxLength={140} value={edit.description} onChange={(e) => setDraft({ ...draft, data: { ...edit, description: e.target.value } })} />
                  <div style={label}>{T('Signature', 'امضا')}</div><input style={input} maxLength={24} value={edit.signature} onChange={(e) => setDraft({ ...draft, data: { ...edit, signature: e.target.value } })} />
                </div>
              </>}
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 14 }}>
                <button type="button" style={btn(true)} disabled={busy} onClick={() => void saveDraft()}>{draft.id ? T('Save changes', 'ذخیره تغییرات') : T('Save new design', 'ذخیره طرح جدید')}</button>
                {cur && <>
                  <button type="button" style={btn()} disabled={busy} onClick={() => void act(async () => { const r = await studio.duplicate(cur.id); await load(); setDraft({ id: r.design.id, rev: r.design.rev, name: r.design.name, data: r.design.data }); }, T('Duplicated', 'کپی شد'))}>{T('Duplicate', 'کپی')}</button>
                  {(kind === 'skin' ? prof.equipped_skin : prof.equipped_blade) === cur.id
                    ? <button type="button" style={btn()} disabled={busy} onClick={() => void act(async () => { await studio.unequip(kind); await load(); }, T('Unequipped', 'برداشته شد'))}>{T('Unequip', 'برداشتن')}</button>
                    : <button type="button" style={btn()} disabled={busy} onClick={() => void act(async () => { await studio.equip(cur.id); await load(); }, T('Equipped', 'فعال شد'))}>{T('Equip', 'فعال‌سازی')}</button>}
                  <button type="button" style={btn()} disabled={busy} onClick={() => void act(async () => { await studio.publish(cur.id, !cur.public); await load(); }, cur.public ? T('Removed from gallery', 'از گالری برداشته شد') : T('Shared to gallery', 'در گالری منتشر شد'))}>{cur.public ? T('Unshare', 'لغو انتشار') : T('Share', 'انتشار')}</button>
                  <button type="button" style={btn()} disabled={busy} onClick={() => setConfirm({ what: T(`Delete "${cur.name}"?`, `«${cur.name}» حذف شود؟`), run: async () => { await studio.remove(cur.id); setDraft(null); await load(); } })}>{T('Delete', 'حذف')}</button>
                </>}
              </div>
              {cur && cur.history.length > 0 && <>
                <div style={label}>{T('Version history', 'تاریخچه نسخه‌ها')}</div>
                {cur.history.slice().reverse().map((h) => (
                  <button key={h.rev} type="button" style={{ ...btn(), marginInlineEnd: 6, marginBottom: 6 }} disabled={busy}
                    onClick={() => void act(async () => { const r = await studio.restore(cur.id, h.rev); await load(); setDraft({ id: r.design.id, rev: r.design.rev, name: r.design.name, data: r.design.data }); }, T('Version restored', 'نسخه بازگردانی شد'))}>
                    v{h.rev} · {h.name}
                  </button>))}
              </>}
            </div>
          )}
        </>
      )}

      {tab === 'gallery' && (
        <div style={box}>
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            {(['skin', 'blade'] as const).map((k) => <button key={k} type="button" style={btn(gal.kind === k)} onClick={() => void loadGallery({ kind: k, page: 0 })}>{k === 'skin' ? T('Outfits', 'اسکین‌ها') : T('Blades', 'زانپاکتوها')}</button>)}
            {(['latest', 'popular'] as const).map((s) => <button key={s} type="button" style={btn(gal.sort === s)} onClick={() => void loadGallery({ sort: s, page: 0 })}>{s === 'latest' ? T('Latest', 'جدیدترین') : T('Popular', 'محبوب‌ترین')}</button>)}
          </div>
          <input style={{ ...input, marginTop: 8 }} placeholder={T('Search by name', 'جستجو')} maxLength={24} value={gal.q}
            onChange={(e) => setGal({ ...gal, q: e.target.value })} onKeyDown={(e) => { if (e.key === 'Enter') void loadGallery({ page: 0 }); }} />
          {!gal.loaded && <p style={{ color: C.mist }}>{T('Loading…', 'در حال بارگذاری…')}</p>}
          {gal.loaded && !gal.items.length && <p style={{ color: C.mist }}>{T('Nothing shared yet.', 'هنوز چیزی منتشر نشده.')}</p>}
          {gal.items.map((d) => (
            <div key={d.id} style={{ ...box, background: C.obsidian }}>
              <div style={{ maxWidth: 240 }}>{d.kind === 'skin' ? <SkinPreview data={d.data} cat={cat} /> : <BladePreview data={d.data} cat={cat} />}</div>
              <b>{d.name}</b> <span style={{ color: C.mist, fontSize: 12 }}>{T('by', 'از')} {d.creator || '—'} · {d.likes}</span>
              {d.kind === 'blade' && d.data.description && <p style={{ color: C.mist, fontSize: 13 }}>{d.data.description}</p>}
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                <button type="button" style={btn(d.favorited)} disabled={busy} onClick={() => void act(async () => { const r = await studio.favorite(d.id, !d.favorited); setGal((g) => ({ ...g, items: g.items.map((x) => x.id === d.id ? { ...x, favorited: r.favorited, likes: Math.max(0, x.likes + (r.favorited === x.favorited ? 0 : r.favorited ? 1 : -1)) } : x) })); })}>{d.favorited ? T('Favorited', 'مورد علاقه') : T('Favorite', 'علاقه‌مندی')}</button>
                <button type="button" style={btn()} onClick={() => { const data = JSON.parse(JSON.stringify(d.data)); setTab(d.kind); setDraft({ name: `${d.name} remix`.slice(0, 24), data: d.kind === 'skin' ? completeSkinData(data, cat) : data }); }}>{T('Use as base', 'استفاده به عنوان پایه')}</button>
                {!d.mine && <button type="button" style={btn()} onClick={() => setReportFor({ id: d.id, reason: '' })}>{T('Report', 'گزارش')}</button>}
              </div>
            </div>))}
          {gal.more && <button type="button" style={btn()} onClick={() => void loadGallery({ page: gal.page + 1 }, true)}>{T('Load more', 'بیشتر')}</button>}
        </div>
      )}

      {(confirm || reportFor) && (
        <div role="dialog" aria-modal="true" style={{ position: 'fixed', inset: 0, background: 'rgba(23,26,32,0.9)', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 20, zIndex: 60 }}>
          <div style={{ ...box, maxWidth: 360, width: '100%' }}>
            {confirm && <p>{confirm.what}</p>}
            {reportFor && <><p>{T('Why are you reporting this design?', 'دلیل گزارش چیست؟')}</p><input style={input} maxLength={140} value={reportFor.reason} onChange={(e) => setReportFor({ ...reportFor, reason: e.target.value })} /></>}
            <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
              <button type="button" style={btn(true)} disabled={busy} onClick={() => {
                if (confirm) { const c = confirm; setConfirm(null); void act(c.run, T('Done', 'انجام شد')); }
                else if (reportFor) { const r = reportFor; setReportFor(null); void act(async () => { await studio.report(r.id, r.reason); }, T('Report sent', 'گزارش ارسال شد')); }
              }}>{T('Confirm', 'تایید')}</button>
              <button type="button" style={btn()} onClick={() => { setConfirm(null); setReportFor(null); }}>{T('Cancel', 'انصراف')}</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
