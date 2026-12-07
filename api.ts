import type { ClientState, HallResponse, InspectedProfile, LeaderboardResponse } from './types.js';

// Stored purely in memory (never localStorage or sessionStorage)
let sessionToken: string | null = null;
let authMode: 'telegram' | 'preview' = 'preview';

export function getAuthMode(): 'telegram' | 'preview' {
  return authMode;
}

export function clearSession(): void {
  sessionToken = null;
}

interface TelegramWindow extends Window {
  Telegram?: {
    WebApp?: {
      initData?: string;
      ready?: () => void;
      expand?: () => void;
      setHeaderColor?: (color: string) => void;
      setBackgroundColor?: (color: string) => void;
    };
  };
}

export async function bootstrapSession(): Promise<{ state: ClientState; mode: 'telegram' | 'preview' }> {
  const tg = (window as TelegramWindow).Telegram?.WebApp;
  try {
    tg?.ready?.();
    tg?.expand?.();
    tg?.setHeaderColor?.('#08090c');
    tg?.setBackgroundColor?.('#08090c');
  } catch {
    // Ignore outside Telegram
  }

  const initData = tg?.initData || '';
  if (initData) {
    const res = await fetch('/api/auth/telegram', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ initData }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      throw new Error(data.error || 'Telegram verification failed.');
    }
    sessionToken = data.token;
    authMode = 'telegram';
    return { state: data.state, mode: 'telegram' };
  }

  const res = await fetch('/api/auth/session', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ lang: 'en' }),
  });
  const data = await res.json();
  if (!res.ok || !data.ok) {
    throw new Error(data.error || 'Unable to establish preview session.');
  }
  sessionToken = data.token;
  authMode = 'preview';
  return { state: data.state, mode: 'preview' };
}

export async function apiRequest<T = { ok: boolean; state?: ClientState; [k: string]: unknown }>(
  path: string,
  options: { method?: 'GET' | 'POST'; body?: unknown } = {}
): Promise<T> {
  if (!sessionToken) {
    await bootstrapSession();
  }
  const res = await fetch(path, {
    method: options.method || 'GET',
    headers: {
      'Content-Type': 'application/json',
      ...(sessionToken ? { Authorization: `Bearer ${sessionToken}` } : {}),
    },
    ...(options.body !== undefined ? { body: JSON.stringify(options.body) } : {}),
  });
  const data = await res.json();
  if (!res.ok || data.ok === false) {
    throw new Error(data.error || data.reply || `Request failed (${res.status})`);
  }
  return data as T;
}

export async function fetchHallOfFame(category: string, season: number | 'all'): Promise<HallResponse> {
  return apiRequest<HallResponse>(`/api/hall-of-fame?category=${encodeURIComponent(category)}&season=${season}`);
}

export async function fetchLeaderboard(params: {
  category: string;
  race: string;
  search: string;
  page: number;
}): Promise<LeaderboardResponse> {
  const qs = new URLSearchParams({
    category: params.category,
    race: params.race,
    search: params.search,
    page: String(params.page),
    limit: '8',
  });
  return apiRequest<LeaderboardResponse>(`/api/leaderboard?${qs.toString()}`);
}

export async function inspectPlayer(userId: string): Promise<InspectedProfile> {
  const res = await apiRequest<{ ok: boolean; profile: InspectedProfile }>(`/api/player/inspect/${encodeURIComponent(userId)}`);
  return res.profile;
}
