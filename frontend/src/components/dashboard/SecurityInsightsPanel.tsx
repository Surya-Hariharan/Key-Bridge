import { motion } from "framer-motion";
import { Shield, AlertTriangle, Ban, Eye, Clock } from "lucide-react";
import { Badge } from "@/components/ui/badge";

interface SecurityEvent {
  id: string;
  type: "failed_login" | "suspicious_activity" | "blocked_ip" | "token_expired";
  message: string;
  timestamp: string;
  severity: "low" | "medium" | "high";
  ip?: string;
}

const mockEvents: SecurityEvent[] = [
  {
    id: "1",
    type: "failed_login",
    message: "Multiple failed login attempts detected",
    timestamp: "2 minutes ago",
    severity: "high",
    ip: "192.168.1.105",
  },
  {
    id: "2",
    type: "blocked_ip",
    message: "IP address blocked after 5 failed attempts",
    timestamp: "15 minutes ago",
    severity: "medium",
    ip: "10.0.0.42",
  },
  {
    id: "3",
    type: "token_expired",
    message: "Attempted use of expired OOB token",
    timestamp: "1 hour ago",
    severity: "low",
  },
  {
    id: "4",
    type: "suspicious_activity",
    message: "Unusual key exchange pattern detected",
    timestamp: "3 hours ago",
    severity: "medium",
  },
];

const eventConfig = {
  failed_login: { icon: AlertTriangle, color: "text-red-500" },
  suspicious_activity: { icon: Eye, color: "text-yellow-500" },
  blocked_ip: { icon: Ban, color: "text-orange-500" },
  token_expired: { icon: Clock, color: "text-blue-500" },
};

const severityConfig = {
  low: { label: "Low", variant: "secondary" as const },
  medium: { label: "Medium", variant: "outline" as const },
  high: { label: "High", variant: "destructive" as const },
};

export function SecurityInsightsPanel() {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.2 }}
      className="glass-card rounded-2xl p-6"
    >
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-destructive/10">
            <Shield className="h-5 w-5 text-destructive" />
          </div>
          <div>
            <h3 className="font-semibold text-foreground">Security Insights</h3>
            <p className="text-sm text-muted-foreground">Recent security events</p>
          </div>
        </div>
        <Badge variant="outline" className="text-xs">
          {mockEvents.length} events
        </Badge>
      </div>

      <div className="space-y-3">
        {mockEvents.map((event, index) => {
          const config = eventConfig[event.type];
          const severity = severityConfig[event.severity];
          const EventIcon = config.icon;

          return (
            <motion.div
              key={event.id}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.3 + index * 0.1 }}
              className="flex items-start gap-3 p-3 rounded-xl bg-muted/30 hover:bg-muted/50 transition-colors"
            >
              <div className={`p-2 rounded-lg bg-background/50 ${config.color}`}>
                <EventIcon className="h-4 w-4" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <p className="text-sm font-medium text-foreground truncate">
                    {event.message}
                  </p>
                  <Badge variant={severity.variant} className="text-xs shrink-0">
                    {severity.label}
                  </Badge>
                </div>
                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                  <span>{event.timestamp}</span>
                  {event.ip && (
                    <>
                      <span>•</span>
                      <span className="font-mono">{event.ip}</span>
                    </>
                  )}
                </div>
              </div>
            </motion.div>
          );
        })}
      </div>
    </motion.div>
  );
}
