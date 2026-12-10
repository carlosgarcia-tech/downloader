import { describe, expect, it } from "vitest";
import { pluralize, truncate } from "./text";

describe("pluralize", () => {
  it("keeps the singular form for one item", () => {
    expect(pluralize(1, "canción", "canciones")).toBe("1 canción");
  });

  it("uses the plural form for other counts", () => {
    expect(pluralize(0, "canción", "canciones")).toBe("0 canciones");
    expect(pluralize(3, "canción", "canciones")).toBe("3 canciones");
  });

  it("defaults the plural to singular + s", () => {
    expect(pluralize(2, "video")).toBe("2 videos");
  });
});

describe("truncate", () => {
  it("returns short strings untouched", () => {
    expect(truncate("hola", 10)).toBe("hola");
  });

  it("clips long strings to the maximum length including the ellipsis", () => {
    const result = truncate("una canción muy larga", 8);
    expect(result).toBe("una can…");
    expect(result).toHaveLength(8);
  });
});
