import React, { useState } from 'react';
import { ASSET_MANIFEST, AssetSectionKey } from './manifest.js';

interface SectionArtworkProps {
  section: AssetSectionKey;
  className?: string;
  overlayClassName?: string;
  children?: React.ReactNode;
}

function SigilSvg({ sigil, color }: { sigil: string; color: string }) {
  return (
    <svg viewBox="0 0 64 64" className="w-12 h-12 opacity-40" fill="none" aria-hidden="true">
      {sigil === 'katana' && (
        <>
          <path d="M12 52L48 12M42 18L50 10" stroke={color} strokeWidth="2.2" strokeLinecap="round" />
          <path d="M18 42L24 48" stroke="#eceae4" strokeWidth="2.5" strokeLinecap="round" />
        </>
      )}
      {sigil === 'crescent' && (
        <path
          d="M38 14C26 16 18 27 21 39C24 49 35 54 45 50C35 49 29 41 29 31C29 22 33 17 38 14Z"
          stroke={color}
          strokeWidth="2"
          fill="none"
        />
      )}
      {sigil === 'gate' && (
        <>
          <path d="M14 22H50M18 30H46M22 22V50M42 22V50" stroke={color} strokeWidth="2" strokeLinecap="round" />
        </>
      )}
      {sigil === 'flame' && (
        <path
          d="M32 10C38 22 46 28 46 38C46 46 40 52 32 52C24 52 18 46 18 38C18 30 25 24 28 17C30 22 32 16 32 10Z"
          stroke={color}
          strokeWidth="2"
        />
      )}
      {sigil === 'shrine' && (
        <>
          <path d="M12 50H52M18 50V26H46V50M14 26L32 14L50 26" stroke={color} strokeWidth="2" />
        </>
      )}
      {(sigil === 'crest' || sigil === 'seal' || sigil === 'eye') && (
        <>
          <circle cx="32" cy="32" r="18" stroke={color} strokeWidth="1.8" />
          <polygon points="32,16 46,42 18,42" stroke="#eceae4" strokeWidth="1.5" opacity="0.65" />
        </>
      )}
    </svg>
  );
}

export const SectionArtwork: React.FC<SectionArtworkProps> = ({
  section,
  className = '',
  overlayClassName = 'bg-gradient-to-t from-[#08090c] via-[#08090c]/65 to-[#08090c]/20',
  children,
}) => {
  const spec = ASSET_MANIFEST[section];
  const [imgFailed, setImgFailed] = useState(false);

  return (
    <div className={`relative overflow-hidden bg-[#0f1218] ${className}`}>
      {spec.image && !imgFailed ? (
        <img
          src={spec.image}
          alt={spec.promptSpec}
          referrerPolicy="no-referrer"
          onError={() => setImgFailed(true)}
          className="absolute inset-0 h-full w-full object-cover"
          style={{ objectPosition: spec.imagePosition || "center" }}
          loading="lazy"
          decoding="async"
        />
      ) : (
        <div
          className="absolute inset-0 flex items-center justify-center"
          style={{
            background: `radial-gradient(circle at 75% 25%, ${spec.accentHex}22 0%, #0f1218 58%, #08090c 100%)`,
          }}
        >
          <SigilSvg sigil={spec.sigil} color={spec.accentHex} />
        </div>
      )}
      <div className={`absolute inset-0 ${overlayClassName}`} />
      <div className="relative z-10 h-full w-full">{children}</div>
    </div>
  );
};

const FRAME_STYLES: Record<string, string> = {
  default: 'border-[#2b3240]',
  steel: 'border-[#6f7889] ring-1 ring-[#6f7889]/40',
  silver: 'border-[#a8b0bd] ring-1 ring-[#eceae4]/30',
  moss_jade: 'border-[#4D594D] ring-1 ring-[#87917D]/60',
  obsidian: 'border-[#eceae4]/50 ring-2 ring-[#1c212c]',
  jade_champagne: 'border-[#87917D] ring-2 ring-[#d4b078]/60',
  palladium_crown: 'border-[#eceae4] ring-2 ring-[#4D594D]/70',
};

export const ProfileAvatar: React.FC<{
  name: string;
  race: string;
  frame?: string;
  size?: 'sm' | 'md' | 'lg';
}> = ({ name, race, frame = 'default', size = 'md' }) => {
  const dim = size === 'lg' ? 'h-16 w-16 text-xl' : size === 'sm' ? 'h-9 w-9 text-xs' : 'h-12 w-12 text-base';
  const borderClass = FRAME_STYLES[frame] || FRAME_STYLES.default;
  const initials = name.slice(0, 2).toUpperCase();

  return (
    <div
      className={`relative shrink-0 flex items-center justify-center rounded-xl border-2 bg-[#141821] font-display font-bold text-[#eceae4] shadow-lg ${dim} ${borderClass}`}
      aria-label={`${name} (${race})`}
    >
      <span>{initials}</span>
      <span className="sr-only">{race}</span>
    </div>
  );
};
