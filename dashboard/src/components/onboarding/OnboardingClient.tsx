"use client"

import { useState, useEffect } from "react"
import { useSearchParams } from "next/navigation"
import { motion } from "framer-motion"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { ArrowRight, MessageSquare, PaintBucket, Globe, Monitor, Code } from "lucide-react"

export function OnboardingClient() {
    const searchParams = useSearchParams()
    const initialUrl = searchParams.get("url") || ""

    const [url, setUrl] = useState(initialUrl)
    const [loading, setLoading] = useState(false)
    const [iframeUrl, setIframeUrl] = useState("")

    // Bot Config State
    const [primaryColor, setPrimaryColor] = useState("#6366f1")
    const [welcomeMessage, setWelcomeMessage] = useState("Hi! How can I help you today?")

    const [step, setStep] = useState(1) // 1: URL/Train, 2: Customize, 3: Deploy

    useEffect(() => {
        if (initialUrl) {
            handleLoadSite(initialUrl)
        }
    }, [initialUrl])

    const handleLoadSite = (siteUrl: string) => {
        setLoading(true)
        // Add protocol if missing
        let formattedUrl = siteUrl
        if (!formattedUrl.startsWith("http")) formattedUrl = `https://${formattedUrl}`

        // Set iframe to proxy
        setIframeUrl(`/api/proxy?url=${encodeURIComponent(formattedUrl)}`)

        // Simulate training delay
        setTimeout(() => setLoading(false), 1500)
    }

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
                            />
                            <Button size="icon" onClick={() => handleLoadSite(url)} variant="secondary">
                                <ArrowRight className="w-4 h-4" />
                            </Button>
                        </div>
                        {loading && <p className="text-xs text-primary animate-pulse">Analyzing website content...</p>}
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
                            <label className="text-xs text-muted-foreground">Welcome Message</label>
                            <Input
                                value={welcomeMessage}
                                onChange={(e) => setWelcomeMessage(e.target.value)}
                            />
                        </div>
                    </div>
                </div>

                <div className="p-6 border-t border-border/50">
                    {step === 1 && (
                        <Button className="w-full" size="lg" onClick={() => setStep(2)} disabled={loading || !iframeUrl}>
                            Next: Customize <ArrowRight className="ml-2 w-4 h-4" />
                        </Button>
                    )}
                    {step === 2 && (
                        <Button className="w-full" size="lg" onClick={() => setStep(3)}>
                            Save & Deploy <Code className="ml-2 w-4 h-4" />
                        </Button>
                    )}
                    {step === 3 && (
                        <Button className="w-full variant-success" size="lg" disabled>
                            Bot Created! (Check Dashboard)
                        </Button>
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
                                <span className="text-xs font-bold">AI</span>
                            </div>
                            <div>
                                <h4 className="font-bold text-sm">Axobot</h4>
                                <p className="text-[10px] opacity-80">Online</p>
                            </div>
                        </div>
                        <div className="h-64 bg-card p-4 overflow-y-auto flex flex-col gap-3">
                            <div className="bg-secondary/50 p-3 rounded-2xl rounded-tl-none max-w-[85%] text-sm">
                                {welcomeMessage}
                            </div>
                        </div>
                        <div className="p-3 border-t border-border">
                            <Input placeholder="Type a message..." className="h-9 text-xs" />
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
