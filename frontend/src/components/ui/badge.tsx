import * as React from "react";
import { cn } from "@/lib/utils";

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: "default" | "critical" | "warning" | "success" | "info" | "outline";
}

export function getRiskVariant(riskTier: string): BadgeProps["variant"] {
  if (riskTier === "High") return "critical";
  if (riskTier === "Medium") return "warning";
  if (riskTier === "Low") return "success";
  return "default";
}

export function Badge({ className, variant = "default", ...props }: BadgeProps) {
  const variants = {
    default: "bg-light-surface-container text-light-on-surface",
    critical: "bg-critical-container text-on-critical-container",
    warning: "bg-warning-container text-on-warning-container",
    success: "bg-success-container text-on-success-container",
    info: "bg-info-container text-on-info-container",
    outline: "border border-light-outline-variant text-light-on-surface-variant",
  };

  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-0.5 font-body text-label-sm transition-colors",
        variants[variant],
        className
      )}
      {...props}
    />
  );
}
