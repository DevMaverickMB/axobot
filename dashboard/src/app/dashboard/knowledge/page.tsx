"use client"

import { useEffect, useState } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  BookOpen,
  Globe,
  FileText,
  Upload,
  Trash2,
  RefreshCw,
  CheckCircle,
  Clock,
  AlertCircle,
  Loader2,
  Plus,
} from "lucide-react"
import { cn } from "@/lib/utils"

const TENANT_ID = "11111111-1111-1111-1111-111111111111"
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

interface KnowledgeSource {
  id: string
  source_type: string
  url: string | null
  title: string | null
  filename: string | null
  status: string
  chunk_count: number
  last_indexed_at: string | null
  created_at: string
}

const statusIcons: Record<string, any> = {
  indexed: CheckCircle,
  processing: Loader2,
  pending: Clock,
  failed: AlertCircle,
}

const statusColors: Record<string, string> = {
  indexed: "text-green-500",
  processing: "text-blue-500 animate-spin",
  pending: "text-yellow-500",
  failed: "text-red-500",
}

export default function KnowledgePage() {
  const [sources, setSources] = useState<KnowledgeSource[]>([])
  const [loading, setLoading] = useState(true)
  const [crawlUrl, setCrawlUrl] = useState("")
  const [crawling, setCrawling] = useState(false)
  const [uploading, setUploading] = useState(false)

  useEffect(() => {
    fetchSources()
  }, [])

  async function fetchSources() {
    setLoading(true)
    try {
      const res = await fetch(
        `${API_BASE}/v1/dashboard/knowledge-sources?tenant_id=${TENANT_ID}`
      )
      if (res.ok) {
        const json = await res.json()
        setSources(json)
      }
    } catch (err) {
      console.error("Failed to fetch sources:", err)
    } finally {
      setLoading(false)
    }
  }

  async function startCrawl() {
    if (!crawlUrl) return
    setCrawling(true)
    try {
      const res = await fetch(`${API_BASE}/v1/knowledge/crawl?tenant_id=${TENANT_ID}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          root_url: crawlUrl,
          config: { max_pages: 100 },
        }),
      })
      if (res.ok) {
        setCrawlUrl("")
        // Refresh sources after a delay
        setTimeout(fetchSources, 2000)
      }
    } catch (err) {
      console.error("Failed to start crawl:", err)
    } finally {
      setCrawling(false)
    }
  }

  async function uploadDocument(file: File) {
    setUploading(true)
    try {
      const formData = new FormData()
      formData.append("file", file)

      const res = await fetch(
        `${API_BASE}/v1/knowledge/documents?tenant_id=${TENANT_ID}`,
        {
          method: "POST",
          body: formData,
        }
      )
      if (res.ok) {
        setTimeout(fetchSources, 2000)
      }
    } catch (err) {
      console.error("Failed to upload document:", err)
    } finally {
      setUploading(false)
    }
  }

  async function deleteSource(sourceId: string) {
    if (!confirm("Are you sure you want to delete this source?")) return
    try {
      const res = await fetch(
        `${API_BASE}/v1/knowledge/documents/${sourceId}?tenant_id=${TENANT_ID}`,
        { method: "DELETE" }
      )
      if (res.ok) {
        setSources(sources.filter(s => s.id !== sourceId))
      }
    } catch (err) {
      console.error("Failed to delete source:", err)
    }
  }

  async function reindexSource(sourceId: string) {
    try {
      const res = await fetch(
        `${API_BASE}/v1/knowledge/documents/${sourceId}/reindex?tenant_id=${TENANT_ID}`,
        { method: "POST" }
      )
      if (res.ok) {
        setTimeout(fetchSources, 2000)
      }
    } catch (err) {
      console.error("Failed to reindex source:", err)
    }
  }

  const formatDate = (dateStr: string | null) => {
    if (!dateStr) return "Never"
    const date = new Date(dateStr)
    return date.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    })
  }

  const webSources = sources.filter(s => s.source_type === "crawl")
  const docSources = sources.filter(s => s.source_type === "document")

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Knowledge Base</h2>
          <p className="text-muted-foreground">
            Manage the content your AI assistant uses to answer questions
          </p>
        </div>
        <Button onClick={fetchSources} variant="outline" size="sm">
          <RefreshCw className="h-4 w-4 mr-2" />
          Refresh
        </Button>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Website Crawl */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <Globe className="h-5 w-5 text-blue-500" />
              Website Sources
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Add URL form */}
            <div className="flex gap-2">
              <Input
                placeholder="https://example.com"
                value={crawlUrl}
                onChange={(e) => setCrawlUrl(e.target.value)}
              />
              <Button onClick={startCrawl} disabled={crawling || !crawlUrl}>
                {crawling ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Plus className="h-4 w-4" />
                )}
              </Button>
            </div>

            {/* Web sources list */}
            <div className="space-y-2">
              {loading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
                </div>
              ) : webSources.length === 0 ? (
                <div className="text-center py-8 text-muted-foreground">
                  <Globe className="h-8 w-8 mx-auto mb-2 opacity-50" />
                  <p>No websites indexed yet</p>
                  <p className="text-sm">Enter a URL above to crawl a website</p>
                </div>
              ) : (
                webSources.map((source) => {
                  const StatusIcon = statusIcons[source.status] || Clock
                  return (
                    <div
                      key={source.id}
                      className="flex items-center justify-between p-3 rounded-lg bg-secondary/50"
                    >
                      <div className="flex items-center gap-3">
                        <StatusIcon className={cn("h-5 w-5", statusColors[source.status])} />
                        <div>
                          <p className="font-medium text-sm">{source.title || source.url}</p>
                          <p className="text-xs text-muted-foreground">
                            {source.chunk_count} chunks • Last indexed: {formatDate(source.last_indexed_at)}
                          </p>
                        </div>
                      </div>
                      <div className="flex gap-1">
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-8 w-8"
                          onClick={() => reindexSource(source.id)}
                        >
                          <RefreshCw className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-8 w-8 text-destructive"
                          onClick={() => deleteSource(source.id)}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  )
                })
              )}
            </div>
          </CardContent>
        </Card>

        {/* Document Upload */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <FileText className="h-5 w-5 text-purple-500" />
              Document Sources
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Upload area */}
            <label className="flex flex-col items-center justify-center w-full h-32 border-2 border-dashed rounded-lg cursor-pointer hover:bg-secondary/50 transition-colors">
              <div className="flex flex-col items-center justify-center pt-5 pb-6">
                {uploading ? (
                  <Loader2 className="h-8 w-8 animate-spin text-muted-foreground mb-2" />
                ) : (
                  <Upload className="h-8 w-8 text-muted-foreground mb-2" />
                )}
                <p className="text-sm text-muted-foreground">
                  <span className="font-medium">Click to upload</span> or drag and drop
                </p>
                <p className="text-xs text-muted-foreground">PDF, DOCX, TXT, MD (max 50MB)</p>
              </div>
              <input
                type="file"
                className="hidden"
                accept=".pdf,.docx,.txt,.md,.csv"
                onChange={(e) => {
                  const file = e.target.files?.[0]
                  if (file) uploadDocument(file)
                }}
                disabled={uploading}
              />
            </label>

            {/* Document sources list */}
            <div className="space-y-2">
              {docSources.length === 0 ? (
                <div className="text-center py-4 text-muted-foreground">
                  <p className="text-sm">No documents uploaded yet</p>
                </div>
              ) : (
                docSources.map((source) => {
                  const StatusIcon = statusIcons[source.status] || Clock
                  return (
                    <div
                      key={source.id}
                      className="flex items-center justify-between p-3 rounded-lg bg-secondary/50"
                    >
                      <div className="flex items-center gap-3">
                        <StatusIcon className={cn("h-5 w-5", statusColors[source.status])} />
                        <div>
                          <p className="font-medium text-sm">{source.filename || source.title}</p>
                          <p className="text-xs text-muted-foreground">
                            {source.chunk_count} chunks • {formatDate(source.created_at)}
                          </p>
                        </div>
                      </div>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8 text-destructive"
                        onClick={() => deleteSource(source.id)}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  )
                })
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Stats */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Knowledge Base Stats</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-3 gap-4">
            <div className="text-center p-4 bg-secondary/50 rounded-lg">
              <p className="text-3xl font-bold">{sources.length}</p>
              <p className="text-sm text-muted-foreground">Total Sources</p>
            </div>
            <div className="text-center p-4 bg-secondary/50 rounded-lg">
              <p className="text-3xl font-bold">
                {sources.reduce((acc, s) => acc + (s.chunk_count || 0), 0)}
              </p>
              <p className="text-sm text-muted-foreground">Total Chunks</p>
            </div>
            <div className="text-center p-4 bg-secondary/50 rounded-lg">
              <p className="text-3xl font-bold">
                {sources.filter(s => s.status === "indexed").length}
              </p>
              <p className="text-sm text-muted-foreground">Indexed Sources</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
