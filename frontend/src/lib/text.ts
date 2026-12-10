/**
 * Return `count` followed by the right noun form for Spanish.
 *
 * `pluralize(1, "canción", "canciones")` → `"1 canción"`.
 */
export function pluralize(
  count: number,
  singular: string,
  plural = `${singular}s`,
): string {
  return `${count} ${count === 1 ? singular : plural}`;
}

/** Trim a string to `max` characters, appending an ellipsis when clipped. */
export function truncate(value: string, max: number): string {
  if (value.length <= max) return value;
  return `${value.slice(0, Math.max(0, max - 1)).trimEnd()}…`;
}
