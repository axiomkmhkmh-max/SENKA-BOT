export type IntentAction =
  | 'home'
  | 'profile'
  | 'explore'
  | 'battle'
  | 'summon'
  | 'boss'
  | 'world'
  | 'daily'
  | 'bag'
  | 'quests'
  | 'ranking'
  | 'map'
  | 'settings'
  | 'help'
  | 'bankai';

const SYNONYMS: Array<[IntentAction, string[]]> = [
  ['home', ['home', 'my world', 'menu', 'main', 'senka', 'start', '/start', '/home', 'خانه', 'دنیای من', 'منو', 'شروع']],
  ['profile', ['profile', 'me', 'stats', 'character', '/profile', 'پروفایل', 'مشخصات', 'کاراکتر']],
  ['explore', ['explore', 'patrol', 'wander', '/explore', 'گشت', 'کاوش', 'شکار']],
  ['battle', ['battle', 'fight', 'combat', 'attack', '/battle', 'نبرد', 'مبارزه', 'جنگ', 'حمله']],
  ['summon', ['summon', 'gacha', 'pull', 'banner', '/summon', 'احضار', 'گاچا']],
  ['boss', ['boss', 'world boss', '/boss', 'باس', 'باس جهانی']],
  ['world', ['world', 'world state', 'realm', '/world', 'دنیا', 'جهان زنده']],
  ['daily', ['daily', 'daily reward', 'reward', '/daily', 'روزانه', 'جایزه روزانه']],
  ['bag', ['bag', 'inventory', 'items', 'backpack', '/bag', 'کوله', 'کیف', 'انبار']],
  ['quests', ['quests', 'quest', 'missions', '/quests', 'ماموریت', 'مأموریت']],
  ['ranking', ['ranking', 'leaderboard', 'rank', 'top', '/ranking', 'رتبه', 'رتبه‌بندی', 'جدول']],
  ['map', ['map', 'travel', 'location', 'adventure', '/map', 'نقشه', 'مکان', 'ماجراجویی']],
  ['settings', ['settings', 'language', 'lang', '/settings', 'تنظیمات', 'زبان']],
  ['help', ['help', 'guide', 'commands', '/help', 'راهنما', 'کمک', 'دستورات']],
  ['bankai', ['bankai', 'release', 'shikai', 'بانکای', 'شایکای']],
];

export function resolveIntent(rawText: string): IntentAction | null {
  const normalized = rawText.trim().toLowerCase().replace(/\s+/g, ' ');
  if (!normalized) return null;
  for (const [action, words] of SYNONYMS) {
    if (words.includes(normalized)) return action;
  }
  return null;
}
