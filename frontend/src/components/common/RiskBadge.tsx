import { cn } from "@/lib/utils";
import { AlertTriangle, Shield, ShieldAlert, ShieldCheck } from "lucide-react";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";

interface RiskBadgeProps {
  score: number;
  showLabel?: boolean;
  size?: "sm" | "md" | "lg";
  className?: string;
}

function getRiskLevel(score: number): { level: string; color: string; Icon: typeof Shield } {
  if (score >= 70) {
    return { level: "Critical", color: "text-destructive bg-destructive/10 border-destructive/30", Icon: ShieldAlert };
  }
  if (score >= 40) {
    return { level: "High", color: "text-orange-500 bg-orange-500/10 border-orange-500/30", Icon: AlertTriangle };
  }
  if (score >= 20) {
    return { level: "Medium", color: "text-yellow-500 bg-yellow-500/10 border-yellow-500/30", Icon: Shield };
  }
  return { level: "Low", color: "text-green-500 bg-green-500/10 border-green-500/30", Icon: ShieldCheck };
}

const sizeClasses = {
  sm: "text-xs px-1.5 py-0.5 gap-1",
  md: "text-sm px-2 py-1 gap-1.5",
  lg: "text-base px-3 py-1.5 gap-2",
};

const iconSizes = {
  sm: "h-3 w-3",
  md: "h-4 w-4",
  lg: "h-5 w-5",
};

export function RiskBadge({ score, showLabel = true, size = "md", className }: RiskBadgeProps) {
  const { level, color, Icon } = getRiskLevel(score);
  
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <div
          className={cn(
            "inline-flex items-center rounded-full border font-medium",
            color,
            sizeClasses[size],
            className
          )}
        >
          <Icon className={iconSizes[size]} />
          {showLabel && <span>{level}</span>}
          <span className="font-mono">{score}</span>
        </div>
      </TooltipTrigger>
      <TooltipContent>
        <p>Risk Score: {score}/100</p>
        <p className="text-xs text-muted-foreground">
          {level} risk level detected by security agent
        </p>
      </TooltipContent>
    </Tooltip>
  );
}
