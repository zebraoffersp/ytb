import { useEffect, useState } from "react";
import { fetchHealth, type Health } from "./api/health";
import { WorldCanvas } from "./world/WorldCanvas";

type Connection = { state: "connecting" | "disconnected" } | { state: "connected"; health: Health };

export function App() {
  const [connection, setConnection] = useState<Connection>({ state: "connecting" });

  useEffect(() => {
    const controller = new AbortController();
    fetchHealth(controller.signal)
      .then((health) => setConnection({ state: "connected", health }))
      .catch(() => {
        if (!controller.signal.aborted) setConnection({ state: "disconnected" });
      });
    return () => controller.abort();
  }, []);

  return (
    <main>
      <h1>Project Genesis V1</h1>
      <p>The dashboard is not implemented yet (planned for M4), so there is no world data to show.</p>
      <p role="status">
        API: {connection.state}
        {connection.state === "connected" && ` (engine ${connection.health.engine_version})`}
      </p>
      <WorldCanvas />
    </main>
  );
}
