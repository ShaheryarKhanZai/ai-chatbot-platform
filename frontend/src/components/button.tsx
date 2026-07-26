import { ButtonHTMLAttributes } from "react";
import clsx from "clsx";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "danger";
}

export function Button({ variant = "primary", className, ...props }: ButtonProps) {
  return (
    <button
      className={clsx(
        "inline-flex items-center justify-center gap-2 rounded-md px-4 py-2 text-sm font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed",
        variant === "primary" && "bg-wire text-white hover:bg-wire/90",
        variant === "secondary" && "bg-base-800 text-ink-100 border border-base-600 hover:bg-base-700",
        variant === "ghost" && "text-ink-300 hover:text-ink-100 hover:bg-base-800",
        variant === "danger" && "bg-transparent text-red-400 border border-red-900 hover:bg-red-950",
        className
      )}
      {...props}
    />
  );
}
