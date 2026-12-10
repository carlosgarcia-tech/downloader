const YOUTUBE_HOSTS = ["youtube.com", "youtu.be"] as const;

/**
 * Split a multiline URL field into unique, non-empty entries.
 *
 * Mirrors the backend parser so the client rejects exactly what the API would.
 */
export function parseUrls(raw: string): string[] {
  const seen = new Set<string>();
  const urls: string[] = [];
  for (const line of raw.split("\n")) {
    const candidate = line.trim();
    if (candidate && !seen.has(candidate)) {
      seen.add(candidate);
      urls.push(candidate);
    }
  }
  return urls;
}

/**
 * Accept only http(s) URLs whose host is YouTube or one of its subdomains.
 *
 * The exact-or-subdomain check rejects lookalikes such as `evilyoutube.com`.
 */
export function isValidYouTubeUrl(value: string): boolean {
  let parsed: URL;
  try {
    parsed = new URL(value);
  } catch {
    return false;
  }

  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    return false;
  }

  const host = parsed.hostname.toLowerCase();
  return YOUTUBE_HOSTS.some(
    (allowed) => host === allowed || host.endsWith(`.${allowed}`),
  );
}

/** Return the URLs that are not valid YouTube links, preserving order. */
export function invalidUrls(urls: string[]): string[] {
  return urls.filter((url) => !isValidYouTubeUrl(url));
}
