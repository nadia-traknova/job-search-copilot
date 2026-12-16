import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// Testing Library only auto-cleans when test APIs are globals; we import them explicitly,
// so unmount whatever each test rendered before the next one runs.
afterEach(() => {
  cleanup();
});
