import { motion } from "framer-motion";
import { TrendingDown, Shield } from "lucide-react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

const mockAttackData = [
  { time: "00:00", bruteForce: 12, replay: 3, expired: 8 },
  { time: "04:00", bruteForce: 8, replay: 5, expired: 4 },
  { time: "08:00", bruteForce: 25, replay: 12, expired: 15 },
  { time: "12:00", bruteForce: 45, replay: 8, expired: 22 },
  { time: "16:00", bruteForce: 32, replay: 15, expired: 18 },
  { time: "20:00", bruteForce: 18, replay: 6, expired: 10 },
  { time: "Now", bruteForce: 15, replay: 4, expired: 7 },
];

const attackTypes = [
  { key: "bruteForce", label: "Brute Force", color: "hsl(var(--destructive))" },
  { key: "replay", label: "Replay Attacks", color: "hsl(var(--primary))" },
  { key: "expired", label: "Expired Token Use", color: "hsl(var(--muted-foreground))" },
];

export function AttackVisualization() {
  const totalBlocked = mockAttackData.reduce(
    (acc, d) => acc + d.bruteForce + d.replay + d.expired,
    0
  );

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
      className="glass-card rounded-2xl p-6"
    >
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-primary/10">
            <TrendingDown className="h-5 w-5 text-primary" />
          </div>
          <div>
            <h3 className="font-semibold text-foreground">Attack Attempts</h3>
            <p className="text-sm text-muted-foreground">Last 24 hours</p>
          </div>
        </div>
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-green-500/10">
          <Shield className="h-4 w-4 text-green-500" />
          <span className="text-sm font-medium text-green-500">
            {totalBlocked} blocked
          </span>
        </div>
      </div>

      <div className="h-64 mb-4">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={mockAttackData}>
            <defs>
              <linearGradient id="bruteForceGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="hsl(var(--destructive))" stopOpacity={0.3} />
                <stop offset="95%" stopColor="hsl(var(--destructive))" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="replayGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3} />
                <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="expiredGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="hsl(var(--muted-foreground))" stopOpacity={0.3} />
                <stop offset="95%" stopColor="hsl(var(--muted-foreground))" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" className="stroke-muted/30" />
            <XAxis
              dataKey="time"
              tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 12 }}
              axisLine={{ stroke: "hsl(var(--border))" }}
            />
            <YAxis
              tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 12 }}
              axisLine={{ stroke: "hsl(var(--border))" }}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "hsl(var(--card))",
                border: "1px solid hsl(var(--border))",
                borderRadius: "8px",
                color: "hsl(var(--foreground))",
              }}
            />
            <Area
              type="monotone"
              dataKey="bruteForce"
              stroke="hsl(var(--destructive))"
              fill="url(#bruteForceGradient)"
              strokeWidth={2}
            />
            <Area
              type="monotone"
              dataKey="replay"
              stroke="hsl(var(--primary))"
              fill="url(#replayGradient)"
              strokeWidth={2}
            />
            <Area
              type="monotone"
              dataKey="expired"
              stroke="hsl(var(--muted-foreground))"
              fill="url(#expiredGradient)"
              strokeWidth={2}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="flex flex-wrap gap-4 justify-center">
        {attackTypes.map((type) => (
          <div key={type.key} className="flex items-center gap-2">
            <div
              className="w-3 h-3 rounded-full"
              style={{ backgroundColor: type.color }}
            />
            <span className="text-xs text-muted-foreground">{type.label}</span>
          </div>
        ))}
      </div>
    </motion.div>
  );
}
