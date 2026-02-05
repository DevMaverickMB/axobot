# Product Requirements Document (PRD): Axobot Platform

**Product Name:** Axobot Dashboard & Marketing Site
**Version:** 1.0
**Status:** Approved for Development
**Date:** 2026-02-04
**Owner:** Product Management (Axobits Pvt. Ltd.)

---

## 1. Executive Summary
**Axobot** is a SaaS platform allowing website owners to create, customize, and manage AI agents. This specific project covers the **Marketing Website** (user acquisition) and the **Admin Dashboard** (product usage).

The defining feature is the **"Visual Live-Editor"**: Users enter their website URL, and the platform loads a live version of their site within the dashboard (stripping security headers via proxy) to allow them to visually customize the chatbot's position, colors, and greeting in real-time.

---

## 2. User Personas
1.  **The SMB Owner:** Non-technical. Wants to paste a URL, customize colors to match their brand, and go live in 5 minutes.
2.  **The Developer:** Wants API access, webhook configuration, and "under-the-hood" prompt engineering.
3.  **The Support Manager:** Needs to view chat logs, step in for "Human Handoff," and manage billing.

---

## 3. Functional Requirements

### 3.1 Module A: Marketing & Landing Page
* **FR-A1: Hero Section:** High-conversion landing page featuring a "Try it on your site" input field where users enter their URL to instantly see a demo.
* **FR-A2: Pricing Page:** Tiered display (Free, Pro, Enterprise) with feature comparison toggles.
* **FR-A3: Authentication:** Sign up/Login via Email (Magic Link) and Social Auth (Google/GitHub).

### 3.2 Module B: Onboarding & Visual Editor
* **FR-B1: URL Input & Scraping Trigger:**
    * User enters `https://example.com`.
    * System triggers the "Light Scraper" to fetch the site's logo and primary colors automatically.
* **FR-B2: The "Magic Mirror" Editor:**
    * The dashboard renders the user's website inside an iframe.
    * **Constraint:** The system must use a **Reverse Proxy** to strip `X-Frame-Options` and `Content-Security-Policy` headers so the external site loads within the dashboard.
    * **Overlay:** The Axobot widget is injected into this preview, allowing the user to click-and-drag or change colors live.

### 3.3 Module C: Dashboard & Management
* **FR-C1: Knowledge Base Manager:**
    * **Web Sources:** List of crawled URLs with status (Indexed/Pending). Option to "Re-crawl."
    * **File Uploads:** Drag-and-drop interface for PDFs/CSVs.
* **FR-C2: Playground/Simulator:** A chat interface within the dashboard to test the bot's responses before publishing.
* **FR-C3: Installation Code:** A prominent "Copy Code" button displaying the `<script>` tag.

### 3.4 Module D: Billing & Usage
* **FR-D1: Credit System:** Display current token usage vs. plan limit.
* **FR-D2: Payment Gateway:** Integration with Stripe/Razorpay for managing subscriptions, upgrading plans, and downloading invoices.

---

## 4. User Flow (The "Noupe-like" Experience)
1.  **Landing:** User enters URL on home page -> Clicks "Build My Bot".
2.  **Auth:** User signs up.
3.  **Visual Setup:** User sees *their own website* inside our UI. The bot is already visible in the corner.
    * *Action:* User changes bot color to Blue. The bot updates instantly.
    * *Action:* User edits greeting text.
4.  **Training:** User clicks "Train". System shows crawling progress bar.
5.  **Deploy:** User copies the Javascript snippet.

---

## 5. Non-Functional Requirements
* **Performance:** The "Magic Mirror" proxy must load external sites within 2 seconds.
* **Security:** Payment data handled strictly via PCI-DSS compliant providers (Stripe). User passwords encrypted via bcrypt or managed by Auth0/Clerk.
* **Scalability:** Dashboard must handle concurrent scraping requests without timing out (using asynchronous task queues).
