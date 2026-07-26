import { HTMLAttributes } from "react";
import clsx from "clsx";

export function Card({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={clsx("rounded-lg border border-base-700 bg-base-900/60 backdrop-blur-sm", className)}
      {...props}
    />
  );
}
