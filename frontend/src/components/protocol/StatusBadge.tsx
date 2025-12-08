import { cn } from "@/lib/utils";
import { getStatusConfig } from "@/lib/formatters";
import { Clock, CheckCircle2, AlertCircle, Send, Shield, XCircle, Ticket } from "lucide-react";

interface StatusBadgeProps {
  status: string;
  size?: "sm" | "md" | "lg";
  showIcon?: boolean;
  className?: string;
}

const statusIcons: Record<string, React.ElementType> = {
  pending: Clock,
  token_created: Ticket,
  delivered: Send,
  verified: CheckCircle2,
  used: Shield,
  expired: AlertCircle,
  revoked: XCircle,
};

export function StatusBadge({ status, size = "md", showIcon = true, className }: StatusBadgeProps) {
  const config = getStatusConfig(status);
  const Icon = statusIcons[status] || Clock;
  
  const sizeClasses = {
    sm: "px-1.5 py-0.5 text-xs gap-1",
    md: "px-2.5 py-1 text-xs gap-1.5",
    lg: "px-3 py-1.5 text-sm gap-2",
  };
  
  const iconSizes = {
    sm: "h-3 w-3",
    md: "h-3.5 w-3.5",
    lg: "h-4 w-4",
  };
  
  const variantClasses = {
    default: "bg-primary/10 text-primary border-primary/20",
    success: "bg-green-500/10 text-green-600 dark:text-green-400 border-green-500/20",
    warning: "bg-yellow-500/10 text-yellow-600 dark:text-yellow-400 border-yellow-500/20",
    destructive: "bg-destructive/10 text-destructive border-destructive/20",
    outline: "bg-muted/50 text-muted-foreground border-border",
  };

  return (
    <span
      className={cn(
        "inline-flex items-center font-medium rounded-full border",
        sizeClasses[size],
        variantClasses[config.variant],
        className
      )}
    >
      {showIcon && <Icon className={iconSizes[size]} />}
      {config.label}
    </span>
  );
}
