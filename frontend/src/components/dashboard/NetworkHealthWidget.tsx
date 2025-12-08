import { motion } from "framer-motion";
import { Activity, CheckCircle, AlertTriangle, XCircle } from "lucide-react";
import { Progress } from "@/components/ui/progress";

interface HealthMetric {
  name: string;
  value: number;
  status: "healthy" | "warning" | "critical";
}

const mockMetrics: HealthMetric[] = [
  { name: "API Response Time", value: 98, status: "healthy" },
  { name: "Database Connections", value: 85, status: "healthy" },
  { name: "Authentication Service", value: 100, status: "healthy" },
  { name: "Key Exchange Service", value: 72, status: "warning" },
];

const statusConfig = {
  healthy: { icon: CheckCircle, color: "text-green-500", bg: "bg-green-500/20" },
  warning: { icon: AlertTriangle, color: "text-yellow-500", bg: "bg-yellow-500/20" },
  critical: { icon: XCircle, color: "text-red-500", bg: "bg-red-500/20" },
};

export function NetworkHealthWidget() {
  const overallHealth = Math.round(
    mockMetrics.reduce((acc, m) => acc + m.value, 0) / mockMetrics.length
  );

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.1 }}
      className="glass-card rounded-2xl p-6"
    >
      <div className="flex items-center gap-3 mb-6">
        <div className="p-2 rounded-xl bg-primary/10">
          <Activity className="h-5 w-5 text-primary" />
        </div>
        <div>
          <h3 className="font-semibold text-foreground">Network Health</h3>
          <p className="text-sm text-muted-foreground">System status overview</p>
        </div>
      </div>

      <div className="flex items-center justify-center mb-6">
        <div className="relative">
          <svg className="w-32 h-32 transform -rotate-90">
            <circle
              cx="64"
              cy="64"
              r="56"
              stroke="currentColor"
              strokeWidth="8"
              fill="none"
              className="text-muted/30"
            />
            <circle
              cx="64"
              cy="64"
              r="56"
              stroke="currentColor"
              strokeWidth="8"
              fill="none"
              strokeDasharray={`${overallHealth * 3.52} 352`}
              className="text-primary transition-all duration-1000"
            />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-3xl font-bold text-foreground">{overallHealth}%</span>
            <span className="text-xs text-muted-foreground">Uptime</span>
          </div>
        </div>
      </div>

      <div className="space-y-4">
        {mockMetrics.map((metric, index) => {
          const config = statusConfig[metric.status];
          const StatusIcon = config.icon;
          
          return (
            <motion.div
              key={metric.name}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.2 + index * 0.1 }}
              className="space-y-2"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <StatusIcon className={`h-4 w-4 ${config.color}`} />
                  <span className="text-sm text-foreground">{metric.name}</span>
                </div>
                <span className="text-sm font-medium text-muted-foreground">
                  {metric.value}%
                </span>
              </div>
              <Progress value={metric.value} className="h-2" />
            </motion.div>
          );
        })}
      </div>
    </motion.div>
  );
}
