"use client"

import { useState } from "react"
import { motion } from "framer-motion"
import { ArrowRight, Sparkles, Globe } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { useRouter } from "next/navigation"

export function Hero() {
    const [url, setUrl] = useState("")
    const router = useRouter()

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault()
        if (!url) return
        // Encode URL for safe passing
        const encodedUrl = encodeURIComponent(url)
        router.push(`/dashboard/onboarding?url=${encodedUrl}`)
    }

    return (
        <div className="relative overflow-hidden min-h-[90vh] flex flex-col items-center justify-center pt-16 md:pt-24">
            {/* Background Gradients */}
            <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[1000px] h-[600px] bg-primary/20 blur-[120px] rounded-full pointer-events-none" />
            <div className="absolute bottom-0 right-0 w-[800px] h-[600px] bg-purple-500/10 blur-[100px] rounded-full pointer-events-none" />

            <motion.div
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.8, ease: "easeOut" }}
                className="text-center z-10 max-w-4xl px-4"
            >
                <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-secondary/50 border border-secondary mb-6 backdrop-blur-sm">
                    <Sparkles className="w-4 h-4 text-primary" />
                    <span className="text-sm font-medium text-secondary-foreground">AI-Powered Customer Support</span>
                </div>

                <h1 className="text-5xl md:text-7xl font-bold tracking-tight mb-6 bg-clip-text text-transparent bg-gradient-to-r from-foreground to-foreground/70">
                    Build an AI Agent <br />
                    <span className="text-primary">in seconds.</span>
                </h1>

                <p className="text-xl text-muted-foreground mb-10 max-w-2xl mx-auto leading-relaxed">
                    Enter your website URL and we'll train a custom AI chatbot on your content instantly. No coding required.
                </p>

                <motion.form
                    onSubmit={handleSubmit}
                    className="relative max-w-lg mx-auto flex flex-col md:flex-row gap-3 p-2 rounded-2xl md:rounded-full border border-border/50 bg-background/50 backdrop-blur-xl shadow-2xl"
                    whileHover={{ scale: 1.01 }}
                    transition={{ duration: 0.2 }}
                >
                    <div className="flex-1 flex items-center pl-4 pr-2">
                        <Globe className="w-5 h-5 text-muted-foreground mr-3" />
                        <Input
                            type="url"
                            placeholder="https://yourwebsite.com"
                            className="border-none shadow-none bg-transparent focus-visible:ring-0 h-12 text-base"
                            value={url}
                            onChange={(e) => setUrl(e.target.value)}
                            required
                        />
                    </div>
                    <Button size="lg" variant="premium" className="rounded-xl md:rounded-full px-8 h-12 text-base">
                        Build My Bot <ArrowRight className="ml-2 w-4 h-4" />
                    </Button>
                </motion.form>

                <div className="mt-12 flex items-center justify-center gap-8 text-sm text-muted-foreground">
                    <div className="flex items-center gap-2">
                        <div className="w-2 h-2 rounded-full bg-green-500" />
                        <span>No credit card required</span>
                    </div>
                    <div className="flex items-center gap-2">
                        <div className="w-2 h-2 rounded-full bg-blue-500" />
                        <span>Instant crawl</span>
                    </div>
                </div>
            </motion.div>

            {/* Hero Visual Mockup */}
            <motion.div
                initial={{ opacity: 0, y: 100, rotateX: 20 }}
                animate={{ opacity: 1, y: 0, rotateX: 0 }}
                transition={{ delay: 0.4, duration: 1, ease: "easeOut" }}
                className="mt-20 relative w-full max-w-5xl px-4 z-10 perspective-1000"
            >
                <div className="rounded-xl border border-border/50 bg-background/40 backdrop-blur-md shadow-2xl overflow-hidden aspect-[16/9] md:aspect-[21/9]">
                    <div className="absolute inset-0 bg-gradient-to-tr from-primary/5 to-purple-500/5" />
                    {/* Abstract Mockup UI */}
                    <div className="h-8 border-b border-border/50 flex items-center px-4 gap-2">
                        <div className="w-3 h-3 rounded-full bg-red-400/80" />
                        <div className="w-3 h-3 rounded-full bg-yellow-400/80" />
                        <div className="w-3 h-3 rounded-full bg-green-400/80" />
                    </div>
                    <div className="p-8 flex items-center justify-center h-full">
                        <span className="text-muted-foreground/50 font-medium">Your Website Preview Loads Here</span>
                    </div>
                </div>
            </motion.div>
        </div>
    )
}
