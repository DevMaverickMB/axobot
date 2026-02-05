"use client"

import { Check } from "lucide-react"
import { Button } from "@/components/ui/button"
import { motion } from "framer-motion"

const tiers = [
    {
        name: "Starter",
        price: "$0",
        description: "Perfect for testing and personal websites.",
        features: ["1 Chatbot", "50 Messages/mo", "Basic Customization", "Community Support"],
        highlight: false,
    },
    {
        name: "Pro",
        price: "$29",
        description: "For growing businesses and startups.",
        features: ["3 Chatbots", "Unlimited Messages", "Remove Branding", "Priority Support", "GPT-4 Access"],
        highlight: true,
    },
    {
        name: "Enterprise",
        price: "Custom",
        description: "For large organizations with specific needs.",
        features: ["Unlimited Chatbots", "API Access", "SSO & Security", "Dedicated Account Manager"],
        highlight: false,
    },
]

export function Pricing() {
    return (
        <section id="pricing" className="py-24 bg-background relative overflow-hidden">
            <div className="container px-4 md:px-6">
                <div className="text-center max-w-3xl mx-auto mb-16">
                    <h2 className="text-3xl font-bold tracking-tighter sm:text-5xl mb-4">Simple, Transparent Pricing</h2>
                    <p className="text-muted-foreground text-lg">
                        Start for free, upgrade as you grow. No hidden fees.
                    </p>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-6xl mx-auto">
                    {tiers.map((tier, index) => (
                        <motion.div
                            key={tier.name}
                            initial={{ opacity: 0, y: 20 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            viewport={{ once: true }}
                            transition={{ delay: index * 0.1 }}
                            className={`relative flex flex-col p-8 rounded-2xl border ${tier.highlight
                                    ? "border-primary bg-primary/5 shadow-2xl scale-105 z-10"
                                    : "border-border bg-card/50 shadow-lg"
                                }`}
                        >
                            {tier.highlight && (
                                <div className="absolute -top-4 left-1/2 -translate-x-1/2 bg-gradient-to-r from-primary to-purple-600 text-white px-3 py-1 rounded-full text-sm font-medium">
                                    Most Popular
                                </div>
                            )}

                            <div className="mb-6">
                                <h3 className="text-xl font-bold">{tier.name}</h3>
                                <div className="mt-4 flex items-baseline text-5xl font-extrabold tracking-tight">
                                    {tier.price}
                                    {tier.price !== "Custom" && <span className="ml-1 text-xl font-medium text-muted-foreground">/mo</span>}
                                </div>
                                <p className="mt-4 text-sm text-muted-foreground">{tier.description}</p>
                            </div>

                            <ul className="space-y-4 flex-1 mb-8">
                                {tier.features.map((feature) => (
                                    <li key={feature} className="flex items-center gap-3 text-sm">
                                        <div className="w-5 h-5 rounded-full bg-green-500/20 flex items-center justify-center">
                                            <Check className="w-3 h-3 text-green-500" />
                                        </div>
                                        {feature}
                                    </li>
                                ))}
                            </ul>

                            <Button
                                variant={tier.highlight ? "default" : "outline"}
                                className="w-full rounded-full"
                                size="lg"
                            >
                                {tier.price === "Custom" ? "Contact Sales" : "Get Started"}
                            </Button>
                        </motion.div>
                    ))}
                </div>
            </div>
        </section>
    )
}
