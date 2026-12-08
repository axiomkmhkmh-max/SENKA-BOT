// Client for /bot-api/studio/*. Identity = Telegram's signed initData only. Every result comes from the server:
// callers must update their UI from the returned data, never optimistically.
const tg = () => (window as any).Telegram?.WebApp;

export class StudioApiError extends Error {
  constructor(message: string, public status: number) { super(message); }
}

async function call<T>(path: string, method = 'GET', body?: unknown, raw?: Blob): Promise<T> {
  const headers: Record<string, string> = { Authorization: `tma ${tg()?.initData || ''}` };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  let res: Response;
  try {
    res = await fetch(`/bot-api/studio${path}`, { method, headers, body: raw ?? (body !== undefined ? JSON.stringify(body) : undefined) });
  } catch {
    throw new StudioApiError('Network error. Check your connection.', 0);
  }
  let json: any = null;
  try { json = await res.json(); } catch { /* non-JSON error page */ }
  if (!res.ok || !json || json.ok === false) {
    throw new StudioApiError(json?.error || `Request failed (${res.status})`, res.status);
  }
  return json as T;
}

export type Palette = Record<string, string>;
export interface Catalog {
  palette: Palette; frames: string[]; backgrounds: string[]; titles: string[];
  skin_layers: Record<string, string[]>; skin_colors: string[];
  blade_parts: Record<string, string[]>; blade_colors: string[]; blade_length: [number, number];
}
export interface Profile {
  bio: string; title: string; frame: string; background: string; avatar: boolean; banner: boolean;
  visibility: 'public' | 'private'; equipped_skin: string | null; equipped_blade: string | null;
}
export interface Design {
  id: string; kind: 'skin' | 'blade'; name: string; data: any; public: boolean; likes: number; rev: number;
  mine: boolean; favorited: boolean; creator: string | null; creator_id: string;
  history: { rev: number; name: string; at: number | null }[];
}
export interface StudioState { profile: Profile; designs: Design[]; limits: { max_per_kind: number }; catalog: Catalog }

export const studio = {
  state: () => call<StudioState & { ok: true }>(''),
  saveProfile: (patch: Partial<Profile>) => call<{ profile: Profile }>('/profile', 'POST', patch),
  resetProfile: () => call<{ profile: Profile }>('/profile/reset', 'POST', {}),
  upload: (kind: 'avatar' | 'banner', file: Blob) => call<{ profile: Profile }>(`/asset/${kind}`, 'POST', undefined, file),
  createDesign: (kind: string, name: string, data: unknown) => call<{ design: Design }>('/designs', 'POST', { kind, name, data }),
  updateDesign: (id: string, patch: { name?: string; data?: unknown; rev?: number }) => call<{ design: Design }>(`/designs/${id}`, 'POST', patch),
  duplicate: (id: string) => call<{ design: Design }>(`/designs/${id}/duplicate`, 'POST', {}),
  remove: (id: string) => call<{}>(`/designs/${id}/delete`, 'POST', {}),
  equip: (id: string) => call<{ profile: Profile }>(`/designs/${id}/equip`, 'POST', {}),
  unequip: (kind: string) => call<{ profile: Profile }>('/unequip', 'POST', { kind }),
  publish: (id: string, isPublic: boolean) => call<{ design: Design }>(`/designs/${id}/publish`, 'POST', { public: isPublic }),
  restore: (id: string, rev: number) => call<{ design: Design }>(`/designs/${id}/restore`, 'POST', { rev }),
  gallery: (kind: string, sort: string, q: string, page: number) =>
    call<{ items: Design[]; more: boolean }>(`/gallery?${new URLSearchParams({ kind, sort, q, page: String(page) })}`),
  favorite: (id: string, on: boolean) => call<{ favorited: boolean }>('/favorite', 'POST', { id, on }),
  report: (id: string, reason: string) => call<{ reported: boolean }>('/report', 'POST', { id, reason }),
  card: (owner: string) => call<{ card: any }>(`/card/${encodeURIComponent(owner)}`),
  // <img> cannot send the Authorization header, so images are fetched as blobs.
  async assetUrl(owner: string, kind: 'avatar' | 'banner'): Promise<string | null> {
    try {
      const res = await fetch(`/bot-api/studio/asset/${encodeURIComponent(owner)}/${kind}`, { headers: { Authorization: `tma ${tg()?.initData || ''}` } });
      return res.ok ? URL.createObjectURL(await res.blob()) : null;
    } catch { return null; }
  },
};
