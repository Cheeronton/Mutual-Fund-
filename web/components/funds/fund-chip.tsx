import { X } from "lucide-react";
import { fundColor } from "@/lib/palette";

/** Colour dot + letter + name + remove button. The letter means colour is never the only cue. */
export function FundChip({ index, name, onRemove }: { index: number; name: string; onRemove: () => void }) {
  const { color, key } = fundColor(index);
  return (
    <li className="inline-flex max-w-full items-center gap-2 rounded-full border bg-card py-1 pr-1 pl-2 text-sm">
      <FundMarker color={color} letter={key} />
      <span className="truncate">{name}</span>
      <button
        type="button"
        onClick={onRemove}
        aria-label={`Remove ${name}`}
        className="transition-ui inline-flex size-6 shrink-0 items-center justify-center rounded-full text-muted-foreground hover:bg-muted hover:text-foreground"
      >
        <X className="size-3.5" aria-hidden />
      </button>
    </li>
  );
}

export function FundMarker({ color, letter }: { color: string; letter: string }) {
  return (
    <span className="inline-flex shrink-0 items-center gap-1" aria-hidden>
      <span className="size-2.5 rounded-full ring-1 ring-foreground/20" style={{ backgroundColor: color }} />
      <span className="num text-xs font-semibold text-muted-foreground">{letter}</span>
    </span>
  );
}
