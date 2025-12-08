import { useState } from "react";
import { motion } from "framer-motion";
import { Key, Bell, Shield, Clock, Copy, Check, ExternalLink } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Navbar } from "@/components/layout/Navbar";
import { toast } from "sonner";
import { formatTimestamp } from "@/lib/formatters";

interface SigningKey {
  kid: string;
  algorithm: string;
  created_at: string;
  fingerprint: string;
}

// Mock data
const mockSigningKeys: SigningKey[] = [
  {
    kid: "key-001",
    algorithm: "ES256",
    created_at: new Date(Date.now() - 30 * 24 * 3600000).toISOString(),
    fingerprint: "SHA256:abc123def456ghi789jkl012mno345pqr678stu901",
  },
  {
    kid: "key-002",
    algorithm: "ES256",
    created_at: new Date(Date.now() - 7 * 24 * 3600000).toISOString(),
    fingerprint: "SHA256:xyz789abc123def456ghi789jkl012mno345pqr678",
  },
];

const mockParams = {
  dh_group: "FFDHE3072",
  p_bits: 3072,
  hash_algorithm: "SHA-256",
  token_ttl: 3600,
  reconstruction_ttl: 60,
};

export default function Settings() {
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [notifications, setNotifications] = useState({
    email_on_verify: true,
    email_on_decrypt: true,
    email_on_expire: false,
  });

  const handleCopy = async (text: string, keyId: string) => {
    await navigator.clipboard.writeText(text);
    setCopiedKey(keyId);
    toast.success("Copied to clipboard");
    setTimeout(() => setCopiedKey(null), 2000);
  };

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="container mx-auto px-4 pt-24 pb-12">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="max-w-4xl mx-auto"
        >
          <div className="mb-8">
            <h1 className="text-3xl font-bold mb-2">Settings</h1>
            <p className="text-muted-foreground">
              View public keys, configure notifications, and manage preferences
            </p>
          </div>

          <Tabs defaultValue="keys" className="w-full">
            <TabsList className="w-full justify-start glass">
              <TabsTrigger value="keys">Signing Keys</TabsTrigger>
              <TabsTrigger value="params">Public Parameters</TabsTrigger>
              <TabsTrigger value="notifications">Notifications</TabsTrigger>
            </TabsList>

            <TabsContent value="keys" className="mt-6 space-y-4">
              <div className="glass rounded-xl p-6">
                <div className="flex items-center gap-2 mb-4">
                  <Key className="h-5 w-5 text-primary" />
                  <h2 className="font-semibold">Server Signing Keys</h2>
                </div>
                <p className="text-sm text-muted-foreground mb-6">
                  These are the public keys used by the server to sign OOB tokens. 
                  You can use these to verify token signatures independently.
                </p>

                <div className="space-y-4">
                  {mockSigningKeys.map((key) => (
                    <motion.div
                      key={key.kid}
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      className="p-4 bg-muted/30 rounded-lg border border-border/50"
                    >
                      <div className="flex items-start justify-between gap-4">
                        <div className="space-y-2 flex-1">
                          <div className="flex items-center gap-2">
                            <code className="text-sm font-mono font-medium">{key.kid}</code>
                            <span className="text-xs bg-primary/10 text-primary px-2 py-0.5 rounded">
                              {key.algorithm}
                            </span>
                          </div>
                          <div className="flex items-center gap-2 text-xs text-muted-foreground">
                            <Clock className="h-3 w-3" />
                            Created: {formatTimestamp(key.created_at, "short")}
                          </div>
                          <code className="text-xs font-mono text-muted-foreground break-all">
                            {key.fingerprint}
                          </code>
                        </div>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => handleCopy(key.fingerprint, key.kid)}
                        >
                          {copiedKey === key.kid ? (
                            <Check className="h-4 w-4 text-green-500" />
                          ) : (
                            <Copy className="h-4 w-4" />
                          )}
                        </Button>
                      </div>
                    </motion.div>
                  ))}
                </div>
              </div>
            </TabsContent>

            <TabsContent value="params" className="mt-6">
              <div className="glass rounded-xl p-6">
                <div className="flex items-center gap-2 mb-4">
                  <Shield className="h-5 w-5 text-primary" />
                  <h2 className="font-semibold">Public Parameters</h2>
                </div>
                <p className="text-sm text-muted-foreground mb-6">
                  Cryptographic parameters used for Diffie-Hellman key exchange and token generation.
                </p>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="p-4 bg-muted/30 rounded-lg">
                    <span className="text-xs text-muted-foreground">DH Group</span>
                    <p className="font-mono font-medium">{mockParams.dh_group}</p>
                  </div>
                  <div className="p-4 bg-muted/30 rounded-lg">
                    <span className="text-xs text-muted-foreground">Prime Size</span>
                    <p className="font-mono font-medium">{mockParams.p_bits} bits</p>
                  </div>
                  <div className="p-4 bg-muted/30 rounded-lg">
                    <span className="text-xs text-muted-foreground">Hash Algorithm</span>
                    <p className="font-mono font-medium">{mockParams.hash_algorithm}</p>
                  </div>
                  <div className="p-4 bg-muted/30 rounded-lg">
                    <span className="text-xs text-muted-foreground">Token TTL</span>
                    <p className="font-mono font-medium">{mockParams.token_ttl / 60} minutes</p>
                  </div>
                  <div className="p-4 bg-muted/30 rounded-lg">
                    <span className="text-xs text-muted-foreground">Reconstruction TTL</span>
                    <p className="font-mono font-medium">{mockParams.reconstruction_ttl} seconds</p>
                  </div>
                </div>

                <div className="mt-6 p-4 bg-primary/5 rounded-lg border border-primary/10">
                  <p className="text-sm flex items-center gap-2">
                    <ExternalLink className="h-4 w-4 text-primary" />
                    <span className="text-muted-foreground">
                      For full parameter specifications, see the 
                      <a href="#" className="text-primary hover:underline ml-1">RFC 7919 documentation</a>
                    </span>
                  </p>
                </div>
              </div>
            </TabsContent>

            <TabsContent value="notifications" className="mt-6">
              <div className="glass rounded-xl p-6">
                <div className="flex items-center gap-2 mb-4">
                  <Bell className="h-5 w-5 text-primary" />
                  <h2 className="font-semibold">Notification Preferences</h2>
                </div>
                <p className="text-sm text-muted-foreground mb-6">
                  Configure when you receive email notifications about your sessions.
                </p>

                <div className="space-y-4">
                  <div className="flex items-center justify-between p-4 bg-muted/30 rounded-lg">
                    <div>
                      <Label htmlFor="notify-verify" className="font-medium">Token Verification</Label>
                      <p className="text-sm text-muted-foreground">
                        Notify when a recipient verifies their OOB token
                      </p>
                    </div>
                    <Switch
                      id="notify-verify"
                      checked={notifications.email_on_verify}
                      onCheckedChange={(checked) => 
                        setNotifications(prev => ({ ...prev, email_on_verify: checked }))
                      }
                    />
                  </div>

                  <div className="flex items-center justify-between p-4 bg-muted/30 rounded-lg">
                    <div>
                      <Label htmlFor="notify-decrypt" className="font-medium">File Decryption</Label>
                      <p className="text-sm text-muted-foreground">
                        Notify when a file is successfully decrypted
                      </p>
                    </div>
                    <Switch
                      id="notify-decrypt"
                      checked={notifications.email_on_decrypt}
                      onCheckedChange={(checked) => 
                        setNotifications(prev => ({ ...prev, email_on_decrypt: checked }))
                      }
                    />
                  </div>

                  <div className="flex items-center justify-between p-4 bg-muted/30 rounded-lg">
                    <div>
                      <Label htmlFor="notify-expire" className="font-medium">Session Expiry</Label>
                      <p className="text-sm text-muted-foreground">
                        Notify before a session is about to expire
                      </p>
                    </div>
                    <Switch
                      id="notify-expire"
                      checked={notifications.email_on_expire}
                      onCheckedChange={(checked) => 
                        setNotifications(prev => ({ ...prev, email_on_expire: checked }))
                      }
                    />
                  </div>
                </div>

                <div className="mt-6">
                  <Button onClick={() => toast.success("Preferences saved")}>
                    Save Preferences
                  </Button>
                </div>
              </div>
            </TabsContent>
          </Tabs>
        </motion.div>
      </main>
    </div>
  );
}
