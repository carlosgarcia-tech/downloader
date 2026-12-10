import { describe, expect, it } from "vitest";
import {
  canCancel,
  isActiveStatus,
  isRetryable,
  isTerminalStatus,
  statusLabel,
  statusTone,
} from "./status";

describe("statusLabel", () => {
  it("maps known statuses to Spanish labels", () => {
    expect(statusLabel("downloading")).toBe("Descargando");
    expect(statusLabel("completed")).toBe("Completado");
    expect(statusLabel("pending")).toBe("En espera");
  });

  it("falls back to the raw value", () => {
    expect(statusLabel("unknown")).toBe("unknown");
  });
});

describe("statusTone", () => {
  it.each([
    ["queued", "neutral"],
    ["starting", "active"],
    ["downloading", "active"],
    ["processing", "warning"],
    ["completed", "success"],
    ["error", "danger"],
    ["cancelled", "neutral"],
  ])("maps %s to %s", (status, tone) => {
    expect(statusTone(status)).toBe(tone);
  });
});

describe("status predicates", () => {
  it("recognises active statuses", () => {
    expect(isActiveStatus("downloading")).toBe(true);
    expect(isActiveStatus("completed")).toBe(false);
  });

  it("recognises terminal statuses", () => {
    expect(isTerminalStatus("completed")).toBe(true);
    expect(isTerminalStatus("error")).toBe(true);
    expect(isTerminalStatus("queued")).toBe(false);
  });

  it("allows cancelling queued and active jobs only", () => {
    expect(canCancel("queued")).toBe(true);
    expect(canCancel("processing")).toBe(true);
    expect(canCancel("completed")).toBe(false);
    expect(canCancel("error")).toBe(false);
  });

  it("only retries failed or cancelled jobs", () => {
    expect(isRetryable("error")).toBe(true);
    expect(isRetryable("cancelled")).toBe(true);
    expect(isRetryable("downloading")).toBe(false);
  });
});
