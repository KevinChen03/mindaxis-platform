import { useEffect, useState } from "react";

export function useAsyncData(loader, deps = []) {
  const [state, setState] = useState({ loading: true, data: null, error: "" });

  useEffect(() => {
    let alive = true;
    setState((current) => ({ ...current, loading: true, error: "" }));
    loader()
      .then((data) => {
        if (alive) setState({ loading: false, data, error: "" });
      })
      .catch((error) => {
        if (alive) setState({ loading: false, data: null, error: error.message || "请求失败" });
      });
    return () => {
      alive = false;
    };
  }, deps);

  return state;
}

export function formDataFromEvent(event) {
  event.preventDefault();
  return new FormData(event.currentTarget);
}
