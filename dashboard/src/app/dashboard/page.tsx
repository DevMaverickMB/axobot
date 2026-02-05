"use client"

import { useEffect, useState } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { MessageSquare, Users, Ticket, BookOpen, TrendingUp, Clock } from "lucide-react"

const TENANT_ID = "11111111-1111-1111-1111-111111111111"
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

interface OverviewData {
  total_conversations: number
  total_leads: number
  pending_tickets: number
  knowledge_sources: number
  week_conversations: number
  new_leads_this_week: number
}

export default function DashboardOverview() {
  const [data, setData] = useState<OverviewData | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function fetchOverview() {
      try {
        const res = await fetch(`${API_BASE}/v1/dashboard/overview?tenant_id=${TENANT_ID}`)
        if (res.ok) {
          const json = await res.json()
          setData(json)
        }
      } catch (err) {
        console.error("Failed to fetch overview:", err)
      } finally {
        setLoading(false)
      }
    }
    fetchOverview()
  }, [])

  const stats = [
    {
      title: "Total Conversations",
      value: data?.total_conversations ?? 0,
      icon: MessageSquare,
      change: data?.week_conversations ? `+${data.week_conversations} this week` : null,
      color: "text-blue-500",
    },
    {
      title: "Total Leads",
      value: data?.total_leads ?? 0,
      icon: Users,
      change: data?.new_leads_this_week ? `+${data.new_leads_this_week} this week` : null,
      color: "text-green-500",
    },
    {
      title: "Pending Handoffs",
      value: data?.pending_tickets ?? 0,
      icon: Ticket,
      change: null,
      color: "text-orange-500",
    },
    {
      title: "Knowledge Sources",
      value: data?.knowledge_sources ?? 0,
      icon: BookOpen,
      change: null,
      color: "text-purple-500",
    },
  ]

  return (
    <div className="space-y-6">
      {/* Welcome section */}
      <div>
        <h2 className="text-2xl font-bold">Welcome back!</h2>
        <p className="text-muted-foreground">
          Here's what's happening with your AI assistant today.
        </p>
      </div>

      {/* Stats grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <Card key={stat.title}>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {stat.title}
              </CardTitle>
              <stat.icon className={`h-5 w-5 ${stat.color}`} />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">
                {loading ? (
                  <span className="animate-pulse bg-secondary rounded w-16 h-8 inline-block" />
                ) : (
                  stat.value
                )}
              </div>
              {stat.change && (
                <p className="text-xs text-muted-foreground flex items-center gap-1 mt-1">
                  <TrendingUp className="h-3 w-3 text-green-500" />
                  {stat.change}
                </p>
              )}
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Quick actions */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Quick Actions</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <a
              href="/dashboard/conversations"
              className="flex items-center gap-3 p-3 rounded-lg bg-secondary/50 hover:bg-secondary transition-colors"
            >
              <MessageSquare className="h-5 w-5 text-blue-500" />
              <div>
                <p className="font-medium">View Conversations</p>
                <p className="text-sm text-muted-foreground">
                  See all chat interactions
                </p>
              </div>
            </a>
            <a
              href="/dashboard/leads"
              className="flex items-center gap-3 p-3 rounded-lg bg-secondary/50 hover:bg-secondary transition-colors"
            >
              <Users className="h-5 w-5 text-green-500" />
              <div>
                <p className="font-medium">Manage Leads</p>
                <p className="text-sm text-muted-foreground">
                  Review captured contacts
                </p>
              </div>
            </a>
            <a
              href="/dashboard/knowledge"
              className="flex items-center gap-3 p-3 rounded-lg bg-secondary/50 hover:bg-secondary transition-colors"
            >
              <BookOpen className="h-5 w-5 text-purple-500" />
              <div>
                <p className="font-medium">Knowledge Base</p>
                <p className="text-sm text-muted-foreground">
                  Add or manage content sources
                </p>
              </div>
            </a>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Recent Activity</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <div className="w-2 h-2 rounded-full bg-green-500" />
                <div className="flex-1">
                  <p className="text-sm">Widget is active and responding</p>
                  <p className="text-xs text-muted-foreground flex items-center gap-1">
                    <Clock className="h-3 w-3" /> Just now
                  </p>
                </div>
              </div>
              {data?.week_conversations && data.week_conversations > 0 ? (
                <div className="flex items-center gap-3">
                  <div className="w-2 h-2 rounded-full bg-blue-500" />
                  <div className="flex-1">
                    <p className="text-sm">
                      {data.week_conversations} conversation{data.week_conversations > 1 ? "s" : ""} this week
                    </p>
                    <p className="text-xs text-muted-foreground flex items-center gap-1">
                      <Clock className="h-3 w-3" /> Past 7 days
                    </p>
                  </div>
                </div>
              ) : (
                <div className="flex items-center gap-3">
                  <div className="w-2 h-2 rounded-full bg-gray-400" />
                  <div className="flex-1">
                    <p className="text-sm text-muted-foreground">No recent conversations</p>
                    <p className="text-xs text-muted-foreground">
                      Start chatting to see activity
                    </p>
                  </div>
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
