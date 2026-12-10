import { describe, expect, it } from "vitest";
import type { Job, SongProgress } from "../types/api";
import { breakdownLabel, countJobs, findPreviewJob } from "./jobs";

function makeJob(overrides: Partial<Job> = {}): Job {
  return {
    id: "job00001",
    url: "https://www.youtube.com/watch?v=abc",
    mode: "audio",
    status: "queued",
    progress: 0,
    current_title: "",
    cancel_requested: false,
    created_at: "2026-01-01T00:00:00Z",
    updated_at: "2026-01-01T00:00:00Z",
    audio_format: "mp3",
    audio_quality: "320",
    video_quality: "best",
    folder: "",
    is_playlist: false,
    ...overrides,
  };
}

const song: SongProgress = {
  index: 1,
  total: 2,
  title: "Una canción",
  status: "completed",
  progress: 100,
};

describe("countJobs", () => {
  it("groups jobs by status", () => {
    const jobs = [
      makeJob({ id: "1", status: "queued" }),
      makeJob({ id: "2", status: "downloading" }),
      makeJob({ id: "3", status: "completed" }),
      makeJob({ id: "4", status: "error" }),
      makeJob({ id: "5", status: "cancelled" }),
    ];

    expect(countJobs(jobs)).toEqual({
      total: 5,
      queued: 1,
      active: 1,
      completed: 1,
      error: 1,
      cancelled: 1,
    });
  });

  it("returns zeroed counts for an empty queue", () => {
    expect(countJobs([])).toMatchObject({ total: 0, active: 0, completed: 0 });
  });
});

describe("breakdownLabel", () => {
  it("describes audio and video counts", () => {
    const jobs = [
      makeJob({ id: "1", mode: "audio" }),
      makeJob({ id: "2", mode: "audio" }),
      makeJob({ id: "3", mode: "video" }),
    ];
    expect(breakdownLabel(jobs)).toBe("2 canciones · 1 video");
  });

  it("falls back to a generic element count", () => {
    expect(breakdownLabel([makeJob()])).toBe("1 canción");
    expect(breakdownLabel([])).toBe("0 elementos");
  });
});

describe("findPreviewJob", () => {
  it("prefers an active playlist", () => {
    const completed = makeJob({
      id: "done",
      is_playlist: true,
      status: "completed",
      songs: [song],
    });
    const active = makeJob({
      id: "active",
      is_playlist: true,
      status: "downloading",
      songs: [song],
    });

    expect(findPreviewJob([completed, active])?.id).toBe("active");
  });

  it("falls back to the first playlist and ignores empty ones", () => {
    const empty = makeJob({ id: "empty", is_playlist: true, songs: [] });
    const playlist = makeJob({
      id: "list",
      is_playlist: true,
      status: "completed",
      songs: [song],
    });

    expect(findPreviewJob([empty, playlist])?.id).toBe("list");
  });

  it("returns null when there is nothing to preview", () => {
    expect(findPreviewJob([makeJob()])).toBeNull();
    expect(findPreviewJob([])).toBeNull();
  });
});
