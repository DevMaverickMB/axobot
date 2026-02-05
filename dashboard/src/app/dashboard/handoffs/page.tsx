"use client"

import { useEffect, useState } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  Ticket,
  Search,
  ChevronLeft,
  ChevronRight,
  User,
  Clock,
  AlertCircle,
  CheckCircle,
  Loader2,
  MessageSquare,
} from "lucide-react"
import { cn } from "@/lib/utils"

const TENANT_ID = "11111111-1111-1111-1111-111111111111"
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

interface HandoffTicket {
  id: string
  session_id: string | null
  conversation_id: string | null
  reason: string | null
  priority: string
  status: string
  assigned_to: string | null
  visitor_email: string | null
  visitor_name: string | null
  conversation_summary: string | null
  created_at: string
  assigned_at: string | null
  resolved_at: string | null
}

const priorityColors: Record<string, string> = {
  low: "bg-gray-100 text-gray-700",
  medium: "bg-yellow-100 text-yellow-700",
  high: "bg-orange-100 text-orange-700",
  urgent: "bg-red-100 text-red-700",
}

const statusColors: Record<string, string> = {
  pending: "bg-yellow-100 text-yellow-700",
  assigned: "bg-blue-100 text-blue-700",
  in_progress: "bg-purple-100 text-purple-700",
  resolved: "bg-green-100 text-green-700",
}

export default function HandoffsPage() {
  const [tickets, setTickets] = useState<HandoffTicket[]>([])
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [selectedTicket, setSelectedTicket] = useState<HandoffTicket | null>(null)
  const [filter, setFilter] = useState<string | null>(null)

  useEffect(() => {
    fetchTickets()
  }, [page, filter])

  async function fetchTickets() {
    setLoading(true)
    try {
      let url = `${API_BASE}/v1/dashboard/handoff-tickets?tenant_id=${TENANT_ID}&page=${page}&page_size=20`
      if (filter) url += `&status=${filter}`

      const res = await fetch(url)
      if (res.ok) {
        const json = await res.json()
        setTickets(json.items)
        setTotalPages(json.total_pages)
      }
    } catch (err) {
      console.error("Failed to fetch tickets:", err)
    } finally {
      setLoading(false)
    }
  }

  async function updateTicket(ticketId: string, updates: { status?: string; assigned_to?: string }) {
    try {
      const params = new URLSearchParams({ tenant_id: TENANT_ID })
      if (updates.status) params.append("status", updates.status)
      if (updates.assigned_to) params.append("assigned_to", updates.assigned_to)

      const res = await fetch(
        `${API_BASE}/v1/dashboard/handoff-tickets/${ticketId}?${params}`,
        { method: "PATCH" }
      )
      if (res.ok) {
        fetchTickets()
        if (selectedTicket?.id === ticketId) {
          setSelectedTicket({ ...selectedTicket, ...updates })
        }
      }
    } catch (err) {
      console.error("Failed to update ticket:", err)
    }
  }

  const formatDate = (dateStr: string | null) => {
    if (!dateStr) return "—"
    const date = new Date(dateStr)
    return date.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    })
  }

  const pendingCount = tickets.filter(t => t.status === "pending").length

  return (
    <div className="flex gap-6 h-[calc(100vh-8rem)]">
      {/* Tickets List */}
      <Card className="w-[450px] flex flex-col">
        <CardHeader className="pb-3">
          <CardTitle className="text-lg flex items-center gap-2">
            <Ticket className="h-5 w-5" />
            Handoff Tickets
            {pendingCount > 0 && (
              <span className="ml-2 px-2 py-0.5 text-xs rounded-full bg-yellow-100 text-yellow-700">
                {pendingCount} pending
              </span>
            )}
          </CardTitle>
          <div className="flex gap-2 mt-2">
            <Button
              variant={filter === null ? "default" : "outline"}
              size="sm"
              onClick={() => setFilter(null)}
            >
              All
            </Button>
            <Button
              variant={filter === "pending" ? "default" : "outline"}
              size="sm"
              onClick={() => setFilter("pending")}
            >
              Pending
            </Button>
            <Button
              variant={filter === "in_progress" ? "default" : "outline"}
              size="sm"
              onClick={() => setFilter("in_progress")}
            >
              Active
            </Button>
            <Button
              variant={filter === "resolved" ? "default" : "outline"}
              size="sm"
              onClick={() => setFilter("resolved")}
            >
              Resolved
            </Button>
          </div>
        </CardHeader>
        <CardContent className="flex-1 overflow-auto space-y-2 p-3">
          {loading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          ) : tickets.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">
              <Ticket className="h-8 w-8 mx-auto mb-2 opacity-50" />
              <p>No handoff tickets</p>
              <p className="text-sm">Tickets appear when visitors request human support</p>
            </div>
          ) : (
            tickets.map((ticket) => (
              <button
                key={ticket.id}
                onClick={() => setSelectedTicket(ticket)}
                className={cn(
                  "w-full text-left p-3 rounded-lg border transition-colors",
                  selectedTicket?.id === ticket.id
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
                        {ticket.visitor_name || ticket.visitor_email || "Anonymous"}
                      </p>
                      <div className="flex gap-1 mt-1">
                        <span className={cn("text-xs px-1.5 py-0.5 rounded", priorityColors[ticket.priority])}>
                          {ticket.priority}
                        </span>
                        <span className={cn("text-xs px-1.5 py-0.5 rounded", statusColors[ticket.status])}>
                          {ticket.status}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
                {ticket.reason && (
                  <p className="text-sm text-muted-foreground mt-2 line-clamp-2">
                    {ticket.reason}
                  </p>
                )}
                <p className="text-xs text-muted-foreground mt-2 flex items-center gap-1">
                  <Clock className="h-3 w-3" />
                  {formatDate(ticket.created_at)}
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

      {/* Ticket Detail */}
      <Card className="flex-1 flex flex-col">
        {selectedTicket ? (
          <>
            <CardHeader className="border-b">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-secondary flex items-center justify-center">
                    <User className="h-5 w-5 text-muted-foreground" />
                  </div>
                  <div>
                    <CardTitle className="text-lg">
                      {selectedTicket.visitor_name || selectedTicket.visitor_email || "Anonymous Visitor"}
                    </CardTitle>
                    <div className="flex gap-2 mt-1">
                      <span className={cn("text-xs px-2 py-0.5 rounded", priorityColors[selectedTicket.priority])}>
                        {selectedTicket.priority} priority
                      </span>
                      <span className={cn("text-xs px-2 py-0.5 rounded", statusColors[selectedTicket.status])}>
                        {selectedTicket.status}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </CardHeader>
            <CardContent className="flex-1 p-6 space-y-6 overflow-auto">
              {/* Reason */}
              {selectedTicket.reason && (
                <div className="space-y-2">
                  <p className="text-sm font-medium">Reason for Handoff</p>
                  <p className="p-3 bg-secondary rounded-lg">{selectedTicket.reason}</p>
                </div>
              )}

              {/* Visitor Info */}
              <div className="grid grid-cols-2 gap-4">
                {selectedTicket.visitor_email && (
                  <div className="space-y-1">
                    <p className="text-sm text-muted-foreground">Email</p>
                    <p>{selectedTicket.visitor_email}</p>
                  </div>
                )}
                {selectedTicket.assigned_to && (
                  <div className="space-y-1">
                    <p className="text-sm text-muted-foreground">Assigned To</p>
                    <p>{selectedTicket.assigned_to}</p>
                  </div>
                )}
              </div>

              {/* Conversation Summary */}
              {selectedTicket.conversation_summary && (
                <div className="space-y-2">
                  <p className="text-sm font-medium flex items-center gap-2">
                    <MessageSquare className="h-4 w-4" />
                    Conversation Summary
                  </p>
                  <p className="p-3 bg-secondary rounded-lg text-sm whitespace-pre-wrap">
                    {selectedTicket.conversation_summary}
                  </p>
                </div>
              )}

              {/* Actions */}
              <div className="space-y-4">
                <p className="text-sm font-medium">Update Status</p>
                <div className="flex flex-wrap gap-2">
                  {["pending", "assigned", "in_progress", "resolved"].map((status) => (
                    <Button
                      key={status}
                      variant={selectedTicket.status === status ? "default" : "outline"}
                      size="sm"
                      onClick={() => updateTicket(selectedTicket.id, { status })}
                      className="capitalize"
                    >
                      {status.replace("_", " ")}
                    </Button>
                  ))}
                </div>
              </div>

              {/* Assign */}
              {selectedTicket.status !== "resolved" && (
                <div className="space-y-2">
                  <p className="text-sm font-medium">Assign To</p>
                  <div className="flex gap-2">
                    <Input
                      placeholder="Enter agent name or email"
                      defaultValue={selectedTicket.assigned_to || ""}
                      id="assign-input"
                    />
                    <Button
                      onClick={() => {
                        const input = document.getElementById("assign-input") as HTMLInputElement
                        if (input.value) {
                          updateTicket(selectedTicket.id, {
                            assigned_to: input.value,
                            status: "assigned"
                          })
                        }
                      }}
                    >
                      Assign
                    </Button>
                  </div>
                </div>
              )}

              {/* Timestamps */}
              <div className="pt-4 border-t text-sm text-muted-foreground space-y-1">
                <p>Created: {formatDate(selectedTicket.created_at)}</p>
                {selectedTicket.assigned_at && <p>Assigned: {formatDate(selectedTicket.assigned_at)}</p>}
                {selectedTicket.resolved_at && <p>Resolved: {formatDate(selectedTicket.resolved_at)}</p>}
              </div>

              {/* View Conversation */}
              {selectedTicket.conversation_id && (
                <a
                  href={`/dashboard/conversations?id=${selectedTicket.conversation_id}`}
                  className="inline-flex items-center gap-2 text-primary hover:underline"
                >
                  <MessageSquare className="h-4 w-4" />
                  View Full Conversation
                </a>
              )}
            </CardContent>
          </>
        ) : (
          <div className="flex-1 flex flex-col items-center justify-center text-muted-foreground">
            <Ticket className="h-12 w-12 mb-4 opacity-30" />
            <p className="text-lg">Select a ticket</p>
            <p className="text-sm">Click on a ticket to view details and take action</p>
          </div>
        )}
      </Card>
    </div>
  )
}
