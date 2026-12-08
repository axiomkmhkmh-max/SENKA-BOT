// strips emoji / pictographs (and the joiners that glue them) from any text coming from the bot or the API
const RE = /[\p{Extended_Pictographic}\u{1F1E6}-\u{1F1FF}\u{FE0E}\u{FE0F}\u{200D}\u{20E3}]/gu;
export const plain = (s: unknown): string =>
  String(s ?? '').replace(RE, '').replace(/[ \t]{2,}/g, ' ').replace(/^[ \t]+|[ \t]+$/gm, '');
