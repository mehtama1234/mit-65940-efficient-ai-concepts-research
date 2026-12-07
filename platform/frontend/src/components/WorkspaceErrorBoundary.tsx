import { Component, type ErrorInfo, type ReactNode } from "react";

interface Props {
  workspaceName: string;
  children: ReactNode;
}

interface State {
  hasError: boolean;
  errorMessage: string;
}

export class WorkspaceErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, errorMessage: "" };

  static getDerivedStateFromError(error: Error): State {
    return {
      hasError: true,
      errorMessage: error.message || "Unexpected rendering error in this workspace.",
    };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error(`[RooflineOS:${this.props.workspaceName}]`, error, info.componentStack);
  }

  componentDidUpdate(prevProps: Props) {
    if (prevProps.workspaceName !== this.props.workspaceName && this.state.hasError) {
      this.setState({ hasError: false, errorMessage: "" });
    }
  }

  render() {
    if (this.state.hasError) {
      return (
        <section className="card" role="alert" data-testid="workspace-error-boundary">
          <h2>Workspace Recovery Required ({this.props.workspaceName})</h2>
          <p className="muted">
            This workspace encountered an unexpected client error while rendering. Other workspaces remain available.
          </p>
          <pre className="code-box">{this.state.errorMessage}</pre>
          <div style={{ marginTop: "0.85rem", display: "flex", gap: "0.5rem" }}>
            <button
              type="button"
              className="btn-primary"
              onClick={() => this.setState({ hasError: false, errorMessage: "" })}
            >
              Reset Workspace
            </button>
          </div>
        </section>
      );
    }
    return this.props.children;
  }
}
