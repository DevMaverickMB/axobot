export function Footer() {
    return (
        <footer className="border-t border-border/50 bg-background/50 backdrop-blur-xl py-12 mt-20">
            <div className="container grid grid-cols-2 md:grid-cols-4 gap-8">
                <div className="col-span-2 md:col-span-1">
                    <div className="flex items-center gap-2 mb-4">
                        <div className="w-6 h-6 rounded-md bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-white font-bold text-xs">
                            A
                        </div>
                        <span className="font-bold text-lg">Axobot</span>
                    </div>
                    <p className="text-sm text-muted-foreground">
                        Building the next generation of customer support agents.
                    </p>
                </div>

                <div>
                    <h4 className="font-semibold mb-4">Product</h4>
                    <ul className="space-y-2 text-sm text-muted-foreground">
                        <li><a href="#" className="hover:text-foreground">Features</a></li>
                        <li><a href="#" className="hover:text-foreground">Integrations</a></li>
                        <li><a href="#" className="hover:text-foreground">Pricing</a></li>
                    </ul>
                </div>

                <div>
                    <h4 className="font-semibold mb-4">Company</h4>
                    <ul className="space-y-2 text-sm text-muted-foreground">
                        <li><a href="#" className="hover:text-foreground">About</a></li>
                        <li><a href="#" className="hover:text-foreground">Blog</a></li>
                        <li><a href="#" className="hover:text-foreground">Careers</a></li>
                    </ul>
                </div>

                <div>
                    <h4 className="font-semibold mb-4">Legal</h4>
                    <ul className="space-y-2 text-sm text-muted-foreground">
                        <li><a href="#" className="hover:text-foreground">Privacy</a></li>
                        <li><a href="#" className="hover:text-foreground">Terms</a></li>
                    </ul>
                </div>
            </div>
            <div className="container mt-12 pt-8 border-t border-border/50 text-center text-sm text-muted-foreground">
                © 2026 Axobits Pvt. Ltd. All rights reserved.
            </div>
        </footer>
    )
}
