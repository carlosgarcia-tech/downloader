import { describe, expect, it } from "vitest";
import { formatEta, formatPercent, formatSpeed } from "./format";

describe("formatSpeed", () => {
  it("returns an empty string for missing or zero values", () => {
    expect(formatSpeed()).toBe("");
    expect(formatSpeed(0)).toBe("");
    expect(formatSpeed(-10)).toBe("");
  });

  it("formats kilobytes per second", () => {
    expect(formatSpeed(500 * 1024)).toBe("500 KB/s");
  });

  it("formats megabytes per second", () => {
    expect(formatSpeed(2.5 * 1024 * 1024)).toBe("2.5 MB/s");
  });
});

describe("formatEta", () => {
  it("returns an empty string for missing or negative values", () => {
    expect(formatEta()).toBe("");
    expect(formatEta(-1)).toBe("");
  });

  it("formats minutes and padded seconds", () => {
    expect(formatEta(0)).toBe("0:00");
    expect(formatEta(125)).toBe("2:05");
    expect(formatEta(3600)).toBe("60:00");
  });
});

describe("formatPercent", () => {
  it("rounds and clamps between 0 and 100", () => {
    expect(formatPercent(42.4)).toBe("42%");
    expect(formatPercent(-5)).toBe("0%");
    expect(formatPercent(150)).toBe("100%");
  });
});
