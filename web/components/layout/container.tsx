import { cn } from "@/lib/utils";
import type { ComponentProps } from "react";

/** Max 1200px wide content column with page gutters. */
export function Container({ className, ...props }: ComponentProps<"div">) {
  return <div className={cn("mx-auto w-full max-w-content px-4 sm:px-6", className)} {...props} />;
}

/** 12-column grid with 24px gutters. */
export function Grid({ className, ...props }: ComponentProps<"div">) {
  return <div className={cn("grid grid-cols-12 gap-6", className)} {...props} />;
}
