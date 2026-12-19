import type React from "react"
import { cn } from "@/lib/utils"

interface DashboardHeaderProps extends React.HTMLAttributes<HTMLDivElement> {
  heading: string
  text?: string
  children?: React.ReactNode
}

export function DashboardHeader({ heading, text, children, className, ...props }: DashboardHeaderProps) {
  return (
    <div
      className={cn(
        "flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-4 border-b border-border/40",
        className
      )}
      {...props}
    >
      <div className="space-y-1">
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-foreground font-heading">
          {heading}
        </h1>
        {text && <p className="text-sm sm:text-base text-muted-foreground">{text}</p>}
      </div>
      {children && (
        <div className="flex items-center gap-2 flex-wrap sm:flex-nowrap">
          {children}
        </div>
      )}
    </div>
  )
}

