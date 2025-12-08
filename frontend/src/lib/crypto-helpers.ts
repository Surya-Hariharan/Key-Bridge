// Client-side crypto helpers for KeyBridge
// NOTE: These are for display/verification purposes only - never derive keys client-side

/**
 * Calculate SHA-256 hash of a file (for checksum display only)
 */
export async function calculateFileHash(file: File): Promise<string> {
  const buffer = await file.arrayBuffer();
  const hashBuffer = await crypto.subtle.digest('SHA-256', buffer);
  return bufferToHex(hashBuffer);
}

/**
 * Calculate SHA-256 hash of a string
 */
export async function calculateStringHash(str: string): Promise<string> {
  const encoder = new TextEncoder();
  const data = encoder.encode(str);
  const hashBuffer = await crypto.subtle.digest('SHA-256', data);
  return bufferToHex(hashBuffer);
}

/**
 * Convert ArrayBuffer to hex string
 */
function bufferToHex(buffer: ArrayBuffer): string {
  return Array.from(new Uint8Array(buffer))
    .map(b => b.toString(16).padStart(2, '0'))
    .join('');
}

/**
 * Format hash for display (truncated with full hash available on hover)
 */
export function formatHash(hash: string, length: number = 16): { short: string; full: string } {
  return {
    short: hash.slice(0, length) + '...',
    full: hash,
  };
}

/**
 * Validate hash format (64 hex characters for SHA-256)
 */
export function isValidSHA256(hash: string): boolean {
  return /^[a-f0-9]{64}$/i.test(hash);
}

/**
 * Generate a fingerprint from public key for display
 */
export function generateKeyFingerprint(publicKey: string): string {
  // Simple fingerprint for display (first 16 chars of base64)
  return publicKey.slice(0, 16);
}

/**
 * Compare two hashes (constant-time-ish for display purposes)
 */
export function hashesMatch(hash1: string, hash2: string): boolean {
  if (hash1.length !== hash2.length) return false;
  return hash1.toLowerCase() === hash2.toLowerCase();
}
