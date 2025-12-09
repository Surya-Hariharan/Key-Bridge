import { motion } from "framer-motion";
import { 
  PlusCircle, Key, ShieldCheck, Ticket, Layers, Send, 
  MailCheck, CheckCircle, CheckCheck, XCircle, Lock, Unlock, Circle 
} from "lucide-react";
import { cn } from "@/lib/utils";
import { formatTimestamp, formatActor, getEventConfig } from "@/lib/formatters";
import { AuditEvent } from "@/lib/api";
import { Button } from "@/components/ui/button";

interface TimelineProps {
  events: AuditEvent[];
  onViewProof?: (event: AuditEvent) => void;
  className?: string;
}

const eventIcons: Record<string, React.ElementType> = {
  session_created: PlusCircle,
  public_key_received: Key,
  vrh_verified: ShieldCheck,
  token_created: Ticket,
  token_enqueued: Layers,
  token_sent: Send,
  token_delivered: MailCheck,
  token_verified: CheckCircle,
  token_used: CheckCheck,
  token_revoked: XCircle,
  file_encrypted: Lock,
  file_decrypted: Unlock,
};

export function Timeline({ events, onViewProof, className }: TimelineProps) {
  return (
    <div className={cn("relative", className)}>
      {/* Vertical line */}
      <div className="absolute left-4 top-0 bottom-0 w-px bg-border" />
      
      <div className="space-y-1">
        {events.map((event, index) => {
          const config = getEventConfig(event.event_type);
          const Icon = eventIcons[event.event_type] || Circle;
          
          return (
            <motion.div
              key={`${event.event_type}-${event.time}-${index}`}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: index * 0.05 }}
              className="relative flex items-start gap-4 py-3"
            >
              {/* Icon circle */}
              <div className={cn(
                "relative z-10 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border-2 bg-background",
                config.color === 'text-green-500' && "border-green-500/50",
                config.color === 'text-destructive' && "border-destructive/50",
                config.color === 'text-primary' && "border-primary/50",
                config.color === 'text-chart-1' && "border-chart-1/50",
                config.color === 'text-chart-2' && "border-chart-2/50",
                config.color === 'text-muted-foreground' && "border-muted-foreground/50"
              )}>
                <Icon className={cn("h-4 w-4", config.color)} />
              </div>
              
              {/* Content */}
              <div className="flex-1 min-w-0 glass rounded-lg p-3">
                <div className="flex items-center justify-between gap-2 flex-wrap">
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-sm">{config.label}</span>
                    <span className="text-xs text-muted-foreground px-1.5 py-0.5 bg-muted/50 rounded">
                      {formatActor(event.actor)}
                    </span>
                  </div>
                  <span className="text-xs text-muted-foreground">
                    {formatTimestamp(event.time, 'short')}
                  </span>
                </div>
                
                {/* Metadata */}
                {Object.keys(event.metadata).length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-2">
                    {Object.entries(event.metadata).slice(0, 3).map(([key, value]) => (
                      <code key={key} className="text-xs bg-muted/50 px-1.5 py-0.5 rounded font-mono">
                        {key}: {String(value).slice(0, 16)}{String(value).length > 16 ? '...' : ''}
                      </code>
                    ))}
                    {onViewProof && (
                      <Button 
                        variant="ghost" 
                        size="sm" 
                        className="h-5 text-xs px-2"
                        onClick={() => onViewProof(event)}
                      >
                        View proof
                      </Button>
                    )}
                  </div>
                )}
              </div>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}
