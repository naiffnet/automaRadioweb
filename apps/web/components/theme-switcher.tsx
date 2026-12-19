"use client"

import * as React from "react"
import { useTheme } from "next-themes"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Moon, Sun, Palette, Check } from "lucide-react"
import { cn } from "@/lib/utils"

interface ThemeSwitcherProps {
  compact?: boolean
  variant?: "icon" | "segmented"
  className?: string
}

export function ThemeSwitcher({
  compact = false,
  variant = "icon",
  className,
}: ThemeSwitcherProps) {
  const { theme, setTheme } = useTheme()
  const [mounted, setMounted] = React.useState(false)

  React.useEffect(() => {
    setMounted(true)
  }, [])

  const currentTheme = mounted ? (theme || "light") : "light"

  // Segmented Variant: Clear 3-way toggle with visible labels
  if (variant === "segmented" && !compact) {
    return (
      <div
        className={cn(
          "grid grid-cols-3 gap-1 p-1 rounded-lg bg-sidebar-accent/50 border border-sidebar-border text-sidebar-foreground",
          className
        )}
        role="group"
        aria-label="Selecionar tema da interface"
      >
        <button
          type="button"
          onClick={() => setTheme("light")}
          className={cn(
            "flex items-center justify-center gap-1.5 py-1.5 px-2 rounded-md text-xs font-medium transition-all select-none",
            currentTheme === "light"
              ? "bg-background text-foreground shadow-sm font-semibold border border-border"
              : "text-sidebar-foreground/75 hover:text-sidebar-foreground hover:bg-sidebar-accent/60"
          )}
          title="Tema Claro (Branco/Neutro)"
        >
          <Sun className="h-3.5 w-3.5 text-amber-500 fill-amber-500/20" />
          <span>Claro</span>
        </button>

        <button
          type="button"
          onClick={() => setTheme("dark")}
          className={cn(
            "flex items-center justify-center gap-1.5 py-1.5 px-2 rounded-md text-xs font-medium transition-all select-none",
            currentTheme === "dark"
              ? "bg-background text-foreground shadow-sm font-semibold border border-border"
              : "text-sidebar-foreground/75 hover:text-sidebar-foreground hover:bg-sidebar-accent/60"
          )}
          title="Tema Escuro (Dark Mode)"
        >
          <Moon className="h-3.5 w-3.5 text-sky-400 fill-sky-400/20" />
          <span>Escuro</span>
        </button>

        <button
          type="button"
          onClick={() => setTheme("colorful")}
          className={cn(
            "flex items-center justify-center gap-1.5 py-1.5 px-2 rounded-md text-xs font-medium transition-all select-none",
            currentTheme === "colorful"
              ? "bg-background text-foreground shadow-sm font-semibold border border-border"
              : "text-sidebar-foreground/75 hover:text-sidebar-foreground hover:bg-sidebar-accent/60"
          )}
          title="Tema Colorido (Vibrante Neon)"
        >
          <Palette className="h-3.5 w-3.5 text-pink-500 fill-pink-500/20" />
          <span>Cores</span>
        </button>
      </div>
    )
  }

  // Icon / Dropdown Variant
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="outline"
          size={compact ? "sm" : "icon"}
          className={cn(
            "relative h-9 w-9 p-0 rounded-lg bg-sidebar-accent/60 hover:bg-sidebar-accent border-sidebar-border text-sidebar-foreground shadow-sm transition-all focus-visible:ring-1",
            className
          )}
          title={`Tema atual: ${currentTheme === "light" ? "Claro" : currentTheme === "dark" ? "Escuro" : "Colorido"}. Clique para alterar.`}
          aria-label="Alternar tema visual"
        >
          {currentTheme === "dark" ? (
            <Moon className="h-[1.15rem] w-[1.15rem] text-sky-400 fill-sky-400/20 transition-all" />
          ) : currentTheme === "colorful" ? (
            <Palette className="h-[1.15rem] w-[1.15rem] text-pink-500 fill-pink-500/20 transition-all" />
          ) : (
            <Sun className="h-[1.15rem] w-[1.15rem] text-amber-500 fill-amber-500/20 transition-all" />
          )}
          <span className="sr-only">Alternar tema</span>
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-40 bg-popover text-popover-foreground border shadow-xl">
        <DropdownMenuItem
          onClick={() => setTheme("light")}
          className="cursor-pointer font-medium flex items-center justify-between py-2"
        >
          <div className="flex items-center gap-2">
            <Sun className="h-4 w-4 text-amber-500" />
            <span>Claro</span>
          </div>
          {currentTheme === "light" && <Check className="h-3.5 w-3.5 text-primary" />}
        </DropdownMenuItem>

        <DropdownMenuItem
          onClick={() => setTheme("dark")}
          className="cursor-pointer font-medium flex items-center justify-between py-2"
        >
          <div className="flex items-center gap-2">
            <Moon className="h-4 w-4 text-sky-400" />
            <span>Escuro</span>
          </div>
          {currentTheme === "dark" && <Check className="h-3.5 w-3.5 text-primary" />}
        </DropdownMenuItem>

        <DropdownMenuItem
          onClick={() => setTheme("colorful")}
          className="cursor-pointer font-medium flex items-center justify-between py-2"
        >
          <div className="flex items-center gap-2">
            <Palette className="h-4 w-4 text-pink-500" />
            <span>Colorido</span>
          </div>
          {currentTheme === "colorful" && <Check className="h-3.5 w-3.5 text-primary" />}
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
