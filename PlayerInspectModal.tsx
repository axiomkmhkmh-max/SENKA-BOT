import React, { useEffect, useState } from 'react';
import { Swords, X } from 'lucide-react';
import type { Lang } from './data.js';
import type { CopyDict } from './i18n.js';
import { fmtNum } from './i18n.js';
import { inspectPlayer } from './api.js';
import type { InspectedProfile } from './types.js';
import { ProfileAvatar } from './SectionArtwork.js';

export const PlayerInspectModal: React.FC<{
  targetUserId: string | null;
  viewerUserId: string;
  lang: Lang;
  copy: CopyDict;
  onClose: () => void;
  onDuel: (targetUserId: string) => Promise<void>;
}> = ({ targetUserId, viewerUserId, lang, copy, onClose, onDuel }) => {
  const [profile, setProfile] = useState<InspectedProfile | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!targetUserId) {
      setProfile(null);
      return;
    }
    let active = true;
    setLoading(true);
    inspectPlayer(targetUserId)
      .then((res) => {
        if (active) setProfile(res);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [targetUserId]);

  if (!targetUserId) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-xs"
      onClick={onClose}
    >
      <div
        className="w-full max-w-lg rounded-2xl border border-[#252b37] bg-[#0f1218] p-5 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-4 flex items-center justify-between border-b border-[#252b37] pb-3">
          <h2 className="font-display text-base font-bold text-[#eceae4]">{copy.inspect.title}</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label={copy.inspect.close}
            className="flex h-9 w-9 items-center justify-center rounded-lg text-[#a8b0bd] hover:bg-[#161a23]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {loading || !profile ? (
          <div className="h-40 animate-pulse rounded-xl bg-[#161a23]" />
        ) : (
          <div className="space-y-4">
            <div className="flex items-center gap-3.5">
              <ProfileAvatar name={profile.name} race={profile.raceName} frame={profile.activeFrame} size="lg" />
              <div>
                <h3 className="font-display text-xl font-bold text-[#eceae4]">{profile.name}</h3>
                <p className="text-xs text-[#a8b0bd]">
                  {profile.raceName} · {profile.title} · Lv.{fmtNum(profile.level, lang)}
                </p>
                <p className="text-xs text-[#a8b0bd]">
                  {profile.guild ? `[${profile.guild.tag}] ${profile.guild.name}` : copy.dashboard.noGuild}
                </p>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-2.5">
              <div className="rounded-xl border border-[#252b37] bg-[#161a23] p-3">
                <div className="text-[11px] text-[#a8b0bd]">{copy.dashboard.combatPower}</div>
                <div className="font-mono-num text-sm font-bold text-[#eceae4]">{fmtNum(profile.power, lang)}</div>
              </div>
              <div className="rounded-xl border border-[#252b37] bg-[#161a23] p-3">
                <div className="text-[11px] text-[#a8b0bd]">{copy.dashboard.pvpRating}</div>
                <div className="font-mono-num text-sm font-bold text-[#eceae4]">{fmtNum(profile.rating, lang)}</div>
              </div>
              <div className="rounded-xl border border-[#252b37] bg-[#161a23] p-3">
                <div className="text-[11px] text-[#a8b0bd]">Tower</div>
                <div className="font-mono-num text-sm font-bold text-[#eceae4]">
                  F{fmtNum(profile.towerBestFloor, lang)}
                </div>
              </div>
            </div>

            <div className="rounded-xl border border-[#252b37] bg-[#08090c] p-3 text-xs text-[#a8b0bd]">
              <div>
                Zanpakutō: <strong className="text-[#eceae4]">{profile.zanpakutoName}</strong> (Bond{' '}
                {fmtNum(profile.bond, lang)})
              </div>
              <div className="mt-1">
                Weapon: <strong className="text-[#eceae4]">{lang === 'fa' ? profile.weapon.name_fa : profile.weapon.name_en}</strong> (+
                {fmtNum(profile.weapon.plus, lang)})
              </div>
            </div>

            {profile.userId !== viewerUserId && (
              <button
                type="button"
                onClick={async () => {
                  await onDuel(profile.userId);
                  onClose();
                }}
                className="flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl bg-[#9e1c24] text-xs font-semibold text-[#eceae4] hover:bg-[#c82832]"
              >
                <Swords className="h-4 w-4" />
                <span>{copy.inspect.challengeDuel}</span>
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
