"use client";

import { createContext, useContext, useState, type ReactNode } from "react";
import type { ScreenName } from "@/lib/types";

type TaskStatus = Record<string, "done" | "upcoming">;

interface AppCtx {
  screen: ScreenName;
  go: (s: ScreenName) => void;
  activeId: string;
  loadSession: (id: string) => void;
  profileId: string;
  openClient: (id: string) => void;
  navMini: boolean;
  toggleNav: () => void;
  taskStatus: TaskStatus;
  toggleTask: (id: string) => void;
}

const Ctx = createContext<AppCtx | null>(null);

export function useApp(): AppCtx {
  const c = useContext(Ctx);
  if (!c) throw new Error("useApp must be used within <AppProvider>");
  return c;
}

export function AppProvider({ children }: { children: ReactNode }) {
  const [screen, setScreen] = useState<ScreenName>("dashboard");
  const [activeId, setActiveId] = useState("tan");
  const [profileId, setProfileId] = useState("tan");
  const [navMini, setNavMini] = useState(false);
  const [taskStatus, setTaskStatus] = useState<TaskStatus>({});

  const go = (s: ScreenName) => setScreen(s);
  const loadSession = (id: string) => setActiveId(id);
  const openClient = (id: string) => {
    setProfileId(id);
    setScreen("client");
  };
  const toggleNav = () => setNavMini((v) => !v);
  const toggleTask = (id: string) =>
    setTaskStatus((m) => ({ ...m, [id]: (m[id] ?? "upcoming") === "done" ? "upcoming" : "done" }));

  return (
    <Ctx.Provider
      value={{ screen, go, activeId, loadSession, profileId, openClient, navMini, toggleNav, taskStatus, toggleTask }}
    >
      {children}
    </Ctx.Provider>
  );
}
