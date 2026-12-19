"use client"

import React, { useEffect, useState, useTransition } from "react"
import { usePathname, useSearchParams } from "next/navigation"

export function RouteProgressBar() {
  const pathname = usePathname()
  const searchParams = useSearchParams()
  const [isNavigating, setIsNavigating] = useState(false)
  const [progress, setProgress] = useState(0)

  // When pathname or searchParams change, navigation has landed
  useEffect(() => {
    if (isNavigating) {
      setProgress(100)
      const t = setTimeout(() => {
        setIsNavigating(false)
        setProgress(0)
      }, 200)
      return () => clearTimeout(t)
    }
  }, [pathname, searchParams])

  // Safety fallback: if navigation stalls for more than 4s, clear bar
  useEffect(() => {
    if (isNavigating) {
      const fallback = setTimeout(() => {
        setIsNavigating(false)
        setProgress(0)
      }, 4000)
      return () => clearTimeout(fallback)
    }
  }, [isNavigating])

  useEffect(() => {
    const handleLinkClick = (e: MouseEvent) => {
      const target = (e.target as HTMLElement).closest("a")
      if (!target) return

      const href = target.getAttribute("href")
      if (!href) return

      // Ignore external links, anchor hashes, downloads, or modified clicks
      if (
        href.startsWith("http") ||
        href.startsWith("#") ||
        href.startsWith("mailto:") ||
        href.startsWith("tel:") ||
        target.hasAttribute("download") ||
        target.getAttribute("target") === "_blank" ||
        e.ctrlKey ||
        e.metaKey ||
        e.shiftKey ||
        e.altKey
      ) {
        return
      }

      // If navigation is to a different route, trigger instant progress bar
      try {
        const dest = new URL(href, window.location.origin)
        if (dest.pathname !== window.location.pathname || dest.search !== window.location.search) {
          setIsNavigating(true)
          setProgress(30)
          const p1 = setTimeout(() => setProgress((prev) => (prev < 70 ? 70 : prev)), 80)
          const p2 = setTimeout(() => setProgress((prev) => (prev < 90 ? 90 : prev)), 250)
          return () => {
            clearTimeout(p1)
            clearTimeout(p2)
          }
        }
      } catch {
        // Ignore invalid URLs
      }
    }

    document.addEventListener("click", handleLinkClick, { capture: true })
    return () => document.removeEventListener("click", handleLinkClick, { capture: true })
  }, [])

  if (!isNavigating && progress === 0) return null

  return (
    <div
      className="fixed top-0 left-0 right-0 z-[9999] h-1 pointer-events-none bg-transparent"
      role="progressbar"
      aria-hidden="true"
    >
      <div
        className="h-full bg-gradient-to-r from-blue-500 via-indigo-500 to-emerald-400 shadow-[0_0_12px_rgba(59,130,246,0.8)]"
        style={{
          width: `${progress}%`,
          opacity: progress === 100 ? 0 : 1,
          transition: progress === 100 ? "width 150ms ease-out, opacity 200ms ease 100ms" : "width 250ms cubic-bezier(0.4, 0, 0.2, 1)",
        }}
      />
    </div>
  )
}
