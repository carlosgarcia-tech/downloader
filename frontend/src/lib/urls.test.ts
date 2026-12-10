import { describe, expect, it } from "vitest";
import { invalidUrls, isValidYouTubeUrl, parseUrls } from "./urls";

describe("parseUrls", () => {
  it("trims, drops empty lines and removes duplicates", () => {
    const raw = "  https://youtu.be/1 \n\nhttps://youtu.be/1\nhttps://youtu.be/2\n";
    expect(parseUrls(raw)).toEqual(["https://youtu.be/1", "https://youtu.be/2"]);
  });

  it("returns an empty array for blank input", () => {
    expect(parseUrls("  \n \n")).toEqual([]);
  });
});

describe("isValidYouTubeUrl", () => {
  it.each([
    "https://www.youtube.com/watch?v=abc",
    "https://youtube.com/watch?v=abc",
    "http://youtu.be/abc",
    "https://music.youtube.com/playlist?list=PL123",
    "https://m.youtube.com/watch?v=abc",
  ])("accepts %s", (url) => {
    expect(isValidYouTubeUrl(url)).toBe(true);
  });

  it.each([
    "https://evil.com/video",
    "https://evilyoutube.com/watch?v=abc",
    "https://youtube.evil.com/watch?v=abc",
    "ftp://youtube.com/video",
    "not-a-url",
    "",
  ])("rejects %s", (url) => {
    expect(isValidYouTubeUrl(url)).toBe(false);
  });
});

describe("invalidUrls", () => {
  it("preserves input order and only returns failures", () => {
    const urls = ["https://youtu.be/1", "https://evil.com", "https://youtu.be/2"];
    expect(invalidUrls(urls)).toEqual(["https://evil.com"]);
  });
});
