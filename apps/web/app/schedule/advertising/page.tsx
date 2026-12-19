import type { Metadata } from "next"
import { DashboardShell } from "@/components/dashboard/dashboard-shell"
import { AdvertisingDashboard } from "@/components/schedule/advertising-dashboard"

export const metadata: Metadata = {
  title: "Inserções Publicitárias | Rádio Online",
  description: "Gerencie as inserções publicitárias da sua rádio",
}

export default function AdvertisingPage() {
  return (
    <DashboardShell>
      <AdvertisingDashboard />
    </DashboardShell>
  )
}

