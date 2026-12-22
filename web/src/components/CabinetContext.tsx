import { createContext, useContext, useMemo, useState, type ReactNode } from "react";

/** How a page wants a compartment drawn in the cabinet panel. */
export type SlotMark = "best" | "fit" | "busy" | "nofit";

interface CabinetFocus {
  selected: number | null;
  select: (slot: number | null) => void;
  /** Set by the deposit page while it is sizing an item; null elsewhere. */
  marks: Record<number, SlotMark> | null;
  setMarks: (marks: Record<number, SlotMark> | null) => void;
}

const Ctx = createContext<CabinetFocus | null>(null);

/** Shares the selected compartment between the cabinet panel and the page beside it. */
export function CabinetFocusProvider({ children }: { children: ReactNode }) {
  const [selected, select] = useState<number | null>(null);
  const [marks, setMarks] = useState<Record<number, SlotMark> | null>(null);
  const value = useMemo(() => ({ selected, select, marks, setMarks }), [selected, marks]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useCabinetFocus(): CabinetFocus {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useCabinetFocus must be used inside <CabinetFocusProvider>");
  return ctx;
}
