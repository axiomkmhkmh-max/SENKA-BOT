import crypto from 'node:crypto';
import { NextFunction, Request, Response } from 'express';
import { envSettings } from './config.js';

const SESSION_SECRET = envSettings.hmacSecret && envSettings.hmacSecret.length >= 16
  ? envSettings.hmacSecret
  : crypto.randomBytes(32).toString('hex');

const MAX_INIT_DATA_AGE_SEC = 86_400; // 24 hours
const SESSION_TTL_MS = 12 * 60 * 60 * 1000; // 12 hours

export interface TelegramUserPayload {
  id: number;
  username?: string;
  first_name?: string;
  last_name?: string;
  language_code?: string;
}

export interface SessionPayload {
  userId: string;
  tgId: number | null;
  username: string;
  firstName: string;
  mode: 'telegram' | 'preview';
  exp: number;
}

export interface AuthenticatedRequest extends Request {
  auth?: SessionPayload;
}

export function verifyTelegramInitData(initDataRaw: string, botToken: string): { ok: true; user: TelegramUserPayload; authDate: number } | { ok: false; error: string } {
  if (!initDataRaw || !botToken) {
    return { ok: false, error: 'Missing initData or BOT_TOKEN.' };
  }
  const params = new URLSearchParams(initDataRaw);
  const hash = params.get('hash');
  if (!hash || !/^[0-9a-f]{64}$/i.test(hash)) {
    return { ok: false, error: 'Invalid Telegram initData signature format.' };
  }

  const authDateRaw = params.get('auth_date');
  const authDate = Number.parseInt(authDateRaw || '', 10);
  const nowSec = Math.floor(Date.now() / 1000);
  if (!Number.isFinite(authDate) || authDate <= 0 || nowSec - authDate > MAX_INIT_DATA_AGE_SEC || authDate - nowSec > 300) {
    return { ok: false, error: 'Telegram authentication expired.' };
  }

  const pairs: string[] = [];
  params.forEach((value, key) => {
    if (key !== 'hash') {
      pairs.push(`${key}=${value}`);
    }
  });
  pairs.sort((a, b) => a.localeCompare(b));
  const dataCheckString = pairs.join('\n');

  const secretKey = crypto.createHmac('sha256', 'WebAppData').update(botToken).digest();
  const computedHex = crypto.createHmac('sha256', secretKey).update(dataCheckString).digest('hex');

  const expectedBuf = Buffer.from(computedHex, 'hex');
  const providedBuf = Buffer.from(hash, 'hex');
  if (expectedBuf.length !== providedBuf.length || !crypto.timingSafeEqual(expectedBuf, providedBuf)) {
    return { ok: false, error: 'Telegram initData signature mismatch.' };
  }

  const userStr = params.get('user');
  if (!userStr) {
    return { ok: false, error: 'Missing Telegram user payload.' };
  }
  try {
    const user = JSON.parse(userStr) as TelegramUserPayload;
    if (!user || typeof user.id !== 'number') {
      return { ok: false, error: 'Malformed Telegram user payload.' };
    }
    return { ok: true, user, authDate };
  } catch {
    return { ok: false, error: 'Invalid Telegram user JSON.' };
  }
}

export function signSessionToken(payload: Omit<SessionPayload, 'exp'>): string {
  const full: SessionPayload = { ...payload, exp: Date.now() + SESSION_TTL_MS };
  const encoded = Buffer.from(JSON.stringify(full), 'utf8').toString('base64url');
  const sig = crypto.createHmac('sha256', SESSION_SECRET).update(encoded).digest('base64url');
  return `${encoded}.${sig}`;
}

export function verifySessionToken(token: string): SessionPayload | null {
  if (!token || !token.includes('.')) return null;
  const parts = token.split('.');
  if (parts.length !== 2) return null;
  const [encoded, sig] = parts;
  if (!encoded || !sig) return null;
  const expectedSig = crypto.createHmac('sha256', SESSION_SECRET).update(encoded).digest('base64url');
  const a = Buffer.from(sig, 'utf8');
  const b = Buffer.from(expectedSig, 'utf8');
  if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) return null;
  try {
    const parsed = JSON.parse(Buffer.from(encoded, 'base64url').toString('utf8')) as SessionPayload;
    if (!parsed || typeof parsed.userId !== 'string' || typeof parsed.exp !== 'number') return null;
    if (Date.now() > parsed.exp) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function requireAuth(req: AuthenticatedRequest, res: Response, next: NextFunction): void {
  const authHeader = req.header('authorization') || '';
  const match = authHeader.match(/^Bearer\s+(.+)$/i);
  if (!match) {
    res.status(401).json({ ok: false, error: 'Authentication required.' });
    return;
  }
  const session = verifySessionToken(match[1].trim());
  if (!session) {
    res.status(401).json({ ok: false, error: 'Invalid or expired session.' });
    return;
  }
  req.auth = session;
  next();
}

// Sliding window rate limiter
const rateBuckets = new Map<string, number[]>();

export function rateLimit(maxRequests: number, windowMs: number) {
  return (req: AuthenticatedRequest, res: Response, next: NextFunction): void => {
    const key = `${req.auth?.userId || req.ip || 'anon'}:${req.baseUrl}${req.path}`;
    const now = Date.now();
    const hits = (rateBuckets.get(key) || []).filter((ts) => now - ts < windowMs);
    if (hits.length >= maxRequests) {
      res.status(429).json({ ok: false, error: 'Too many requests. Slow down.' });
      return;
    }
    hits.push(now);
    if (rateBuckets.size > 5000) rateBuckets.clear();
    rateBuckets.set(key, hits);
    next();
  };
}
