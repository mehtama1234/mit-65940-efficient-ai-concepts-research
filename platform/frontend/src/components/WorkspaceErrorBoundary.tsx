import type { ReactNode } from "react";
import { PanelBoundary } from "@mehtama1234/signal-desk-ui/editor";

interface Props {
  workspaceName: string;
  children: ReactNode;
}

export function WorkspaceErrorBoundary({ workspaceName, children }: Props) {
  return (
    <div data-testid="workspace-error-boundary">
      <PanelBoundary
        key={workspaceName}
        title={workspaceName}
        mode="editor"
        stillWorks="Other RooflineOS workspaces and the Signal-Desk Studio handoff remain available."
        onError={(error, info) => {
          console.error(`[RooflineOS:${workspaceName}]`, error, info.componentStack);
        }}
      >
        {children}
      </PanelBoundary>
    </div>
  );
}
