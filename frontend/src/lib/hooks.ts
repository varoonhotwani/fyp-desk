import { type FormEvent, useCallback, useEffect, useState } from "react";
import { ApiError, api } from "./api";

const messageOf = (error: unknown) =>
  error instanceof ApiError ? error.message : "Something went wrong. Reload the page and try again.";

/** Load data from the API. The old data stays on screen while it reloads. */
export function useLoad<T>(path: string) {
  const [state, setState] = useState<{ path: string; data?: T; error?: string }>({ path });
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let current = true;
    api
      .get<T>(path)
      .then((data) => current && setState({ path, data }))
      .catch((error) => current && setState({ path, error: messageOf(error) }));
    return () => {
      current = false;
    };
  }, [path, version]);

  const reload = useCallback(() => setVersion((v) => v + 1), []);
  const fresh = state.path === path;
  return { data: fresh ? state.data : undefined, error: fresh ? state.error : undefined, reload };
}

/** Run a change, and keep track of whether it is busy or failed. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run(action: () => Promise<unknown>): Promise<boolean> {
    setBusy(true);
    setError(null);
    try {
      await action();
      return true;
    } catch (e) {
      setError(messageOf(e));
      return false;
    } finally {
      setBusy(false);
    }
  }
  return { busy, error, run };
}

/** Read a submitted form as text values. */
export function readForm(event: FormEvent<HTMLFormElement>): Record<string, string> {
  event.preventDefault();
  return Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
}
