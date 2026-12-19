import type React from "react"
import { cn } from "@/lib/utils"

interface DashboardShellProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode
}

export function DashboardShell({ children, className, ...props }: DashboardShellProps) {
  return (
    <div
      className={cn(
        "flex-1 flex flex-col gap-6 p-4 sm:p-6 md:p-8 lg:p-10 max-w-[1600px] w-full mx-auto",
        className
      )}
      {...props}
    >
      {children}
    </div>
  )
}

