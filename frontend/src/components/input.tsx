import { InputHTMLAttributes, forwardRef } from "react";
import clsx from "clsx";

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(
  ({ className, ...props }, ref) => (
    <input
      ref={ref}
      className={clsx(
        "w-full rounded-md border border-base-600 bg-base-800 px-3 py-2 text-sm text-ink-100",
        "placeholder:text-ink-500 focus:border-wire focus:outline-none focus:ring-1 focus:ring-wire",
        className
      )}
      {...props}
    />
  )
);
Input.displayName = "Input";
