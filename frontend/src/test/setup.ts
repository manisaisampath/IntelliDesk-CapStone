import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";
import { clearSessionTokens } from "../services/api";

afterEach(() => {
  cleanup();
  clearSessionTokens();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});
