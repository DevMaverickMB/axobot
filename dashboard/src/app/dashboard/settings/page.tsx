"use client"

import { useEffect, useState } from "react"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  Settings,
  Palette,
  MessageSquare,
  Globe,
  Code,
  Save,
  Loader2,
  CheckCircle,
  Copy,
  Eye,
  EyeOff,
} from "lucide-react"
import { cn } from "@/lib/utils"

const TENANT_ID = "11111111-1111-1111-1111-111111111111"
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

interface WidgetConfig {
  primary_color: string
  secondary_color: string
  position: string
  avatar_url: string | null
  bot_name: string
  greeting: string
  placeholder: string
  system_prompt: string | null
  language: string
  enabled: boolean
  show_sources: boolean
  collect_feedback: boolean
}

const colorPresets = [
  "#6366f1", // Indigo
  "#ec4899", // Pink
  "#10b981", // Emerald
  "#f59e0b", // Amber
  "#3b82f6", // Blue
  "#8b5cf6", // Purple
  "#ef4444", // Red
  "#000000", // Black
]

const positionOptions = [
  { value: "bottom-right", label: "Bottom Right" },
  { value: "bottom-left", label: "Bottom Left" },
]

const languageOptions = [
  { value: "en", label: "English" },
  { value: "es", label: "Spanish" },
  { value: "fr", label: "French" },
  { value: "de", label: "German" },
]

export default function SettingsPage() {
  const [config, setConfig] = useState<WidgetConfig | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [copied, setCopied] = useState(false)
  const [showPreview, setShowPreview] = useState(true)

  useEffect(() => {
    fetchConfig()
  }, [])

  async function fetchConfig() {
    setLoading(true)
    try {
      const res = await fetch(`${API_BASE}/v1/dashboard/widget-config?tenant_id=${TENANT_ID}`)
      if (res.ok) {
        const json = await res.json()
        setConfig(json)
      }
    } catch (err) {
      console.error("Failed to fetch config:", err)
    } finally {
      setLoading(false)
    }
  }

  async function saveConfig() {
    if (!config) return
    setSaving(true)
    try {
      const res = await fetch(`${API_BASE}/v1/dashboard/widget-config?tenant_id=${TENANT_ID}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      })
      if (res.ok) {
        setSaved(true)
        setTimeout(() => setSaved(false), 3000)
      }
    } catch (err) {
      console.error("Failed to save config:", err)
    } finally {
      setSaving(false)
    }
  }

  function updateConfig(updates: Partial<WidgetConfig>) {
    if (!config) return
    setConfig({ ...config, ...updates })
  }

  function copyEmbedCode() {
    const code = `<script>
  (function(w, d, id) {
    w.AxoBot = w.AxoBot || {};
    w.AxoBot.init = function(opts) { w.AxoBot._opts = opts; };
    var s = d.createElement('script');
    s.id = id; s.async = true;
    s.src = "${typeof window !== 'undefined' ? window.location.origin : ''}/widget/loader.js";
    d.head.appendChild(s);
  })(window, document, 'axobot-loader');

  AxoBot.init({
    tenantId: "${TENANT_ID}",
    primaryColor: "${config?.primary_color || '#6366f1'}",
    position: "${config?.position || 'bottom-right'}",
    greeting: "${config?.greeting || 'Hi! How can I help you today?'}"
  });
</script>`
    navigator.clipboard.writeText(code)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    )
  }

  if (!config) {
    return (
      <div className="text-center py-12">
        <p className="text-muted-foreground">Failed to load widget configuration</p>
        <Button onClick={fetchConfig} className="mt-4">Retry</Button>
      </div>
    )
  }

  return (
    <div className="flex gap-6">
      {/* Settings Panel */}
      <div className="flex-1 space-y-6 max-w-2xl">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold">Widget Settings</h2>
            <p className="text-muted-foreground">Customize your AI assistant widget</p>
          </div>
          <Button onClick={saveConfig} disabled={saving}>
            {saving ? (
              <Loader2 className="h-4 w-4 animate-spin mr-2" />
            ) : saved ? (
              <CheckCircle className="h-4 w-4 mr-2 text-green-500" />
            ) : (
              <Save className="h-4 w-4 mr-2" />
            )}
            {saved ? "Saved!" : "Save Changes"}
          </Button>
        </div>

        {/* Appearance */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <Palette className="h-5 w-5" />
              Appearance
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Primary Color */}
            <div className="space-y-2">
              <label className="text-sm font-medium">Primary Color</label>
              <div className="flex gap-2 flex-wrap">
                {colorPresets.map((color) => (
                  <button
                    key={color}
                    onClick={() => updateConfig({ primary_color: color })}
                    className={cn(
                      "w-10 h-10 rounded-lg border-2 transition-all",
                      config.primary_color === color ? "border-foreground scale-110" : "border-transparent"
                    )}
                    style={{ backgroundColor: color }}
                  />
                ))}
                <input
                  type="color"
                  value={config.primary_color}
                  onChange={(e) => updateConfig({ primary_color: e.target.value })}
                  className="w-10 h-10 rounded-lg overflow-hidden border-none p-0 cursor-pointer"
                />
              </div>
            </div>

            {/* Position */}
            <div className="space-y-2">
              <label className="text-sm font-medium">Widget Position</label>
              <div className="flex gap-2">
                {positionOptions.map((opt) => (
                  <Button
                    key={opt.value}
                    variant={config.position === opt.value ? "default" : "outline"}
                    size="sm"
                    onClick={() => updateConfig({ position: opt.value })}
                  >
                    {opt.label}
                  </Button>
                ))}
              </div>
            </div>

            {/* Bot Name */}
            <div className="space-y-2">
              <label className="text-sm font-medium">Bot Name</label>
              <Input
                value={config.bot_name}
                onChange={(e) => updateConfig({ bot_name: e.target.value })}
                placeholder="AI Assistant"
              />
            </div>

            {/* Avatar URL */}
            <div className="space-y-2">
              <label className="text-sm font-medium">Avatar URL (optional)</label>
              <Input
                value={config.avatar_url || ""}
                onChange={(e) => updateConfig({ avatar_url: e.target.value || null })}
                placeholder="https://example.com/avatar.png"
              />
            </div>
          </CardContent>
        </Card>

        {/* Content */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <MessageSquare className="h-5 w-5" />
              Content
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Greeting */}
            <div className="space-y-2">
              <label className="text-sm font-medium">Welcome Message</label>
              <Input
                value={config.greeting}
                onChange={(e) => updateConfig({ greeting: e.target.value })}
                placeholder="Hi! How can I help you today?"
              />
            </div>

            {/* Placeholder */}
            <div className="space-y-2">
              <label className="text-sm font-medium">Input Placeholder</label>
              <Input
                value={config.placeholder}
                onChange={(e) => updateConfig({ placeholder: e.target.value })}
                placeholder="Type your message..."
              />
            </div>

            {/* System Prompt */}
            <div className="space-y-2">
              <label className="text-sm font-medium">System Prompt (optional)</label>
              <textarea
                value={config.system_prompt || ""}
                onChange={(e) => updateConfig({ system_prompt: e.target.value || null })}
                placeholder="Custom instructions for the AI..."
                className="w-full h-32 px-3 py-2 text-sm rounded-md border border-input bg-background resize-none"
              />
              <p className="text-xs text-muted-foreground">
                Override the default AI behavior with custom instructions
              </p>
            </div>

            {/* Language */}
            <div className="space-y-2">
              <label className="text-sm font-medium">Language</label>
              <select
                value={config.language}
                onChange={(e) => updateConfig({ language: e.target.value })}
                className="w-full h-10 px-3 rounded-md border border-input bg-background text-sm"
              >
                {languageOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </select>
            </div>
          </CardContent>
        </Card>

        {/* Behavior */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <Settings className="h-5 w-5" />
              Behavior
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <label className="flex items-center justify-between">
              <div>
                <p className="font-medium">Widget Enabled</p>
                <p className="text-sm text-muted-foreground">Show the chat widget on your website</p>
              </div>
              <input
                type="checkbox"
                checked={config.enabled}
                onChange={(e) => updateConfig({ enabled: e.target.checked })}
                className="w-5 h-5"
              />
            </label>

            <label className="flex items-center justify-between">
              <div>
                <p className="font-medium">Show Sources</p>
                <p className="text-sm text-muted-foreground">Display source citations in responses</p>
              </div>
              <input
                type="checkbox"
                checked={config.show_sources}
                onChange={(e) => updateConfig({ show_sources: e.target.checked })}
                className="w-5 h-5"
              />
            </label>

            <label className="flex items-center justify-between">
              <div>
                <p className="font-medium">Collect Feedback</p>
                <p className="text-sm text-muted-foreground">Allow users to rate responses</p>
              </div>
              <input
                type="checkbox"
                checked={config.collect_feedback}
                onChange={(e) => updateConfig({ collect_feedback: e.target.checked })}
                className="w-5 h-5"
              />
            </label>
          </CardContent>
        </Card>

        {/* Embed Code */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <Code className="h-5 w-5" />
              Embed Code
            </CardTitle>
            <CardDescription>
              Add this script to your website to display the chat widget
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="relative">
              <pre className="p-4 bg-secondary rounded-lg text-xs overflow-x-auto">
{`<script>
  (function(w, d, id) {
    w.AxoBot = w.AxoBot || {};
    w.AxoBot.init = function(opts) { w.AxoBot._opts = opts; };
    var s = d.createElement('script');
    s.id = id; s.async = true;
    s.src = "YOUR_WIDGET_URL/loader.js";
    d.head.appendChild(s);
  })(window, document, 'axobot-loader');

  AxoBot.init({
    tenantId: "${TENANT_ID}"
  });
</script>`}
              </pre>
              <Button
                variant="outline"
                size="sm"
                className="absolute top-2 right-2"
                onClick={copyEmbedCode}
              >
                {copied ? <CheckCircle className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Preview Panel */}
      <div className="w-96 sticky top-6">
        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between">
              <CardTitle className="text-lg">Preview</CardTitle>
              <Button
                variant="ghost"
                size="icon"
                onClick={() => setShowPreview(!showPreview)}
              >
                {showPreview ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </Button>
            </div>
          </CardHeader>
          {showPreview && (
            <CardContent>
              <div className="relative bg-secondary/30 rounded-lg h-[500px] overflow-hidden">
                {/* Mock website background */}
                <div className="absolute inset-0 p-4 opacity-30">
                  <div className="h-4 w-24 bg-secondary rounded mb-2" />
                  <div className="h-3 w-full bg-secondary rounded mb-1" />
                  <div className="h-3 w-3/4 bg-secondary rounded mb-4" />
                  <div className="h-3 w-full bg-secondary rounded mb-1" />
                  <div className="h-3 w-5/6 bg-secondary rounded" />
                </div>

                {/* Widget preview */}
                <div
                  className={cn(
                    "absolute bottom-4",
                    config.position === "bottom-right" ? "right-4" : "left-4"
                  )}
                >
                  {/* Chat window */}
                  <div className="mb-3 w-72 bg-background rounded-2xl shadow-2xl border overflow-hidden">
                    <div
                      className="p-3 text-white flex items-center gap-3"
                      style={{ backgroundColor: config.primary_color }}
                    >
                      <div className="w-8 h-8 rounded-full bg-white/20 flex items-center justify-center">
                        <span className="text-xs font-bold">AI</span>
                      </div>
                      <div>
                        <p className="font-bold text-sm">{config.bot_name}</p>
                        <p className="text-[10px] opacity-80">Online</p>
                      </div>
                    </div>
                    <div className="h-48 p-3 bg-card">
                      <div className="bg-secondary/50 p-3 rounded-2xl rounded-tl-none max-w-[85%] text-sm">
                        {config.greeting}
                      </div>
                    </div>
                    <div className="p-3 border-t">
                      <Input
                        placeholder={config.placeholder}
                        className="h-9 text-xs"
                        disabled
                      />
                    </div>
                  </div>

                  {/* Launcher */}
                  <div
                    className={cn(
                      "w-12 h-12 rounded-full shadow-lg flex items-center justify-center text-white",
                      config.position === "bottom-right" ? "ml-auto" : "mr-auto"
                    )}
                    style={{ backgroundColor: config.primary_color }}
                  >
                    <MessageSquare className="w-6 h-6" />
                  </div>
                </div>
              </div>
            </CardContent>
          )}
        </Card>
      </div>
    </div>
  )
}
