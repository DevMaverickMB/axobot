import { Suspense } from 'react'
import { OnboardingClient } from '@/components/onboarding/OnboardingClient'

export default function OnboardingPage() {
    return (
        <Suspense fallback={<div className="flex h-screen items-center justify-center">Loading Editor...</div>}>
            <OnboardingClient />
        </Suspense>
    )
}
