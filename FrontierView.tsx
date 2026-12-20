import React from 'react';

type Realm = {
  id: string;
  name_fa: string;
  name_en: string;
  points: number;
  tier: number;
  gate: number;
  next: number | null;
  bonus_dmg: number;
  bonus_def: number;
};

type FrontierData = {
  realms: Realm[];
  current: Realm;
  convergence: boolean;
  can_converge: boolean;
};

interface FrontierViewProps {
  data: FrontierData;
  fa: boolean;
  busy: boolean;
  onRun: () => Promise<void>;
  onConverge: () => Promise<void>;
}

export const FrontierView: React.FC<FrontierViewProps> = ({ data, fa, busy, onRun, onConverge }) => {
  const title = (r: Realm) => fa ? r.name_fa : r.name_en;
  const current = data.current;
  return (
    <section className="frontier-screen">
      <div className="frontier-heading">
        <span className="frontier-kicker">SENKA / BLEACH FRONTIER</span>
        <h2>{fa ? 'قلمروهای جهان ارواح' : 'Realms of the Spirit World'}</h2>
        <p>{fa ? 'با اکتشاف، نبرد و پاک‌سازی دانجن‌ها بر هر قلمرو مسلط شو.' : 'Master each realm through exploration, combat and dungeon clears.'}</p>
      </div>

      <div className="frontier-current">
        <div>
          <small>{fa ? 'قلمرو فعلی' : 'CURRENT REALM'}</small>
          <h3>{title(current)}</h3>
          <p>{fa ? 'رتبه تسلط' : 'Mastery rank'} {current.tier} · {current.points.toLocaleString()} {fa ? 'امتیاز' : 'points'}</p>
        </div>
        <div className="frontier-bonus">
          <b>+{current.bonus_dmg}%</b><span>{fa ? 'آسیب' : 'Damage'}</span>
          <b>+{current.bonus_def}%</b><span>{fa ? 'دفاع' : 'Defence'}</span>
        </div>
      </div>

      <div className="frontier-grid">
        {data.realms.map((realm) => {
          const progress = realm.next ? Math.min(100, Math.round((realm.points - realm.gate) / Math.max(1, realm.next - realm.gate) * 100)) : 100;
          return (
            <article className={realm.id === current.id ? 'frontier-realm active' : 'frontier-realm'} key={realm.id}>
              <div className="frontier-realm-top"><b>{title(realm)}</b><span>R{realm.tier}</span></div>
              <div className="frontier-track"><i style={{ width: progress + '%' }} /></div>
              <small>{realm.points.toLocaleString()} {fa ? 'امتیاز' : 'points'} · {realm.next ? (fa ? 'هدف بعدی' : 'Next') + ' ' + realm.next : (fa ? 'تکمیل‌شده' : 'Mastered')}</small>
            </article>
          );
        })}
      </div>

      <div className="frontier-rift">
        <div>
          <small>GARGANTA / RIFT EXPEDITION</small>
          <h3>{fa ? 'شکاف‌های ناپایدار' : 'Unstable Garganta Rifts'}</h3>
          <p>{fa ? 'روزانه دو دانجن تصادفی با اثر ویژه و پاداش تقویت‌شده.' : 'Two random dungeon runs per day with a persistent affix and boosted rewards.'}</p>
        </div>
        <button disabled={busy} onClick={() => void onRun()}>{fa ? 'ورود به شکاف' : 'Enter Rift'}</button>
      </div>

      <div className="frontier-convergence">
        <div>
          <small>FINAL RELEASE / REIATSU</small>
          <h3>{fa ? 'همگرایی نهایی ریهاتسو' : 'Final Reiatsu Convergence'}</h3>
          <p>{data.convergence
            ? (fa ? 'همگرایی فعال است: پاداش دائمی آسیب و ریهاتسو.' : 'Convergence active: permanent damage and Reiatsu bonuses.')
            : (fa ? 'سطح ۱۹۰، بیداری نژاد مرحله ۳، تسلط کامل قلمرو و ۱٫۵ میلیون سکه.' : 'Level 190, race Awakening stage 3, full realm mastery and 1.5M coins.')}</p>
        </div>
        <button disabled={busy || data.convergence || !data.can_converge} onClick={() => void onConverge()}>
          {data.convergence ? (fa ? 'فعال‌شده' : 'Awakened') : (fa ? 'بیدار کردن' : 'Awaken')}
        </button>
      </div>
    </section>
  );
};
