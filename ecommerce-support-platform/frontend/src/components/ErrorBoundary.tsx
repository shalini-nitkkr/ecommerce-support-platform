import { Component, type ErrorInfo, type ReactNode } from "react";

interface State { error: Error | null }

/** Shows the error on screen instead of a blank page if any component crashes while rendering. */
export default class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("UI crashed:", error, info.componentStack);
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className="mx-auto max-w-2xl p-6">
        <div role="alert" className="rounded-lg border border-rose-300 bg-rose-50 p-5 text-rose-900">
          <h1 className="text-lg font-bold">Something went wrong on this page</h1>
          <p className="mt-2 text-sm">Please send this message to the developer:</p>
          <pre className="mt-3 overflow-x-auto whitespace-pre-wrap rounded bg-white p-3 text-xs text-ink-900">
            {this.state.error.name}: {this.state.error.message}
            {"\n\n"}
            {this.state.error.stack?.split("\n").slice(1, 6).join("\n")}
          </pre>
          <div className="mt-4 flex gap-2">
            <button className="btn-primary" onClick={() => window.location.reload()}>Reload page</button>
            <a className="btn-secondary" href="/">Go to dashboard</a>
          </div>
        </div>
      </div>
    );
  }
}
