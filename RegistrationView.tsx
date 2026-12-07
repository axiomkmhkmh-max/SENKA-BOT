import React, { useState } from 'react';
import { Swords } from 'lucide-react';
import type { Lang, RaceKey } from './data.js';
import type { CopyDict } from './i18n.js';
import type { ClientState } from './types.js';
import { SectionArtwork } from './SectionArtwork.js';

interface RegistrationViewProps {
  state: ClientState;
  lang: Lang;
  copy: CopyDict;
  busy: boolean;
  onRegister: (payload: { name: string; race: RaceKey; gender: 'male' | 'female' | 'unspec' }) => Promise<void>;
}

export const RegistrationView: React.FC<RegistrationViewProps> = ({
  state,
  lang,
  copy,
  busy,
  onRegister,
}) => {
  const [name, setName] = useState('');
  const [race, setRace] = useState<RaceKey>('shinigami');
  const [gender, setGender] = useState<'male' | 'female' | 'unspec'>('unspec');

  const races = state.catalog.races.filter((r) => !r.locked);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    await onRegister({ name, race, gender });
  };

  return (
    <div className="mx-auto max-w-3xl px-3 py-6 sm:px-6">
      <div className="overflow-hidden rounded-2xl border border-[#252b37] bg-[#0f1218] shadow-2xl">
        <SectionArtwork section="dashboard" className="h-44 sm:h-52">
          <div className="flex h-full flex-col justify-end p-5">
            <p className="text-xs font-semibold uppercase tracking-widest text-[#c82832]">
              {copy.brandTitle}
            </p>
            <h1 className="mt-1 font-display text-2xl font-bold text-[#eceae4] sm:text-3xl">
              {copy.auth.registerTitle}
            </h1>
            <p className="mt-1 text-xs text-[#a8b0bd] sm:text-sm">{copy.auth.registerSubtitle}</p>
          </div>
        </SectionArtwork>

        <form onSubmit={submit} className="space-y-5 p-5 sm:p-6">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-[#a8b0bd]">
              {copy.auth.charNameLabel}
            </label>
            <input
              type="text"
              required
              minLength={3}
              maxLength={20}
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={copy.auth.charNamePlaceholder}
              className="w-full min-h-[46px] rounded-xl border border-[#252b37] bg-[#08090c] px-3.5 text-sm text-[#eceae4] placeholder:text-[#687080] focus:border-[#c82832] focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-2 block text-xs font-medium text-[#a8b0bd]">
              {copy.auth.raceLabel}
            </label>
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              {races.map((r) => {
                const selected = race === r.key;
                return (
                  <button
                    key={r.key}
                    type="button"
                    onClick={() => setRace(r.key)}
                    className={`rounded-xl border p-3 text-start transition-colors ${
                      selected
                        ? 'border-[#c82832] bg-[#9e1c24]/15'
                        : 'border-[#252b37] bg-[#161a23] hover:border-[#a8b0bd]/40'
                    }`}
                  >
                    <div className="text-sm font-semibold text-[#eceae4]">
                      {lang === 'fa' ? r.name_fa : r.name_en}
                    </div>
                    <div className="mt-1 text-xs text-[#a8b0bd]">
                      {lang === 'fa' ? r.desc_fa : r.desc_en}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <label className="mb-2 block text-xs font-medium text-[#a8b0bd]">
              {copy.auth.genderLabel}
            </label>
            <div className="grid grid-cols-3 gap-2">
              {(['male', 'female', 'unspec'] as const).map((g) => (
                <button
                  key={g}
                  type="button"
                  onClick={() => setGender(g)}
                  className={`min-h-[44px] rounded-xl border text-xs font-medium transition-colors ${
                    gender === g
                      ? 'border-[#c82832] bg-[#9e1c24]/20 text-[#eceae4]'
                      : 'border-[#252b37] bg-[#161a23] text-[#a8b0bd]'
                  }`}
                >
                  {copy.auth[g]}
                </button>
              ))}
            </div>
          </div>

          <button
            type="submit"
            disabled={busy}
            className="flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-[#9e1c24] px-4 text-sm font-semibold text-[#eceae4] transition-colors hover:bg-[#c82832] disabled:opacity-50"
          >
            <Swords className="h-4 w-4" />
            <span>{copy.auth.beginJourney}</span>
          </button>
        </form>
      </div>
    </div>
  );
};
