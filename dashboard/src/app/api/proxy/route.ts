import { NextRequest, NextResponse } from 'next/server';

export async function GET(request: NextRequest) {
    const url = request.nextUrl.searchParams.get('url');

    if (!url) {
        return NextResponse.json({ error: 'Missing URL parameter' }, { status: 400 });
    }

    try {
        // Validate URL
        new URL(url);

        const targetUrl = url.startsWith('http') ? url : `https://${url}`;

        const response = await fetch(targetUrl, {
            headers: {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            },
        });

        if (!response.ok) {
            return NextResponse.json({ error: `Failed to fetch site: ${response.statusText}` }, { status: response.status });
        }

        const contentType = response.headers.get('content-type') || 'text/html';
        const text = await response.text();

        // Basic HTML modifications
        // 1. Inject <base> tag to fix relative links
        // 2. Inject script for communication (optional for now)

        let modifiedHtml = text;

        // Simple regex injection after <head>
        const baseTag = `<base href="${targetUrl}">`;
        if (modifiedHtml.includes('<head>')) {
            modifiedHtml = modifiedHtml.replace('<head>', `<head>${baseTag}`);
        } else {
            // Fallback if no head (unlikely valid html)
            modifiedHtml = `${baseTag}${modifiedHtml}`;
        }

        // Create response with modified headers
        const cleanupHeaders = new Headers();
        cleanupHeaders.set('Content-Type', contentType);
        // Explicitly do NOT set X-Frame-Options or CSP that blocks framing

        return new NextResponse(modifiedHtml, {
            status: 200,
            headers: cleanupHeaders,
        });

    } catch (error) {
        console.error('Proxy error:', error);
        return NextResponse.json({ error: 'Failed to proxy request' }, { status: 500 });
    }
}
