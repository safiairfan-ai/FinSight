import { createContext, useContext } from "react";
import type { Entry, RecordData as R } from "./lib";
export type Work = {
  page: string;
  m: R | null;
  item: R | null;
  entries: Entry[];
  busy: string;
  go: (p: string) => void;
  open: (id: number) => void;
  remove: (id: number) => void;
  run: (msg: string, fn: () => Promise<void>) => Promise<void>;
  show: (row: R) => void;
  generate: (path: string, q: any, msg?: string) => void;
};
export const Workspace = createContext<Work>(null!);
export const useWork = () => useContext(Workspace);
