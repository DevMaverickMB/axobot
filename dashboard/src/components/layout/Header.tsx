"use client"

import Link from "next/link"
import { Button } from "@/components/ui/button"
import { motion } from "framer-motion"

export function Header() {
    return (
        <motion.header
            className="fixed top-0 w-full z-50 border-b border-white/10 bg-background/60 backdrop-blur-xl supports-[backdrop-filter]:bg-background/60"
            initial={{ y: -100 }}
            animate={{ y: 0 }}
            transition={{ duration: 0.5 }}
        >
            <div className="container flex h-16 items-center justify-between">
                {/* Logo */}
                <Link href="/" className="flex items-center gap-2">
                    <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-white font-bold text-xl">
                        A
                    </div>
                    <span className="font-bold text-xl tracking-tight">Axobot</span>
                </Link>

                {/* Navigation */}
                <nav className="hidden md:flex items-center gap-8">
                    <Link href="#product" className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors">
                        Product
                    </Link>
                    <Link href="#pricing" className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors">
                        Pricing
                    </Link>
                    <Link href="#resources" className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors">
                        Resources
                    </Link>
                </nav>

                {/* Actions */}
                <div className="flex items-center gap-4">
                    <Link href="/auth/login" className="text-sm font-medium text-muted-foreground hover:text-foreground hidden sm:block">
                        Sign in
                    </Link>
                    <Link href="/auth/signup">
                        <Button size="sm" variant="default" className="rounded-full px-6">
                            Get Started
                        </Button>
                    </Link>
                </div>
            </div>
        </motion.header>
    )
}
