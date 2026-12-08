import React, { useMemo, useState } from 'react';
import { Camera, Check, ChevronRight, Crown, Palette, Save, Shield, Sword, UserRound } from 'lucide-react';
import type { Lang } from './data.js';
import type { ClientState } from './types.js';

type StudioDraft = {
  displayName: string;
  bio: string;
  avatarUrl: string;
  frame: string;
  skin: string;
  blade: string;
  guard: string;
  wrap: string;
};

const PALETTES = [
  { id: 'palladium', name: 'Palladium', hex: '#B9C1BD' },
  { id: 'moss', name: 'Moss Jade', hex: '#7C8978' },
  { id: 'champagne', name: 'Antique Champagne', hex: '#B9A987' },
  { id: 'slate', name: 'Blue Slate', hex: '#727F88' },
  { id: 'ivory', name: 'Ash Ivory', hex: '#D5D1C4' },
  { id: 'graphite', name: 'Graphite', hex: '#555D60' },
];
const FRAMES = ['Obsidian', 'Palladium', 'Moss Jade', 'Champagne'];
const GUARDS = ['Crescent', 'Six-point', 'Hollow ring', 'Minimal'];
const WRAPS = ['Black silk', 'Ash linen', 'Ivory braid', 'Moss cord'];

interface Props {
  state: ClientState;
  lang: Lang;
  busy: boolean;
  onSave: (draft: StudioDraft) => Promise<void>;
}

export const StudioView: React.FC<Props> = ({ state, lang, busy, onSave }) => {
  const ch = state.character!;
  const fa = lang === 'fa';
  const [section, setSection] = useState<'profile' | 'skin' | 'blade'>('profile');
  const [draft, setDraft] = useState<StudioDraft>({
    displayName: ch.name,
    bio: ch.studioBio || '',
    avatarUrl: ch.studioAvatar || '',
    frame: ch.studioFrame || 'Obsidian',
    skin: ch.studioSkin || 'palladium',
    blade: ch.studioBlade || 'palladium',
    guard: ch.studioGuard || 'Crescent',
    wrap: ch.studioWrap || 'Black silk',
  });
  const accent = useMemo(() => PALETTES.find((p) => p.id === draft.skin)?.hex || '#B9C1BD', [draft.skin]);
  const set = <K extends keyof StudioDraft>(key: K, value: StudioDraft[K]) => setDraft((v) => ({ ...v, [key]: value }));
  const tabs = [
    { id: 'profile' as const, label: fa ? 'پروفایل' : 'Profile', icon: UserRound },
    { id: 'skin' as const, label: fa ? 'طراحی اسکین' : 'Skin design', icon: Palette },
    { id: 'blade' as const, label: fa ? 'طراحی کاتانا' : 'Katana forge', icon: Sword },
  ];
  const inputClass = 'w-full rounded-xl border border-[#39433D] bg-[#101512] px-3 py-3 text-sm text-[#E7E8DF] outline-none focus:border-[#87917D]';
  const labelClass = 'mb-2 block text-[11px] font-semibold tracking-wide text-[#B9C0B7]';

  return (
    <div className="mx-auto max-w-5xl space-y-5 pb-5">
      <div className="relative overflow-hidden rounded-2xl border border-[#39433D] bg-[radial-gradient(circle_at_80%_10%,#59645155,transparent_38%),linear-gradient(135deg,#171C19,#090c0a)] p-5 sm:p-7">
        <div className="absolute -right-10 -top-14 h-52 w-52 rounded-full border border-[#B9C1BD]/10" />
        <div className="relative flex flex-wrap items-end justify-between gap-4">
          <div>
            <div className="text-[10px] uppercase tracking-[0.32em] text-[#87917D]">SENKA / CREATION LAB</div>
            <h1 className="mt-2 font-display text-2xl text-[#E7E8DF]">{fa ? 'کارگاه شخصی‌سازی' : 'Personalization Studio'}</h1>
            <p className="mt-2 max-w-xl text-xs leading-6 text-[#B9C0B7]">{fa ? 'هویت، ظاهر و زانپاکوتوی خودت را بساز؛ طرح‌ها را ذخیره کن و هر زمان تغییر بده.' : 'Shape your identity, appearance and Zanpakutō. Save your build and refine it whenever you want.'}</p>
          </div>
          <div className="rounded-xl border border-[#87917D]/40 bg-black/30 px-4 py-2 text-right">
            <div className="text-[10px] text-[#87917D]">{fa ? 'سازنده' : 'CREATOR'}</div>
            <div className="mt-1 text-sm font-semibold text-[#E7E8DF]">{ch.name}</div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-2 rounded-xl border border-[#252D28] bg-[#111612] p-1.5">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          return <button key={tab.id} onClick={() => setSection(tab.id)} className={`flex min-h-12 items-center justify-center gap-2 rounded-lg px-2 text-xs transition ${section === tab.id ? 'bg-[#39463B] text-[#F0F0E8]' : 'text-[#9DA79B] hover:bg-[#202820]'}`}><Icon className="h-4 w-4"/><span>{tab.label}</span></button>;
        })}
      </div>

      <div className="grid gap-4 lg:grid-cols-[0.9fr_1.1fr]">
        <section className="overflow-hidden rounded-2xl border border-[#39433D] bg-[#111612]">
          <div className="relative flex min-h-[310px] items-center justify-center overflow-hidden bg-[radial-gradient(circle_at_50%_35%,#7B897733,transparent_48%),linear-gradient(160deg,#222923,#080b09)] p-6">
            <div className="absolute inset-4 rounded-[42%] border border-[#B9C1BD]/15" />
            <div className="absolute inset-8 rounded-[42%] border border-[#B9A987]/10" />
            {section === 'blade' ? (
              <div className="relative flex h-64 w-full items-center justify-center">
                <div className="absolute h-2 w-[78%] rotate-[-28deg] rounded-full shadow-[0_0_22px_#b9c1bd55]" style={{ background: `linear-gradient(90deg,#303735,${PALETTES.find(p=>p.id===draft.blade)?.hex || '#B9C1BD'},#E7E8DF,#303735)` }} />
                <div className="absolute h-3 w-16 rotate-[-28deg] translate-x-[-25px] rounded-sm border border-[#B9A987] bg-[#252B26]" />
                <div className="absolute h-2 w-14 rotate-[-28deg] translate-x-[-90px] rounded-full" style={{ background: draft.wrap === 'Moss cord' ? '#7C8978' : draft.wrap === 'Ivory braid' ? '#D5D1C4' : '#303735' }} />
                <div className="absolute bottom-3 text-[10px] tracking-[0.25em] text-[#B9C0B7]">ZANPAKUTŌ / CONCEPT PREVIEW</div>
              </div>
            ) : (
              <div className="relative flex flex-col items-center">
                <div className="relative flex h-28 w-28 items-center justify-center overflow-hidden rounded-full border-2 bg-[#202720] shadow-2xl" style={{ borderColor: accent }}>
                  {draft.avatarUrl ? <img src={draft.avatarUrl} alt="Avatar preview" className="h-full w-full object-cover" onError={(e) => { e.currentTarget.style.display = 'none'; }} /> : <UserRound className="h-14 w-14 text-[#AEB6AC]"/>}
                </div>
                <div className="mt-4 text-lg font-semibold text-[#E7E8DF]">{draft.displayName || ch.name}</div>
                <div className="mt-1 text-[10px] tracking-[0.2em] text-[#87917D]">{draft.frame.toUpperCase()} / LV. {ch.level}</div>
                <div className="mt-4 max-w-[220px] text-center text-xs text-[#B9C0B7]">{draft.bio || (fa ? 'شرح کوتاه بازیکن...' : 'A short player bio...')}</div>
              </div>
            )}
          </div>
          <div className="flex items-center justify-between border-t border-[#303A32] px-4 py-3 text-[11px] text-[#AAB3A8]"><span>{fa ? 'پیش‌نمایش زنده' : 'LIVE PREVIEW'}</span><span className="flex items-center gap-1"><span className="h-1.5 w-1.5 rounded-full bg-[#87917D]"/>{fa ? 'در حال ویرایش' : 'EDITING'}</span></div>
        </section>

        <section className="space-y-4 rounded-2xl border border-[#39433D] bg-[#111612] p-4 sm:p-5">
          {section === 'profile' && <>
            <div className="flex items-center gap-2"><UserRound className="h-4 w-4 text-[#87917D]"/><h2 className="font-display text-base text-[#E7E8DF]">{fa ? 'هویت بازیکن' : 'Player identity'}</h2></div>
            <div><label className={labelClass}>{fa ? 'نام نمایشی' : 'DISPLAY NAME'}</label><input className={inputClass} maxLength={20} value={draft.displayName} onChange={(e) => set('displayName', e.target.value)} /></div>
            <div><label className={labelClass}>{fa ? 'آدرس تصویر آواتار' : 'AVATAR IMAGE URL'}</label><div className="relative"><Camera className="absolute left-3 top-3.5 h-4 w-4 text-[#87917D]"/><input className={`${inputClass} pl-10`} placeholder="https://..." value={draft.avatarUrl} onChange={(e) => set('avatarUrl', e.target.value)} /></div><p className="mt-1 text-[10px] text-[#7F8A80]">{fa ? 'فعلاً لینک تصویر؛ آپلود مستقیم در مرحله بعد اضافه می‌شود.' : 'Image URL for now; direct upload is planned for the next pass.'}</p></div>
            <div><label className={labelClass}>{fa ? 'بیوگرافی کوتاه' : 'SHORT BIO'}</label><textarea className={`${inputClass} min-h-24 resize-y`} maxLength={120} value={draft.bio} onChange={(e) => set('bio', e.target.value)} placeholder={fa ? 'یک جمله برای معرفی خودت...' : 'A line that represents you...'} /></div>
            <div><label className={labelClass}>{fa ? 'قاب پروفایل' : 'PROFILE FRAME'}</label><div className="grid grid-cols-2 gap-2">{FRAMES.map((f) => <button key={f} onClick={() => set('frame', f)} className={`rounded-lg border px-3 py-3 text-xs ${draft.frame === f ? 'border-[#87917D] bg-[#39463B]/40 text-[#E7E8DF]' : 'border-[#303A32] text-[#AAB3A8]'}`}>{f}</button>)}</div></div>
          </>}
          {section === 'skin' && <>
            <div className="flex items-center gap-2"><Palette className="h-4 w-4 text-[#87917D]"/><h2 className="font-display text-base text-[#E7E8DF]">{fa ? 'طراح ظاهر' : 'Skin designer'}</h2></div>
            <p className="text-xs leading-6 text-[#AAB3A8]">{fa ? 'پالت‌های اختصاصی و غیرنئونی برای ساخت تم ظاهری کاراکتر.' : 'Curated, non-neon palettes for your character appearance.'}</p>
            <div className="grid grid-cols-2 gap-2">{PALETTES.map((p) => <button key={p.id} onClick={() => set('skin', p.id)} className={`flex items-center gap-3 rounded-xl border p-3 text-left ${draft.skin === p.id ? 'border-[#87917D] bg-[#202820]' : 'border-[#303A32] bg-[#0D120F]'}`}><span className="h-8 w-8 rounded-lg border border-white/15" style={{ background: p.hex }}/><span className="text-xs text-[#D5D9D0]">{p.name}</span>{draft.skin === p.id && <Check className="ml-auto h-4 w-4 text-[#AEB9A5]"/>}</button>)}</div>
            <div className="rounded-xl border border-[#303A32] bg-[#0D120F] p-3"><div className="mb-2 text-[10px] tracking-widest text-[#87917D]">STYLE PRESET</div><div className="h-3 rounded-full" style={{ background: `linear-gradient(90deg,#101311,${accent},#D5D1C4)` }}/><p className="mt-2 text-[10px] text-[#AAB3A8]">{fa ? 'این انتخاب در نسخه بعد به اجزای لباس و لایه‌های اسکین متصل می‌شود.' : 'This palette will drive outfit layers and material slots in the next pass.'}</p></div>
          </>}
          {section === 'blade' && <>
            <div className="flex items-center gap-2"><Sword className="h-4 w-4 text-[#87917D]"/><h2 className="font-display text-base text-[#E7E8DF]">{fa ? 'کارگاه ساخت زانپاکوتو' : 'Zanpakutō forge'}</h2></div>
            <div><label className={labelClass}>{fa ? 'جنس و رنگ تیغه' : 'BLADE FINISH'}</label><div className="grid grid-cols-3 gap-2">{PALETTES.map((p) => <button key={p.id} onClick={() => set('blade', p.id)} className={`rounded-lg border p-2 ${draft.blade === p.id ? 'border-[#87917D]' : 'border-[#303A32]'}`}><span className="mx-auto block h-7 w-7 rounded-full border border-white/15" style={{ background: p.hex }}/><span className="mt-1 block truncate text-[9px] text-[#AAB3A8]">{p.name}</span></button>)}</div></div>
            <div><label className={labelClass}>{fa ? 'فرم محافظ' : 'GUARD SHAPE'}</label><select className={inputClass} value={draft.guard} onChange={(e) => set('guard', e.target.value)}>{GUARDS.map((x) => <option key={x}>{x}</option>)}</select></div>
            <div><label className={labelClass}>{fa ? 'جنس دسته' : 'HANDLE WRAP'}</label><select className={inputClass} value={draft.wrap} onChange={(e) => set('wrap', e.target.value)}>{WRAPS.map((x) => <option key={x}>{x}</option>)}</select></div>
            <div className="rounded-xl border border-[#303A32] bg-[#0D120F] p-3 text-[10px] leading-5 text-[#AAB3A8]">{fa ? 'این نسخه، پیش‌نمایش مفهومی قطعات را ذخیره می‌کند؛ هنوز روی قدرت یا آمار سلاح تأثیری ندارد.' : 'This version saves cosmetic component choices only; it does not change weapon stats or combat balance.'}</div>
          </>}
          <button disabled={busy || draft.displayName.trim().length < 3} onClick={() => onSave(draft)} className="flex min-h-12 w-full items-center justify-center gap-2 rounded-xl border border-[#87917D]/70 bg-[#39463B] px-4 text-sm font-semibold text-[#F0F0E8] transition hover:bg-[#4A594A] disabled:cursor-not-allowed disabled:opacity-50"><Save className="h-4 w-4"/>{busy ? (fa ? 'در حال ذخیره...' : 'Saving...') : (fa ? 'ذخیره طراحی' : 'Save design')}<ChevronRight className="h-4 w-4"/></button>
          <div className="flex items-center gap-2 text-[10px] text-[#778277]"><Shield className="h-3.5 w-3.5"/>{fa ? 'ذخیره روی پروفایل بازیکن' : 'Saved to your player profile'}</div>
        </section>
      </div>
    </div>
  );
};
