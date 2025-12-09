import { motion } from "framer-motion";
import { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";

interface DashboardCardProps {
  title: string;
  description: string;
  icon: LucideIcon;
  onClick?: () => void;
  className?: string;
  badge?: string;
  disabled?: boolean;
}

export function DashboardCard({
  title,
  description,
  icon: Icon,
  onClick,
  className,
  badge,
  disabled = false,
}: DashboardCardProps) {
  return (
    <motion.div
      whileHover={disabled ? {} : { scale: 1.02, y: -4 }}
      whileTap={disabled ? {} : { scale: 0.98 }}
      onClick={disabled ? undefined : onClick}
      className={cn(
        "glass rounded-2xl p-6 cursor-pointer transition-all duration-300",
        disabled 
          ? "opacity-50 cursor-not-allowed" 
          : "glass-hover group",
        className
      )}
    >
      <div className="flex items-start justify-between mb-4">
        <div className="p-3 rounded-xl gradient-primary group-hover:glow-primary transition-all duration-300">
          <Icon className="h-6 w-6 text-primary-foreground" />
        </div>
        {badge && (
          <span className="px-2 py-1 text-xs font-medium rounded-full bg-primary/10 text-primary">
            {badge}
          </span>
        )}
      </div>
      <h3 className="text-lg font-semibold mb-2 group-hover:text-primary transition-colors">
        {title}
      </h3>
      <p className="text-sm text-muted-foreground">{description}</p>
    </motion.div>
  );
}
