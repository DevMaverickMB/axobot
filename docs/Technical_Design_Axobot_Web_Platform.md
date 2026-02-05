# Technical Design Document: Axobot Web Platform

**Project:** Axobot Frontend & Backend
**Stack:** Next.js (Frontend), FastAPI (Backend), PostgreSQL (DB)

---

## 1. High-Level Architecture
The platform is a Next.js application interacting with the core Axobot API. A specific "Proxy Service" is introduced to handle the live website preview feature.

```mermaid
graph TD
    User[User Browser] --> CDN[Cloudflare]
    CDN --> FE[Next.js App (Vercel)]
    FE --> Auth[Auth Provider (Clerk/NextAuth)]
    FE --> API[FastAPI Backend]
    FE --> Proxy[Preview Proxy Service]
    
    Proxy --> TargetSite[User's External Website]
    
    API --> DB[(PostgreSQL)]
    API --> Queue[Celery/Redis]
    API --> Stripe[Payment Gateway]
```

## 2. Component Design

### 2.1 Frontend: Next.js (App Router)
* **Framework:** React 19 / Next.js 15.
* **Styling:** Tailwind CSS + ShadCN UI (for polished, accessible components).
* **State Management:** React Query (TanStack Query) for handling API data and caching.
* **Key Pages:**
    * `/` - Landing Page (SSG).
    * `/dashboard` - Main overview (protected route).
    * `/dashboard/bot/[id]/editor` - The Visual Editor.
    * `/dashboard/billing` - Stripe integration.

### 2.2 The "Magic Mirror" Proxy (Critical Feature)
To allow users to view their own website inside our dashboard (for customization), we cannot simply use an `<iframe>` because most sites have `X-Frame-Options: SAMEORIGIN`.

**Solution: The Rendering Proxy**
* **Endpoint:** `GET /api/proxy?url=https://target.com`
* **Function:**
    1. Fetches the HTML from `target.com`.
    2. **Header Stripping:** Removes `X-Frame-Options`, `Content-Security-Policy`, and `Frame-Options`.
    3. **Base Tag Injection:** Injects `<base href="https://target.com">` into the `<head>` so relative links (images/css) still load correctly.
    4. **Script Injection:** Injects a listener script to allow the iframe to communicate with the parent dashboard (e.g., "User clicked the bot").
    5. Returns the modified HTML to the Axobot Dashboard iframe.

### 2.3 Backend API Extensions
In addition to the Chat API, the backend requires Management Endpoints.

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/api/v1/assistants` | POST | Create a new bot instance. |
| `/api/v1/assistants/{id}/config` | PATCH | Update look/feel (color, icon, greeting). |
| `/api/v1/scrape/preview` | POST | "Light Scrape" to auto-detect brand colors from a URL. |
| `/api/v1/billing/portal` | POST | Generate Stripe Customer Portal link. |

### 2.4 Database Schema Updates

**Table: assistants**
Stores the configuration for the visual widget.

```sql
CREATE TABLE assistants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    website_url VARCHAR(255),
    name VARCHAR(100),
    
    -- Visual Config
    primary_color VARCHAR(7) DEFAULT '#000000',
    launcher_icon VARCHAR(255), -- URL to icon
    welcome_message TEXT,
    position VARCHAR(20) DEFAULT 'bottom-right',
    
    -- Status
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW()
);
```

**Table: subscriptions**
Maps users to Stripe.

```sql
CREATE TABLE subscriptions (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    stripe_customer_id VARCHAR(255),
    stripe_subscription_id VARCHAR(255),
    plan_tier VARCHAR(50), -- 'free', 'pro', 'enterprise'
    status VARCHAR(50), -- 'active', 'past_due'
    current_period_end TIMESTAMP
);
```

## 3. Implementation Steps

**Phase 1: The Landing & Auth**
* Setup Next.js project with Tailwind.
* Integrate Clerk or NextAuth for user management.
* Build the Hero Landing page.

**Phase 2: The Dashboard Shell**
* Create the Sidebar Layout.
* Implement the "Create Assistant" flow (Input URL -> Save to DB).
* Display the "Install Code" snippet generator.

**Phase 3: The Visual Editor (Complex)**
* Build the Proxy Service (can be a Next.js API Route or a separate Python service).
* Create the Editor Page:
    * **Left Pane:** Controls (Color Picker, Input Fields).
    * **Right Pane:** Iframe loading the Proxy URL.
* Implement `postMessage` communication so changes in the Left Pane update the Iframe instantly.

**Phase 4: Payments**
* Setup Stripe products.
* Implement Webhook listener in backend to update the `subscriptions` table upon payment success.
