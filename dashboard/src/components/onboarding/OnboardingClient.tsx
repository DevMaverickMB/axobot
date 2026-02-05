"use client"

import { useState, useEffect, useRef } from "react"
import { useSearchParams, useRouter } from "next/navigation"
import { motion } from "framer-motion"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { ArrowRight, MessageSquare, PaintBucket, Globe, Monitor, Code, Loader2, CheckCircle, AlertCircle } from "lucide-react"

const TENANT_ID = "11111111-1111-1111-1111-111111111111"
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

interface CrawlStatus {
    id: string
    status: "pending" | "processing" | "completed" | "failed"
    pages_crawled: number
    error_message?: string
}

export function OnboardingClient() {
    const searchParams = useSearchParams()
    const router = useRouter()
    const initialUrl = searchParams.get("url") || ""

    const [url, setUrl] = useState(initialUrl)
    const [loading, setLoading] = useState(false)
    const [iframeUrl, setIframeUrl] = useState("")
    const [crawlId, setCrawlId] = useState<string | null>(null)
    const [crawlStatus, setCrawlStatus] = useState<CrawlStatus | null>(null)
    const [crawlError, setCrawlError] = useState<string | null>(null)
    const [saving, setSaving] = useState(false)
    const [saveError, setSaveError] = useState<string | null>(null)
    const pollIntervalRef = useRef<NodeJS.Timeout | null>(null)

    // Bot Config State
    const [primaryColor, setPrimaryColor] = useState("#6366f1")
    const [welcomeMessage, setWelcomeMessage] = useState("Hi! How can I help you today?")
    const [botName, setBotName] = useState("Axobot")
    const [placeholder, setPlaceholder] = useState("Type a message...")

    const [step, setStep] = useState(1) // 1: URL/Train, 2: Customize, 3: Deploy

    // Cleanup polling on unmount
    useEffect(() => {
        return () => {
            if (pollIntervalRef.current) {
                clearInterval(pollIntervalRef.current)
            }
        }
    }, [])

    useEffect(() => {
        if (initialUrl) {
            handleLoadSite(initialUrl)
        }
    }, [initialUrl])

    // Poll crawl status
    useEffect(() => {
        if (crawlId && crawlStatus?.status !== "completed" && crawlStatus?.status !== "failed") {
            pollIntervalRef.current = setInterval(async () => {
                try {
                    const res = await fetch(
                        `${API_BASE}/v1/knowledge/sources/${crawlId}?tenant_id=${TENANT_ID}`
                    )
                    if (res.ok) {
                        const data = await res.json()
                        setCrawlStatus({
                            id: data.id,
                            status: data.status,
                            pages_crawled: data.metadata?.pages_crawled || 0,
                            error_message: data.metadata?.error_message,
                        })
                        if (data.status === "completed" || data.status === "failed") {
                            if (pollIntervalRef.current) {
                                clearInterval(pollIntervalRef.current)
                            }
                        }
                    }
                } catch (err) {
                    console.error("Failed to poll crawl status:", err)
                }
            }, 2000)
        }

        return () => {
            if (pollIntervalRef.current) {
                clearInterval(pollIntervalRef.current)
            }
        }
    }, [crawlId, crawlStatus?.status])

    const handleLoadSite = async (siteUrl: string) => {
        setLoading(true)
        setCrawlError(null)
        setCrawlStatus(null)
        setCrawlId(null)

        // Add protocol if missing
        let formattedUrl = siteUrl
        if (!formattedUrl.startsWith("http")) formattedUrl = `https://${formattedUrl}`

        // Set iframe to proxy for preview
        setIframeUrl(`/api/proxy?url=${encodeURIComponent(formattedUrl)}`)

        // Initiate crawl via backend API
        try {
            const res = await fetch(`${API_BASE}/v1/knowledge/crawl`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    tenant_id: TENANT_ID,
                    url: formattedUrl,
                    max_pages: 50,
                    max_depth: 3,
                }),
            })

            if (res.ok) {
                const data = await res.json()
                setCrawlId(data.source_id)
                setCrawlStatus({
                    id: data.source_id,
                    status: "pending",
                    pages_crawled: 0,
                })
            } else {
                const error = await res.json()
                setCrawlError(error.detail || "Failed to start crawl")
            }
        } catch (err) {
            console.error("Failed to initiate crawl:", err)
            setCrawlError("Failed to connect to server")
        } finally {
            setLoading(false)
        }
    }

    const handleSaveAndDeploy = async () => {
        setSaving(true)
        setSaveError(null)

        try {
            // Save widget configuration
            const res = await fetch(
                `${API_BASE}/v1/dashboard/widget-config?tenant_id=${TENANT_ID}`,
                {
                    method: "PUT",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        primary_color: primaryColor,
                        greeting: welcomeMessage,
                        bot_name: botName,
                        placeholder: placeholder,
                        position: "bottom-right",
                        enabled: true,
                        show_sources: true,
                        collect_feedback: true,
                    }),
                }
            )

            if (res.ok) {
                setStep(3)
            } else {
                const error = await res.json()
                setSaveError(error.detail || "Failed to save configuration")
            }
        } catch (err) {
            console.error("Failed to save widget config:", err)
            setSaveError("Failed to connect to server")
        } finally {
            setSaving(false)
        }
    }

    const canProceedToStep2 = crawlStatus?.status === "completed" || crawlStatus?.status === "processing"
    const isTraining = crawlStatus?.status === "pending" || crawlStatus?.status === "processing"

    return (
        <div className="flex h-screen w-full bg-background overflow-hidden relative">

            {/* --- LEFT SIDEBAR (Controls) --- */}
            <motion.div
                initial={{ x: -50, opacity: 0 }}
                animate={{ x: 0, opacity: 1 }}
                className="w-[400px] border-r border-border bg-card/80 backdrop-blur-md z-20 flex flex-col shadow-2xl"
            >
                <div className="p-6 border-b border-border/50">
                    <h2 className="text-xl font-bold bg-gradient-to-r from-primary to-purple-500 bg-clip-text text-transparent">
                        Axobot Setup
                    </h2>
                    <div className="flex items-center gap-2 mt-4 text-sm text-muted-foreground">
                        <span className={step >= 1 ? "text-primary font-medium" : ""}>1. Train</span>
                        <span className="text-border">/</span>
                        <span className={step >= 2 ? "text-primary font-medium" : ""}>2. Style</span>
                        <span className="text-border">/</span>
                        <span className={step >= 3 ? "text-primary font-medium" : ""}>3. Deploy</span>
                    </div>
                </div>

                <div className="flex-1 overflow-y-auto p-6 space-y-8">

                    {/* Step 1: Source */}
                    <div className={`space-y-4 ${step !== 1 && 'opacity-50 pointer-events-none'}`}>
                        <div className="flex items-center gap-2 font-medium text-foreground">
                            <Globe className="w-4 h-4 text-primary" />
                            <h3>Website Source</h3>
                        </div>
                        <div className="flex gap-2">
                            <Input
                                value={url}
                                onChange={(e) => setUrl(e.target.value)}
                                placeholder="https://example.com"
                                disabled={loading || isTraining}
                            />
                            <Button
                                size="icon"
                                onClick={() => handleLoadSite(url)}
                                variant="secondary"
                                disabled={loading || isTraining || !url}
                            >
                                {loading ? (
                                    <Loader2 className="w-4 h-4 animate-spin" />
                                ) : (
                                    <ArrowRight className="w-4 h-4" />
                                )}
                            </Button>
                        </div>

                        {/* Crawl Status */}
                        {crawlStatus && (
                            <div className="space-y-2">
                                <div className="flex items-center gap-2">
                                    {crawlStatus.status === "pending" && (
                                        <>
                                            <Loader2 className="w-4 h-4 animate-spin text-yellow-500" />
                                            <span className="text-xs text-yellow-500">Queued for crawling...</span>
                                        </>
                                    )}
                                    {crawlStatus.status === "processing" && (
                                        <>
                                            <Loader2 className="w-4 h-4 animate-spin text-primary" />
                                            <span className="text-xs text-primary">
                                                Crawling... {crawlStatus.pages_crawled} pages processed
                                            </span>
                                        </>
                                    )}
                                    {crawlStatus.status === "completed" && (
                                        <>
                                            <CheckCircle className="w-4 h-4 text-green-500" />
                                            <span className="text-xs text-green-500">
                                                Training complete! {crawlStatus.pages_crawled} pages indexed
                                            </span>
                                        </>
                                    )}
                                    {crawlStatus.status === "failed" && (
                                        <>
                                            <AlertCircle className="w-4 h-4 text-red-500" />
                                            <span className="text-xs text-red-500">
                                                {crawlStatus.error_message || "Crawl failed"}
                                            </span>
                                        </>
                                    )}
                                </div>
                                {isTraining && (
                                    <div className="w-full bg-secondary rounded-full h-1.5">
                                        <div
                                            className="bg-primary h-1.5 rounded-full transition-all duration-500"
                                            style={{ width: crawlStatus.status === "processing" ? "60%" : "20%" }}
                                        />
                                    </div>
                                )}
                            </div>
                        )}

                        {crawlError && (
                            <div className="flex items-center gap-2 text-xs text-red-500">
                                <AlertCircle className="w-4 h-4" />
                                {crawlError}
                            </div>
                        )}
                    </div>

                    <div className="h-px bg-border/50" />

                    {/* Step 2: Customization */}
                    <div className={`space-y-6 ${step !== 2 && step !== 3 && 'opacity-50 grayscale pointer-events-none'}`}>
                        <div className="flex items-center gap-2 font-medium text-foreground">
                            <PaintBucket className="w-4 h-4 text-primary" />
                            <h3>Appearance</h3>
                        </div>

                        <div className="space-y-2">
                            <label className="text-xs text-muted-foreground">Primary Color</label>
                            <div className="flex gap-2 flex-wrap">
                                {['#6366f1', '#ec4899', '#10b981', '#f59e0b', '#3b82f6', '#000000'].map((c) => (
                                    <button
                                        key={c}
                                        onClick={() => setPrimaryColor(c)}
                                        className={`w-8 h-8 rounded-full border-2 transition-all ${primaryColor === c ? 'border-foreground scale-110' : 'border-transparent'}`}
                                        style={{ backgroundColor: c }}
                                    />
                                ))}
                                <input
                                    type="color"
                                    value={primaryColor}
                                    onChange={(e) => setPrimaryColor(e.target.value)}
                                    className="w-8 h-8 rounded-full overflow-hidden border-none p-0 cursor-pointer"
                                />
                            </div>
                        </div>

                        <div className="space-y-2">
                            <label className="text-xs text-muted-foreground">Bot Name</label>
                            <Input
                                value={botName}
                                onChange={(e) => setBotName(e.target.value)}
                                placeholder="Axobot"
                            />
                        </div>

                        <div className="space-y-2">
                            <label className="text-xs text-muted-foreground">Welcome Message</label>
                            <Input
                                value={welcomeMessage}
                                onChange={(e) => setWelcomeMessage(e.target.value)}
                                placeholder="Hi! How can I help you today?"
                            />
                        </div>

                        <div className="space-y-2">
                            <label className="text-xs text-muted-foreground">Input Placeholder</label>
                            <Input
                                value={placeholder}
                                onChange={(e) => setPlaceholder(e.target.value)}
                                placeholder="Type a message..."
                            />
                        </div>

                        {saveError && (
                            <div className="flex items-center gap-2 text-xs text-red-500">
                                <AlertCircle className="w-4 h-4" />
                                {saveError}
                            </div>
                        )}
                    </div>
                </div>

                <div className="p-6 border-t border-border/50">
                    {step === 1 && (
                        <Button
                            className="w-full"
                            size="lg"
                            onClick={() => setStep(2)}
                            disabled={loading || !canProceedToStep2}
                        >
                            {isTraining ? (
                                <>
                                    <Loader2 className="mr-2 w-4 h-4 animate-spin" />
                                    Training...
                                </>
                            ) : (
                                <>
                                    Next: Customize <ArrowRight className="ml-2 w-4 h-4" />
                                </>
                            )}
                        </Button>
                    )}
                    {step === 2 && (
                        <Button
                            className="w-full"
                            size="lg"
                            onClick={handleSaveAndDeploy}
                            disabled={saving}
                        >
                            {saving ? (
                                <>
                                    <Loader2 className="mr-2 w-4 h-4 animate-spin" />
                                    Saving...
                                </>
                            ) : (
                                <>
                                    Save & Deploy <Code className="ml-2 w-4 h-4" />
                                </>
                            )}
                        </Button>
                    )}
                    {step === 3 && (
                        <div className="space-y-3">
                            <div className="flex items-center gap-2 text-green-500 justify-center">
                                <CheckCircle className="w-5 h-5" />
                                <span className="font-medium">Bot Created Successfully!</span>
                            </div>
                            <Button
                                className="w-full"
                                size="lg"
                                variant="outline"
                                onClick={() => router.push("/dashboard")}
                            >
                                Go to Dashboard <ArrowRight className="ml-2 w-4 h-4" />
                            </Button>
                        </div>
                    )}
                </div>

            </motion.div>

            {/* --- RIGHT PREVIEW AREA --- */}
            <div className="flex-1 relative bg-secondary/20">

                {/* The Magic Mirror Iframe */}
                {iframeUrl ? (
                    <iframe
                        src={iframeUrl}
                        className="w-full h-full border-none"
                        title="Website Preview"
                        sandbox="allow-scripts allow-same-origin allow-forms"
                    />
                ) : (
                    <div className="absolute inset-0 flex flex-col items-center justify-center text-muted-foreground">
                        <Monitor className="w-16 h-16 mb-4 opacity-20" />
                        <p>Enter a URL to see the live preview</p>
                    </div>
                )}

                {/* --- THE AXOBOT WIDGET OVERLAY --- */}
                {/* We absolutely position this ON TOP of the iframe to simulate injection */}
                <motion.div
                    className="absolute bottom-6 right-6 z-30"
                    initial={{ y: 20, opacity: 0 }}
                    animate={{ y: 0, opacity: 1 }}
                    transition={{ duration: 0.5 }}
                >
                    {/* Chat Window (Open State - simplified for visual) */}
                    <div className="mb-4 w-80 bg-background rounded-2xl shadow-2xl border border-border overflow-hidden">
                        <div className="p-4 text-white flex items-center gap-3" style={{ backgroundColor: primaryColor }}>
                            <div className="w-8 h-8 rounded-full bg-white/20 flex items-center justify-center">
                                <span className="text-xs font-bold">{botName.charAt(0).toUpperCase()}</span>
                            </div>
                            <div>
                                <h4 className="font-bold text-sm">{botName}</h4>
                                <p className="text-[10px] opacity-80">Online</p>
                            </div>
                        </div>
                        <div className="h-64 bg-card p-4 overflow-y-auto flex flex-col gap-3">
                            <div className="bg-secondary/50 p-3 rounded-2xl rounded-tl-none max-w-[85%] text-sm">
                                {welcomeMessage}
                            </div>
                        </div>
                        <div className="p-3 border-t border-border">
                            <Input placeholder={placeholder} className="h-9 text-xs" readOnly />
                        </div>
                    </div>

                    {/* Launcher Button */}
                    <div
                        className="w-14 h-14 rounded-full shadow-lg flex items-center justify-center text-white cursor-pointer ml-auto hover:scale-105 transition-transform"
                        style={{ backgroundColor: primaryColor }}
                    >
                        <MessageSquare className="w-7 h-7" />
                    </div>
                </motion.div>

            </div>
        </div>
    )
}
