import * as React from "react";
import { cn } from "@/lib/utils";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "outline" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "primary", size = "md", ...props }, ref) => {
    const variants = {
      primary:
        "bg-gradient-to-r from-indigo-600 to-blue-600 text-white shadow-sm hover:from-indigo-700 hover:to-blue-700",
      secondary:
        "bg-slate-900 text-white shadow-sm hover:bg-slate-800",
      outline:
        "border border-slate-200 bg-white hover:bg-slate-50 text-slate-800 shadow-2xs",
      ghost:
        "bg-transparent hover:bg-slate-100 text-slate-700",
      danger:
        "bg-rose-600 text-white shadow-sm hover:bg-rose-700",
    };
    const sizes = {
      sm: "h-8 px-3 text-label-sm rounded-lg",
      md: "h-9 px-4 text-label-md rounded-lg",
      lg: "h-11 px-6 text-label-lg rounded-xl",
    };

    return (
      <button
        ref={ref}
        className={cn(
          "inline-flex items-center justify-center gap-2 font-body font-medium transition-all cursor-pointer active:scale-[0.99] disabled:opacity-50 disabled:pointer-events-none",
          variants[variant],
          sizes[size],
          className
        )}
        {...props}
      />
    );
  }
);
Button.displayName = "Button";
