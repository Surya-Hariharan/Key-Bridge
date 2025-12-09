import { cn } from "@/lib/utils";
import { 
  AlertTriangle, 
  ShieldAlert, 
  RefreshCw, 
  Info, 
  Check,
  ExternalLink,
  XCircle
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Link } from "react-router-dom";
import { formatDistanceToNow } from "date-fns";

interface AgentAlertCardProps {
  id: string;
  type: 'mitm_suspected' | 'high_risk' | 'rekeyed' | 'suspended' | 'info';
  message: string;
  sessionId?: string;
  timestamp: string;
  acknowledged: boolean;
  action?: string;
  onAcknowledge?: (id: string) => void;
  onAction?: (id: string, action: string) => void;
  className?: string;
}

const alertConfig = {
  mitm_suspected: {
    Icon: ShieldAlert,
    color: "border-destructive/50 bg-destructive/5",
    iconColor: "text-destructive",
  },
  high_risk: {
    Icon: AlertTriangle,
    color: "border-orange-500/50 bg-orange-500/5",
    iconColor: "text-orange-500",
  },
  rekeyed: {
    Icon: RefreshCw,
    color: "border-primary/50 bg-primary/5",
    iconColor: "text-primary",
  },
  suspended: {
    Icon: XCircle,
    color: "border-destructive/50 bg-destructive/5",
    iconColor: "text-destructive",
  },
  info: {
    Icon: Info,
    color: "border-muted bg-muted/10",
    iconColor: "text-muted-foreground",
  },
};

export function AgentAlertCard({
  id,
  type,
  message,
  sessionId,
  timestamp,
  acknowledged,
  action,
  onAcknowledge,
  onAction,
  className,
}: AgentAlertCardProps) {
  const config = alertConfig[type];
  const Icon = config.Icon;
  
  return (
    <div
      className={cn(
        "glass rounded-xl p-4 border-l-4 transition-all",
        config.color,
        acknowledged && "opacity-60",
        className
      )}
    >
      <div className="flex items-start gap-3">
        <div className={cn("p-2 rounded-lg bg-background/50", config.iconColor)}>
          <Icon className="h-5 w-5" />
        </div>
        
        <div className="flex-1 min-w-0">
          <p className="font-medium mb-1">{message}</p>
          
          <div className="flex items-center gap-3 text-sm text-muted-foreground">
            <span>{formatDistanceToNow(new Date(timestamp), { addSuffix: true })}</span>
            
            {sessionId && (
              <Link 
                to={`/sessions/${sessionId}`}
                className="inline-flex items-center gap-1 text-primary hover:underline"
              >
                View Session
                <ExternalLink className="h-3 w-3" />
              </Link>
            )}
          </div>
        </div>
        
        <div className="flex items-center gap-2">
          {action && onAction && !acknowledged && (
            <Button
              size="sm"
              variant={type === 'high_risk' || type === 'mitm_suspected' ? 'destructive' : 'default'}
              onClick={() => onAction(id, action)}
            >
              {action === 'rekey' && 'Rekey Now'}
              {action === 'investigate' && 'Investigate'}
              {action === 'acknowledge' && 'Dismiss'}
            </Button>
          )}
          
          {!acknowledged && onAcknowledge && (
            <Button
              size="sm"
              variant="ghost"
              onClick={() => onAcknowledge(id)}
            >
              <Check className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
