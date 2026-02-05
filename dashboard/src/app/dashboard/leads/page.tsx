"use client"

import { useEffect, useState } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  Users,
  Search,
  ChevronLeft,
  ChevronRight,
  Mail,
  Building,
  Phone,
  Clock,
  Loader2,
  CheckCircle,
  XCircle,
  Circle,
} from "lucide-react"
import { cn } from "@/lib/utils"

const TENANT_ID = "11111111-1111-1111-1111-111111111111"
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

interface Lead {
  id: string
  email: string
  name: string | null
  company: string | null
  phone: string | null
  message: string | null
  source: string
  page_url: string | null
  status: string
  created_at: string
}

const statusOptions = ["new", "contacted", "qualified", "converted", "lost"]

const statusColors: Record<string, string> = {
  new: "bg-blue-100 text-blue-700",
  contacted: "bg-yellow-100 text-yellow-700",
  qualified: "bg-purple-100 text-purple-700",
  converted: "bg-green-100 text-green-700",
  lost: "bg-red-100 text-red-700",
}

export default function LeadsPage() {
  const [leads, setLeads] = useState<Lead[]>([])
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [search, setSearch] = useState("")
  const [selectedLead, setSelectedLead] = useState<Lead | null>(null)

  useEffect(() => {
    fetchLeads()
  }, [page])

  async function fetchLeads() {
    setLoading(true)
    try {
      const res = await fetch(
        `${API_BASE}/v1/dashboard/leads?tenant_id=${TENANT_ID}&page=${page}&page_size=20`
      )
      if (res.ok) {
        const json = await res.json()
        setLeads(json.items)
        setTotalPages(json.total_pages)
      }
    } catch (err) {
      console.error("Failed to fetch leads:", err)
    } finally {
      setLoading(false)
    }
  }

  async function updateLeadStatus(leadId: string, status: string) {
    try {
      const res = await fetch(
        `${API_BASE}/v1/dashboard/leads/${leadId}?tenant_id=${TENANT_ID}&status=${status}`,
        { method: "PATCH" }
      )
      if (res.ok) {
        // Update local state
        setLeads(leads.map(l => l.id === leadId ? { ...l, status } : l))
        if (selectedLead?.id === leadId) {
          setSelectedLead({ ...selectedLead, status })
        }
      }
    } catch (err) {
      console.error("Failed to update lead:", err)
    }
  }

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr)
    return date.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    })
  }

  const filteredLeads = leads.filter((l) => {
    if (!search) return true
    const searchLower = search.toLowerCase()
    return (
      l.email.toLowerCase().includes(searchLower) ||
      l.name?.toLowerCase().includes(searchLower) ||
      l.company?.toLowerCase().includes(searchLower)
    )
  })

  return (
    <div className="flex gap-6 h-[calc(100vh-8rem)]">
      {/* Leads List */}
      <Card className="w-[450px] flex flex-col">
        <CardHeader className="pb-3">
          <CardTitle className="text-lg flex items-center gap-2">
            <Users className="h-5 w-5" />
            Leads ({leads.length})
          </CardTitle>
          <div className="relative mt-2">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search leads..."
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
          ) : filteredLeads.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">
              <Users className="h-8 w-8 mx-auto mb-2 opacity-50" />
              <p>No leads yet</p>
              <p className="text-sm">Leads will appear when visitors share their info</p>
            </div>
          ) : (
            filteredLeads.map((lead) => (
              <button
                key={lead.id}
                onClick={() => setSelectedLead(lead)}
                className={cn(
                  "w-full text-left p-3 rounded-lg border transition-colors",
                  selectedLead?.id === lead.id
                    ? "border-primary bg-primary/5"
                    : "border-transparent hover:bg-secondary"
                )}
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-medium">{lead.name || lead.email}</p>
                    {lead.name && (
                      <p className="text-sm text-muted-foreground">{lead.email}</p>
                    )}
                  </div>
                  <span className={cn("text-xs px-2 py-0.5 rounded-full", statusColors[lead.status])}>
                    {lead.status}
                  </span>
                </div>
                {lead.company && (
                  <p className="text-sm text-muted-foreground mt-1 flex items-center gap-1">
                    <Building className="h-3 w-3" />
                    {lead.company}
                  </p>
                )}
                <p className="text-xs text-muted-foreground mt-2 flex items-center gap-1">
                  <Clock className="h-3 w-3" />
                  {formatDate(lead.created_at)}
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

      {/* Lead Detail */}
      <Card className="flex-1 flex flex-col">
        {selectedLead ? (
          <>
            <CardHeader className="border-b">
              <div className="flex items-center justify-between">
                <CardTitle className="text-xl">{selectedLead.name || selectedLead.email}</CardTitle>
                <span className={cn("px-3 py-1 rounded-full text-sm", statusColors[selectedLead.status])}>
                  {selectedLead.status}
                </span>
              </div>
            </CardHeader>
            <CardContent className="flex-1 p-6 space-y-6">
              {/* Contact Info */}
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1">
                  <p className="text-sm text-muted-foreground">Email</p>
                  <p className="flex items-center gap-2">
                    <Mail className="h-4 w-4 text-muted-foreground" />
                    <a href={`mailto:${selectedLead.email}`} className="text-primary hover:underline">
                      {selectedLead.email}
                    </a>
                  </p>
                </div>
                {selectedLead.phone && (
                  <div className="space-y-1">
                    <p className="text-sm text-muted-foreground">Phone</p>
                    <p className="flex items-center gap-2">
                      <Phone className="h-4 w-4 text-muted-foreground" />
                      {selectedLead.phone}
                    </p>
                  </div>
                )}
                {selectedLead.company && (
                  <div className="space-y-1">
                    <p className="text-sm text-muted-foreground">Company</p>
                    <p className="flex items-center gap-2">
                      <Building className="h-4 w-4 text-muted-foreground" />
                      {selectedLead.company}
                    </p>
                  </div>
                )}
                <div className="space-y-1">
                  <p className="text-sm text-muted-foreground">Source</p>
                  <p>{selectedLead.source}</p>
                </div>
              </div>

              {/* Message */}
              {selectedLead.message && (
                <div className="space-y-2">
                  <p className="text-sm text-muted-foreground">Message</p>
                  <p className="p-3 bg-secondary rounded-lg">{selectedLead.message}</p>
                </div>
              )}

              {/* Page URL */}
              {selectedLead.page_url && (
                <div className="space-y-2">
                  <p className="text-sm text-muted-foreground">Captured From</p>
                  <a
                    href={selectedLead.page_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-primary hover:underline text-sm"
                  >
                    {selectedLead.page_url}
                  </a>
                </div>
              )}

              {/* Status Update */}
              <div className="space-y-2">
                <p className="text-sm text-muted-foreground">Update Status</p>
                <div className="flex flex-wrap gap-2">
                  {statusOptions.map((status) => (
                    <Button
                      key={status}
                      variant={selectedLead.status === status ? "default" : "outline"}
                      size="sm"
                      onClick={() => updateLeadStatus(selectedLead.id, status)}
                      className="capitalize"
                    >
                      {status}
                    </Button>
                  ))}
                </div>
              </div>

              {/* Timestamps */}
              <div className="pt-4 border-t text-sm text-muted-foreground">
                <p>Created: {formatDate(selectedLead.created_at)}</p>
              </div>
            </CardContent>
          </>
        ) : (
          <div className="flex-1 flex flex-col items-center justify-center text-muted-foreground">
            <Users className="h-12 w-12 mb-4 opacity-30" />
            <p className="text-lg">Select a lead</p>
            <p className="text-sm">Click on a lead to view details</p>
          </div>
        )}
      </Card>
    </div>
  )
}
