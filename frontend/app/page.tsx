"use client";

import { AppProvider, useApp } from "@/components/AppProvider";
import LeftNav from "@/components/LeftNav";
import TopBar from "@/components/TopBar";
import Dashboard from "@/components/Dashboard";
import ClientsList from "@/components/ClientsList";
import ClientProfile from "@/components/ClientProfile";
import TasksPage from "@/components/TasksPage";
import ResourcesPage from "@/components/ResourcesPage";
import Assistant from "@/components/Assistant";
import LiveSession from "@/components/LiveSession";
import type { ScreenName } from "@/lib/types";

function Shell() {
  const { screen } = useApp();
  const cls = (name: ScreenName) => "screen" + (screen === name ? " active" : "");

  // All screens stay mounted so their state (chat, live session) survives navigation.
  return (
    <div className="shell">
      <LeftNav />
      <div className="workarea">
        <TopBar />
        <div className="screens">
          <section className={cls("dashboard")}>
            <Dashboard />
          </section>
          <section className={cls("clients")}>
            <ClientsList />
          </section>
          <section className={cls("client")}>
            <ClientProfile />
          </section>
          <section className={cls("tasks")}>
            <TasksPage />
          </section>
          <section className={cls("resources")}>
            <ResourcesPage />
          </section>
          <section className={cls("assistant")}>
            <Assistant />
          </section>
          <section className={cls("session")}>
            <LiveSession />
          </section>
        </div>
      </div>
    </div>
  );
}

export default function Page() {
  return (
    <AppProvider>
      <Shell />
    </AppProvider>
  );
}
