"use client"

import { useEffect, useState } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  MessageSquare,
  Search,
  ChevronLeft,
  ChevronRight,
  User,
  Clock,
  CheckCircle,
  XCircle,
  Loader2,
} from "lucide-react"
import { cn } from "@/lib/utils"

const TENANT_ID = "11111111-1111-1111-1111-111111111111"
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

interface Conversation {
  id: string
  session_id: string
  status: string
  started_at: string
  ended_at: string | null
  message_count: number
  last_message: string | null
  visitor_email: string | null
  visitor_name: string | null
  resolution_type: string | null
  satisfaction_rating: number | null
}

interface Message {
  id: string
  role: string
  content: string
  sources: any[]
  tool_calls: any[]
  latency_ms: number | null
  created_at: string
}

interface ConversationDetail {
  id: string
  session: {
    id: string
    email: string | null
    name: string | null
  }
  status: string
  started_at: string
  messages: Message[]
}

export default function ConversationsPage() {
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [selectedConversation, setSelectedConversation] = useState<ConversationDetail | null>(null)
  const [loadingDetail, setLoadingDetail] = useState(false)
  const [search, setSearch] = useState("")

  useEffect(() => {
    fetchConversations()
  }, [page])

  async function fetchConversations() {
    setLoading(true)
    try {
      const res = await fetch(
        `${API_BASE}/v1/dashboard/conversations?tenant_id=${TENANT_ID}&page=${page}&page_size=20`
      )
      if (res.ok) {
        const json = await res.json()
        setConversations(json.items)
        setTotalPages(json.total_pages)
      }
    } catch (err) {
      console.error("Failed to fetch conversations:", err)
    } finally {
      setLoading(false)
    }
  }

  async function loadConversationDetail(id: string) {
    setLoadingDetail(true)
    try {
      const res = await fetch(
        `${API_BASE}/v1/dashboard/conversations/${id}?tenant_id=${TENANT_ID}`
      )
      if (res.ok) {
        const json = await res.json()
        setSelectedConversation(json)
      }
    } catch (err) {
      console.error("Failed to fetch conversation detail:", err)
    } finally {
      setLoadingDetail(false)
    }
  }

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr)
    return date.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    })
  }

  const filteredConversations = conversations.filter((c) => {
    if (!search) return true
    const searchLower = search.toLowerCase()
    return (
      c.visitor_email?.toLowerCase().includes(searchLower) ||
      c.visitor_name?.toLowerCase().includes(searchLower) ||
      c.last_message?.toLowerCase().includes(searchLower)
    )
  })

  return (
    <div className="flex gap-6 h-[calc(100vh-8rem)]">
      {/* Conversation List */}
      <Card className="w-96 flex flex-col">
        <CardHeader className="pb-3">
          <CardTitle className="text-lg flex items-center gap-2">
            <MessageSquare className="h-5 w-5" />
            Conversations
          </CardTitle>
          <div className="relative mt-2">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search conversations..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-9"
            />
          </div>
        </CardHeader>
        <CardContent className="flex-1 overflow-auto space-y-2 p-3">
          {loading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          ) : filteredConversations.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">
              <MessageSquare className="h-8 w-8 mx-auto mb-2 opacity-50" />
              <p>No conversations yet</p>
            </div>
          ) : (
            filteredConversations.map((conv) => (
              <button
                key={conv.id}
                onClick={() => loadConversationDetail(conv.id)}
                className={cn(
                  "w-full text-left p-3 rounded-lg border transition-colors",
                  selectedConversation?.id === conv.id
                    ? "border-primary bg-primary/5"
                    : "border-transparent hover:bg-secondary"
                )}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <div className="w-8 h-8 rounded-full bg-secondary flex items-center justify-center">
                      <User className="h-4 w-4 text-muted-foreground" />
                    </div>
                    <div>
                      <p className="font-medium text-sm">
                        {conv.visitor_name || conv.visitor_email || "Anonymous"}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {conv.message_count} messages
                      </p>
                    </div>
                  </div>
                  <span
                    className={cn(
                      "text-xs px-2 py-0.5 rounded-full",
                      conv.status === "active"
                        ? "bg-green-100 text-green-700"
                        : conv.status === "resolved"
                        ? "bg-blue-100 text-blue-700"
                        : "bg-gray-100 text-gray-700"
                    )}
                  >
                    {conv.status}
                  </span>
                </div>
                {conv.last_message && (
                  <p className="text-sm text-muted-foreground mt-2 line-clamp-2">
                    {conv.last_message}
                  </p>
                )}
                <p className="text-xs text-muted-foreground mt-2 flex items-center gap-1">
                  <Clock className="h-3 w-3" />
                  {formatDate(conv.started_at)}
                </p>
              </button>
            ))
          )}
        </CardContent>
        {totalPages > 1 && (
          <div className="p-3 border-t flex items-center justify-between">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(Math.max(1, page - 1))}
              disabled={page === 1}
            >
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <span className="text-sm text-muted-foreground">
              Page {page} of {totalPages}
            </span>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(Math.min(totalPages, page + 1))}
              disabled={page === totalPages}
            >
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        )}
      </Card>

      {/* Conversation Detail */}
      <Card className="flex-1 flex flex-col">
        {loadingDetail ? (
          <div className="flex-1 flex items-center justify-center">
            <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
          </div>
        ) : selectedConversation ? (
          <>
            <CardHeader className="border-b">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-secondary flex items-center justify-center">
                    <User className="h-5 w-5 text-muted-foreground" />
                  </div>
                  <div>
                    <CardTitle className="text-lg">
                      {selectedConversation.session.name ||
                        selectedConversation.session.email ||
                        "Anonymous Visitor"}
                    </CardTitle>
                    <p className="text-sm text-muted-foreground">
                      {selectedConversation.session.email || "No email"}
                    </p>
                  </div>
                </div>
                <span
                  className={cn(
                    "px-3 py-1 rounded-full text-sm",
                    selectedConversation.status === "active"
                      ? "bg-green-100 text-green-700"
                      : "bg-blue-100 text-blue-700"
                  )}
                >
                  {selectedConversation.status}
                </span>
              </div>
            </CardHeader>
            <CardContent className="flex-1 overflow-auto p-4 space-y-4">
              {selectedConversation.messages.map((msg) => (
                <div
                  key={msg.id}
                  className={cn(
                    "flex gap-3",
                    msg.role === "user" ? "justify-end" : "justify-start"
                  )}
                >
                  <div
                    className={cn(
                      "max-w-[70%] rounded-lg p-3",
                      msg.role === "user"
                        ? "bg-primary text-primary-foreground"
                        : "bg-secondary"
                    )}
                  >
                    <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                    <div className="flex items-center justify-between mt-2 text-xs opacity-70">
                      <span>{formatDate(msg.created_at)}</span>
                      {msg.latency_ms && (
                        <span className="ml-2">{msg.latency_ms}ms</span>
                      )}
                    </div>
                    {msg.sources && msg.sources.length > 0 && (
                      <div className="mt-2 pt-2 border-t border-current/20">
                        <p className="text-xs font-medium mb-1">Sources:</p>
                        {msg.sources.map((s: any, i: number) => (
                          <a
                            key={i}
                            href={s.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-xs underline block"
                          >
                            {s.title}
                          </a>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </CardContent>
          </>
        ) : (
          <div className="flex-1 flex flex-col items-center justify-center text-muted-foreground">
            <MessageSquare className="h-12 w-12 mb-4 opacity-30" />
            <p className="text-lg">Select a conversation</p>
            <p className="text-sm">Click on a conversation to view details</p>
          </div>
        )}
      </Card>
    </div>
  )
}
