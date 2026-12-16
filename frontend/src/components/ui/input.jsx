import * as React from "react"
import { cn } from "@/lib/utils"
import { useNumberBox } from "@/hooks/useNumberBox"
import { EntryDate } from "./entry-date"

const Input = React.forwardRef(({ className, type, entry, ...props }, ref) => {
  const numberBox = useNumberBox(type, props);
  const look = cn(
        "flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-base shadow-sm transition-colors file:border-0 file:bg-transparent file:text-sm file:font-medium file:text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50 md:text-sm",
        className
      );
  if (entry && type === "date") return <EntryDate {...props} className={look} inputRef={ref} />;   // an entry's day: today + 3 days before (owner 2026-12-16)
  return (
    <input type={type} className={look} ref={ref} {...props} {...numberBox} />
  );
})
Input.displayName = "Input"

export { Input }
