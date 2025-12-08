import { motion } from "framer-motion";
import { ShieldCheck, Lock, Key, Fingerprint, CheckCircle2 } from "lucide-react";
import { Progress } from "@/components/ui/progress";

interface SecurityFactor {
  name: string;
  completed: boolean;
  weight: number;
  icon: typeof Lock;
}

const securityFactors: SecurityFactor[] = [
  { name: "Strong Password", completed: true, weight: 20, icon: Lock },
  { name: "2FA Enabled", completed: false, weight: 25, icon: Fingerprint },
  { name: "Backup Codes Saved", completed: false, weight: 15, icon: Key },
  { name: "Recent Activity Reviewed", completed: true, weight: 20, icon: CheckCircle2 },
  { name: "Secure Sessions Only", completed: true, weight: 20, icon: ShieldCheck },
];

export function SafetyScoreWidget() {
  const completedFactors = securityFactors.filter((f) => f.completed);
  const safetyScore = completedFactors.reduce((acc, f) => acc + f.weight, 0);

  const getScoreColor = (score: number) => {
    if (score >= 80) return "text-green-500";
    if (score >= 50) return "text-yellow-500";
    return "text-red-500";
  };

  const getScoreLabel = (score: number) => {
    if (score >= 80) return "Excellent";
    if (score >= 50) return "Good";
    return "Needs Improvement";
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.4 }}
      className="glass-card rounded-2xl p-6"
    >
      <div className="flex items-center gap-3 mb-6">
        <div className="p-2 rounded-xl bg-green-500/10">
          <ShieldCheck className="h-5 w-5 text-green-500" />
        </div>
        <div>
          <h3 className="font-semibold text-foreground">Safety Score</h3>
          <p className="text-sm text-muted-foreground">Your security progress</p>
        </div>
      </div>

      <div className="flex items-center justify-center mb-6">
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ delay: 0.5, type: "spring", stiffness: 200 }}
          className="relative"
        >
          <div className="w-28 h-28 rounded-full bg-gradient-to-br from-primary/20 to-primary/5 flex items-center justify-center">
            <div className="w-24 h-24 rounded-full bg-background flex flex-col items-center justify-center">
              <span className={`text-3xl font-bold ${getScoreColor(safetyScore)}`}>
                {safetyScore}
              </span>
              <span className="text-xs text-muted-foreground">
                {getScoreLabel(safetyScore)}
              </span>
            </div>
          </div>
        </motion.div>
      </div>

      <div className="mb-4">
        <div className="flex justify-between text-sm mb-2">
          <span className="text-muted-foreground">Progress</span>
          <span className="font-medium text-foreground">{safetyScore}%</span>
        </div>
        <Progress value={safetyScore} className="h-2" />
      </div>

      <div className="space-y-2">
        {securityFactors.map((factor, index) => {
          const FactorIcon = factor.icon;
          return (
            <motion.div
              key={factor.name}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.6 + index * 0.1 }}
              className={`flex items-center gap-3 p-2 rounded-lg transition-colors ${
                factor.completed
                  ? "bg-green-500/10"
                  : "bg-muted/30 hover:bg-muted/50"
              }`}
            >
              <FactorIcon
                className={`h-4 w-4 ${
                  factor.completed ? "text-green-500" : "text-muted-foreground"
                }`}
              />
              <span
                className={`text-sm flex-1 ${
                  factor.completed
                    ? "text-foreground"
                    : "text-muted-foreground"
                }`}
              >
                {factor.name}
              </span>
              {factor.completed ? (
                <CheckCircle2 className="h-4 w-4 text-green-500" />
              ) : (
                <span className="text-xs text-muted-foreground">
                  +{factor.weight}%
                </span>
              )}
            </motion.div>
          );
        })}
      </div>
    </motion.div>
  );
}
