// Formatting utilities for KeyBridge UI

import { format, formatDistanceToNow, parseISO } from 'date-fns';

/**
 * Format ISO timestamp to readable format
 */
export function formatTimestamp(isoString: string, style: 'full' | 'short' | 'relative' = 'full'): string {
  try {
    const date = parseISO(isoString);
    
    switch (style) {
      case 'relative':
        return formatDistanceToNow(date, { addSuffix: true });
      case 'short':
        return format(date, 'MMM d, HH:mm');
      case 'full':
      default:
        return format(date, 'MMM d, yyyy HH:mm:ss');
    }
  } catch {
    return isoString;
  }
}

/**
 * Format bytes to human-readable size
 */
export function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 B';
  
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  const size = bytes / Math.pow(1024, i);
  
  return `${size.toFixed(i === 0 ? 0 : 1)} ${units[i]}`;
}

/**
 * Truncate string with ellipsis
 */
export function truncate(str: string, length: number = 16): string {
  if (str.length <= length) return str;
  return `${str.slice(0, length)}...`;
}

/**
 * Format UUID for display (truncated with copy option)
 */
export function formatUUID(uuid: string, length: number = 8): string {
  return uuid.slice(0, length);
}

/**
 * Get status display properties
 */
export function getStatusConfig(status: string): { label: string; variant: 'default' | 'success' | 'warning' | 'destructive' | 'outline' } {
  const configs: Record<string, { label: string; variant: 'default' | 'success' | 'warning' | 'destructive' | 'outline' }> = {
    pending: { label: 'Pending', variant: 'warning' },
    token_created: { label: 'Token Created', variant: 'default' },
    delivered: { label: 'Delivered', variant: 'default' },
    verified: { label: 'Verified', variant: 'success' },
    used: { label: 'Used', variant: 'success' },
    expired: { label: 'Expired', variant: 'destructive' },
    revoked: { label: 'Revoked', variant: 'destructive' },
  };
  
  return configs[status] || { label: status, variant: 'outline' };
}

/**
 * Get event type display properties
 */
export function getEventConfig(eventType: string): { label: string; icon: string; color: string } {
  const configs: Record<string, { label: string; icon: string; color: string }> = {
    session_created: { label: 'Session Created', icon: 'plus-circle', color: 'text-primary' },
    public_key_received: { label: 'Public Key Received', icon: 'key', color: 'text-chart-1' },
    vrh_verified: { label: 'VRH Verified', icon: 'shield-check', color: 'text-green-500' },
    token_created: { label: 'Token Created', icon: 'ticket', color: 'text-chart-2' },
    token_enqueued: { label: 'Token Enqueued', icon: 'layers', color: 'text-muted-foreground' },
    token_sent: { label: 'Token Sent', icon: 'send', color: 'text-chart-1' },
    token_delivered: { label: 'Token Delivered', icon: 'mail-check', color: 'text-green-500' },
    token_verified: { label: 'Token Verified', icon: 'check-circle', color: 'text-green-500' },
    token_used: { label: 'Token Used', icon: 'check-check', color: 'text-green-500' },
    token_revoked: { label: 'Token Revoked', icon: 'x-circle', color: 'text-destructive' },
    file_encrypted: { label: 'File Encrypted', icon: 'lock', color: 'text-chart-1' },
    file_decrypted: { label: 'File Decrypted', icon: 'unlock', color: 'text-green-500' },
  };
  
  return configs[eventType] || { label: eventType, icon: 'circle', color: 'text-muted-foreground' };
}

/**
 * Format actor name for display
 */
export function formatActor(actor: string): string {
  const actors: Record<string, string> = {
    server: 'Server',
    initiator: 'Initiator',
    responder: 'Responder',
    worker: 'Worker',
  };
  
  return actors[actor] || actor;
}

/**
 * Mask email for privacy
 */
export function maskEmail(email: string): string {
  const [local, domain] = email.split('@');
  if (!domain) return email;
  
  const maskedLocal = local.length > 2 
    ? `${local[0]}${'*'.repeat(local.length - 2)}${local[local.length - 1]}`
    : local;
  
  return `${maskedLocal}@${domain}`;
}
